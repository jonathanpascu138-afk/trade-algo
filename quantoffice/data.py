"""Marktdaten für das Quant-Büro laden (kostenlos, ohne Anmeldung).

  python -m quantoffice.data            # alles laden bzw. auf den neuesten Stand bringen

Quellen
  data.binance.vision  USDT-Perpetuals: Tageskerzen für ALLE je gelisteten Coins (auch pleite
                       gegangene wie LUNA oder FTT), Stundenkerzen + Funding für die Coins,
                       die irgendwann zu den meistgehandelten gehörten
  cdn.cboe.com         S&P 500 und VIX-Familie, Tagesschlusskurse

Warum alle Coins? Wer nur die heutigen Top-Coins testet, testet mit Überlebenden und sieht
viel zu gute Ergebnisse. Das Handelsuniversum wird deshalb für jeden Monat neu bestimmt,
nur mit dem, was man damals wissen konnte (siehe universe.py).
"""
from __future__ import annotations

import io
import re
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote

import numpy as np
import requests

S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILES = "https://data.binance.vision/"
PERPS = "data/futures/um/daily"
HOUR = 3_600_000
CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"
SPOT_TOP = 20             # Zins-Strategie: Kassamarkt-Kurse für die jeweils 20 größten Coins
CBOE_INDICES = ("SPX", "VIX", "VIX9D", "VIX3M", "VIX6M", "VVIX", "SKEW")

ROOT = Path("data/office")
FIRST_MONTH = "2020-01"
WORKERS = 12              # so viele Coins gleichzeitig ...
FILES_AT_ONCE = 32        # ... und so viele Dateien
SAMPLE_DAYS = 4           # Vorauswahl für die Rangliste, siehe fill_ranking(). An allen 72 Monaten seit 2021 geprüft:
CANDIDATES = 100          # Die 40 meistgehandelten Coins waren immer darunter

_local = threading.local()
_lock = threading.Lock()
_pool: ThreadPoolExecutor | None = None


def today() -> np.datetime64:
    """Heutiger Tag, UTC."""
    return np.datetime64("now", "D")


def _many(fn, items) -> list:
    """Viele kleine Abrufe gleichzeitig. Der Pool bleibt bestehen, damit die Verbindungen offen bleiben."""
    global _pool
    with _lock:
        _pool = _pool or ThreadPoolExecutor(FILES_AT_ONCE)
    return list(_pool.map(fn, items))


def _close() -> None:
    """Vor dem Training alle Fäden beenden: Danach teilt sich das Programm in mehrere Prozesse."""
    global _pool
    if _pool:
        _pool.shutdown()
        _pool = None


def _session() -> requests.Session:
    if not hasattr(_local, "s"):
        _local.s = requests.Session()
    return _local.s


def _get(url: str, tries: int = 6) -> requests.Response:
    """GET mit Wiederholung. 404 ist eine Antwort, kein Fehler."""
    for k in range(tries):
        try:
            r = _session().get(url, timeout=60)
            if r.status_code in (200, 404):
                return r
        except requests.RequestException:
            pass
        time.sleep(min(20, 1.5 ** k))
    raise RuntimeError(f"Nicht erreichbar: {url}")


def _listing(prefix: str, folders: bool) -> list[str]:
    """Ordner oder Dateien im öffentlichen Binance-Archiv auflisten."""
    out: list[str] = []
    marker = ""
    while True:
        url = f"{S3}?prefix={quote(prefix)}&delimiter=/" + (f"&marker={quote(marker)}" if marker else "")
        r = _get(url)
        r.encoding = "utf-8"
        found = re.findall(r"<CommonPrefixes><Prefix>([^<]*)</Prefix>" if folders else r"<Key>([^<]*\.zip)</Key>", r.text)
        out += found
        if "<IsTruncated>true</IsTruncated>" not in r.text:
            return out
        m = re.search(r"<NextMarker>([^<]*)</NextMarker>", r.text)
        marker = m.group(1) if m else re.findall(r"<Key>([^<]*)</Key>", r.text)[-1]


def all_symbols() -> list[str]:
    """Jeder USDT-Perpetual, den es auf Binance je gab."""
    pre = "data/futures/um/monthly/klines/"
    return [p[len(pre):].rstrip("/") for p in _listing(pre, folders=True) if p.rstrip("/").endswith("USDT")]


def _csv_from_zip(raw: bytes) -> np.ndarray:
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read(z.namelist()[0]).decode()
    lines = text.strip().split("\n")
    if lines and not lines[0][:1].isdigit():      # neuere Dateien haben eine Kopfzeile
        lines = lines[1:]
    if not lines:
        return np.empty((0, 0))
    return np.array([ln.split(",") for ln in lines])


def _fetch_zip(key: str) -> np.ndarray | None:
    r = _get(FILES + quote(key))
    return None if r.status_code == 404 else _csv_from_zip(r.content)


def _fetch_all(keys: list) -> list[np.ndarray]:
    """Mehrere Dateien auf einmal. Was es nicht gibt oder leer ist, fehlt im Ergebnis."""
    return [a for a in _many(_fetch_zip, keys) if a is not None and a.size]


def _month_of(key: str) -> str:
    return re.search(r"(\d{4}-\d{2})\.zip$", key).group(1)


def _store(path: Path, new: dict[str, np.ndarray], daily: bool = False):
    """Neue Zeilen an die Datei anfügen, nach Zeit sortiert und ohne Doppelte.
    daily: einzeln geladene Tage. Die Datei merkt sich, bis zu welchem Monat sie aus Monatsdateien besteht."""
    full = _have_until(path) if daily else ""
    if path.exists():
        old = np.load(path)
        new = {k: np.concatenate([new[k], old[k]]) for k in new}      # bei Doppelten gilt die neue Zeile
    _, first = np.unique(new["ts"], return_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez(tmp, **{k: v[first] for k, v in new.items()}, **({"full": np.array(full)} if daily else {}))
    tmp.replace(path)


def _frozen() -> str:
    """Letzter Monat aus dem Paket (pack.py), z. B. '2026-11'. Bis dahin wird nichts mehr geladen: Binance schreibt alte Dateien
    manchmal neu (im Dezember 2026 die Positionierung), und dann hätte jeder Lauf eine etwas andere Vergangenheit."""
    f = ROOT / "frozen.txt"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def _have_until(path: Path) -> str:
    """Letzter Monat, der fertig ist, z. B. '2026-10'. Einzeln geladene Tage zählen nicht:
    Sobald ihre Monatsdatei da ist, ersetzt sie die Tage."""
    if not path.exists():
        return ""
    z = np.load(path)
    if "full" in z.files:
        return str(z["full"])
    ts = z["ts"]
    if not len(ts):
        return ""
    return max(_frozen(), str((np.datetime64(int(ts[-1]), "ms") + np.timedelta64(1, "D")).astype("datetime64[M]") - np.timedelta64(1, "M")))


def _next_month(month: str) -> np.datetime64:
    """Erster Tag des Folgemonats."""
    return (np.datetime64(month, "M") + np.timedelta64(1, "M")).astype("datetime64[D]")


def _candles(parts: list) -> dict[str, np.ndarray]:
    a = np.concatenate([p[:, :11] for p in parts])
    num = a[:, [1, 2, 3, 4, 7, 10]].astype(float)
    return dict(zip(("ts", "open", "high", "low", "close", "qvol", "tbuy"), (a[:, 0].astype(np.int64), *num.T)))


def fetch_klines(sym: str, interval: str) -> int:
    path = ROOT / interval / f"{sym}.npz"
    have = _have_until(path)
    parts = _fetch_all([k for k in _listing(f"data/futures/um/monthly/klines/{sym}/{interval}/", folders=False)
                        if _month_of(k) >= FIRST_MONTH and _month_of(k) > have])
    if not parts:
        return 0
    _store(path, _candles(parts))
    return len(parts) + fill_gaps(sym, interval, have)


def fill_gaps(sym: str, interval: str, have: str = "") -> int:
    """In manchen Monatsdateien fehlen ganze Tage: Ende Februar und Anfang April 2022 bei rund 50 Coins, darunter Solana
    und XRP. In den Tagesdateien stehen sie. Lücken über zehn Tage sind echt, dort war der Coin nicht handelbar.
    Gesucht wird nur in neuen Monaten, also nach dem Monat `have`."""
    path = ROOT / interval / f"{sym}.npz"
    days = np.unique(np.load(path)["ts"] // (24 * HOUR))
    first = _next_month(have).astype(int) if have else 0
    gaps = [d for a, b in zip(days[:-1], days[1:]) if 1 < b - a <= 11 for d in range(a + 1, b) if d >= first]
    parts = _fetch_all([f"{PERPS}/klines/{sym}/{interval}/{sym}-{interval}-{np.datetime64(d, 'D')}.zip" for d in gaps])
    if parts:
        _store(path, _candles(parts), daily=True)
    return len(parts)


def fetch_funding(sym: str) -> int:
    path = ROOT / "funding" / f"{sym}.npz"
    have = _have_until(path)
    keys = [k for k in _listing(f"data/futures/um/monthly/fundingRate/{sym}/", folders=False)
            if _month_of(k) >= FIRST_MONTH and _month_of(k) > have]
    parts = _fetch_all(keys)
    if not parts:
        return 0
    a = np.concatenate(parts)
    _store(path, {"ts": a[:, 0].astype(np.int64), "rate": a[:, -1].astype(float)})
    return len(parts)


def fetch_spot(sym: str) -> int:
    """Stundenkerzen vom Kassamarkt (echte Coins statt Perps) für die Zins-Strategie."""
    path = ROOT / "spot" / f"{sym}.npz"
    have = _have_until(path)
    keys = [k for k in _listing(f"data/spot/monthly/klines/{sym}/1h/", folders=False)
            if _month_of(k) >= FIRST_MONTH and _month_of(k) > have]
    parts = _fetch_all(keys)
    if not parts:
        return 0
    a = np.concatenate([p[:, :8] for p in parts])
    ts = a[:, 0].astype(np.int64)
    ts = np.where(ts > 10 ** 14, ts // 1000, ts)      # seit 2025 stehen dort Mikrosekunden
    _store(path, {"ts": ts, "open": a[:, 1].astype(float), "close": a[:, 4].astype(float)})
    return len(parts)


METRICS = ("oi", "top_accounts", "top_positions", "accounts", "taker")


def _metrics_day(sym: str, day: str) -> np.ndarray | None:
    """24 x 5 Matrix: letzter Stand in jeder Stunde. Felder siehe METRICS."""
    r = _get(f"{FILES}data/futures/um/daily/metrics/{quote(sym)}/{quote(sym)}-metrics-{day}.zip")
    if r.status_code == 404:
        return None
    out, best = np.full((24, 5), np.nan, dtype=np.float32), [""] * 24
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        for ln in z.read(z.namelist()[0]).decode().split("\n")[1:]:
            c = ln.replace('"', "").split(",")
            if len(c) < 8 or c[0][:10] != day:
                continue
            h = int(c[0][11:13])
            if c[0] > best[h]:                         # Zeilen sind nicht immer sortiert
                best[h] = c[0]
                out[h] = [float(x) if x else np.nan for x in (c[3], c[4], c[5], c[6], c[7])]
    return out


def fill_ranking() -> None:
    """Umsätze für die Coin-Liste des laufenden Monats. Sie braucht die Tage davor, und deren Monatsdateien kommen oft erst
    Tage nach dem Monatsersten (im November 2026 am 11.). So lange helfen die Tagesdateien: Stichtage für alle Coins,
    alle Tage nur für die Vorauswahl. Fehlt am Monatsersten noch der Vortag, ist die Liste vorläufig (universe.py)."""
    from .universe import VOLUME_DAYS, is_crypto

    day = np.timedelta64(1, "D")
    start = today().astype("datetime64[M]").astype("datetime64[D]")
    before = (start - day).astype("datetime64[M]").astype("datetime64[D]")
    todo = {}                                          # Coin -> erster Tag, der fehlt
    for f in sorted((ROOT / "1d").glob("*.npz")):
        z = np.load(f)
        if not is_crypto(f.stem) or not len(z["ts"]):
            continue
        last, single = np.datetime64(int(z["ts"][-1]), "ms").astype("datetime64[D]"), "full" in z.files
        if f.stem == "BTCUSDT" and single and last >= start - day:
            return                                     # schon erledigt
        if before - 32 * day <= last < start - day and (last < before or single):
            todo[f.stem] = last + day
    if not todo:
        return

    def load(tasks):
        return dict(zip(tasks, _many(_fetch_zip, [f"{PERPS}/klines/{s}/1d/{s}-1d-{d}.zip" for s, d in tasks])))

    def volume(s, d):
        a = got.get((s, d))
        return 0.0 if a is None or not a.size else float(a[0, 7])
    days = np.arange(min(todo.values()), start)
    recent = days[-VOLUME_DAYS:]
    sample = recent[np.linspace(0, max(len(recent) - 2, 0), SAMPLE_DAYS + 1).astype(int)[1:]]      # ohne den letzten Tag, der fehlt vielleicht noch
    got = load([(s, d) for s in todo for d in np.unique(sample)])
    size = {s: np.median([volume(s, d) for d in sample]) for s in todo}
    chosen = sorted((s for s in todo if size[s] > 0), key=lambda s: -size[s])[:CANDIDATES]
    got |= load([(s, d) for s in chosen for d in days if d >= todo[s] and (s, d) not in got])
    for s in chosen:
        _store(ROOT / "1d" / f"{s}.npz", _candles([got[s, d] for d in days if got.get((s, d)) is not None and got[s, d].size]), daily=True)
    print(f"Rangliste für {str(start)[:7]} aus Tagesdateien: {len(chosen)} von {len(todo)} Coins, {len(got)} Dateien", flush=True)


# ---------- Tag für Tag: der laufende Monat, für den es noch keine Monatsdatei gibt ----------

def _exists(key: str) -> bool:
    for k in range(5):
        try:
            code = _session().head(FILES + quote(key), timeout=30).status_code
            if code in (200, 404):
                return code == 200
        except requests.RequestException:
            pass
        time.sleep(1.5 ** k)
    raise RuntimeError(f"Nicht erreichbar: {key}")


def newest_day(universe: dict) -> str:
    """Letzter Tag, an dem die Kurse aller Coins im Archiv liegen. Das Archiv füllt sich Coin für Coin, darum zählt ein Tag
    erst, wenn keiner mehr aussteht. Wer schon am Tag davor fehlt, wurde eingestellt."""
    last = (np.datetime64(max(universe), "M") + np.timedelta64(1, "M")).astype("datetime64[D]") - np.timedelta64(1, "D")
    day = min(today() - np.timedelta64(1, "D"), last)

    def missing(d, pairs):
        there = _many(_exists, [f"{PERPS}/{kind}/{s}/{step}/{s}-{step}-{d}.zip" for s, kind, step in pairs])
        return [p for p, ok in zip(pairs, there) if not ok]
    for d in (day - np.timedelta64(i, "D") for i in range(10)):
        pairs = [(s, *kind) for s in universe[str(d)[:7]] for kind in (("klines", "1h"), ("premiumIndexKlines", "1m"))]
        late = missing(d, pairs)
        if len(late) < len(pairs) / 2 and len(missing(d - np.timedelta64(1, "D"), late)) == len(late):
            return str(d)
    raise RuntimeError("Seit zehn Tagen keine vollständigen Tagesdateien")


def _open_days(path: Path, newest: str, lead: int = 0) -> list[str]:
    """Tage nach dem letzten vollständigen Monat, die noch fehlen."""
    have = _have_until(path)
    if not have or np.datetime64(newest, "M") - np.datetime64(have, "M") > np.timedelta64(3, "M"):
        return []                                      # diesen Markt gibt es nicht oder nicht mehr
    first = _next_month(have)
    known = set((np.load(path)["ts"] // (24 * HOUR)).tolist())
    todo = [d for d in np.arange(first, np.datetime64(newest) + np.timedelta64(1, "D")) if int(d.astype(int)) not in known]
    return [str(d) for d in (np.arange(todo[0] - np.timedelta64(lead, "D"), np.datetime64(newest) + np.timedelta64(1, "D")) if todo and lead else todo)]


def daily_klines(sym: str, newest: str) -> int:
    path = ROOT / "1h" / f"{sym}.npz"
    parts = _fetch_all([f"{PERPS}/klines/{sym}/1h/{sym}-1h-{d}.zip" for d in _open_days(path, newest)])
    if parts:
        _store(path, _candles(parts), daily=True)
    return len(parts)


def daily_spot(sym: str, newest: str) -> int:
    path = ROOT / "spot" / f"{sym}.npz"
    parts = _fetch_all([f"data/spot/daily/klines/{sym}/1h/{sym}-1h-{d}.zip" for d in _open_days(path, newest)])
    if parts:
        a = np.concatenate([p[:, :8] for p in parts])
        ts = a[:, 0].astype(np.int64)
        _store(path, {"ts": np.where(ts > 10 ** 14, ts // 1000, ts), "open": a[:, 1].astype(float), "close": a[:, 4].astype(float)}, daily=True)
    return len(parts)


INTEREST = 1e-4                                          # Grundzins je 8 Stunden


def funding_from_premium(ts: np.ndarray, premium: np.ndarray, due: np.ndarray, hours: int, interest: float = INTEREST) -> np.ndarray:
    """Funding nach Binances Formel: Aufschlag des Perps, spätere Minuten zählen mehr, plus Zins von 0,01 % je 8 Stunden.
    Gegen 878 echte Zahlungen vom November 2026 geprüft: Übereinstimmung 0,9998, mittlerer Fehler 0,0009 Prozentpunkte."""
    out = np.full(len(due), np.nan)
    for i, d in enumerate(due):
        x = premium[(ts >= d - hours * HOUR) & (ts < d)]
        if len(x) >= 50 * hours:
            p = np.average(x, weights=np.arange(1, len(x) + 1))
            out[i] = (p + np.clip(interest - p, -5e-4, 5e-4)) * hours / 8
    return out


def base_interest(rate: np.ndarray, hours: int) -> float:
    """Der Grundzins ist die häufigste Zahlung überhaupt. Bei BNB ist er null, das zeigen nur die echten Zahlungen."""
    zero, usual = np.isclose(rate, 0, atol=1e-9).sum(), np.isclose(rate, INTEREST * hours / 8, atol=1e-9).sum()
    return 0.0 if zero > usual else INTEREST


def daily_funding(sym: str, newest: str) -> int:
    """Echte Funding-Zahlungen stehen erst nach Monatsende im Archiv. Bis dahin werden sie ausgerechnet."""
    path = ROOT / "funding" / f"{sym}.npz"
    parts = _fetch_all([f"{PERPS}/premiumIndexKlines/{sym}/1m/{sym}-1m-{d}.zip" for d in _open_days(path, newest, lead=1)])
    if not parts:
        return 0
    a = np.concatenate([p[:, :5] for p in parts])
    past = np.load(path)
    known = np.round(past["ts"] / HOUR).astype(np.int64)
    hours = int(np.clip(known[-1] - known[-2], 1, 8)) if len(known) > 1 else 8
    stop = (np.datetime64(newest) + np.timedelta64(1, "D")).astype("datetime64[h]").astype(int)
    due = np.arange(known[-1] + hours, stop, hours) * HOUR
    rate = funding_from_premium(a[:, 0].astype(np.int64), a[:, 4].astype(float), due, hours, base_interest(past["rate"][-300:], hours))
    ok = np.isfinite(rate)
    if ok.any():
        _store(path, {"ts": due[ok], "rate": rate[ok]}, daily=True)
    return len(parts)


def metric_days(newest: str | None = None) -> dict[str, list[str]]:
    """Welche Coin-Tage werden gebraucht? Monate im Universum plus 60 Tage Vorlauf."""
    from .universe import monthly_universe

    need: dict[str, set] = {}
    for m, members in monthly_universe().items():
        first = np.datetime64(m, "D")
        last = (np.datetime64(m, "M") + np.timedelta64(1, "M")).astype("datetime64[D]")
        if newest:
            last = min(last, np.datetime64(newest) + np.timedelta64(1, "D"))
        days = np.arange(max(first - np.timedelta64(60, "D"), np.datetime64("2021-12-01")), last)
        for s in members:
            need.setdefault(s, set()).update(days.astype(str))
    return {s: sorted(d) for s, d in need.items() if d}


def fetch_metrics(newest: str | None = None) -> None:
    """Open Interest und Long/Short-Verhältnisse. Viele kleine Dateien, der erste Lauf dauert."""
    need = metric_days(newest)
    folder = ROOT / "metrics"
    folder.mkdir(parents=True, exist_ok=True)
    store: dict[str, dict] = {}
    tasks, open_tasks = [], {}
    for s, days in need.items():
        f = folder / f"{s}.npz"
        old = np.load(f) if f.exists() else {"day": np.array([], dtype="U10"), "x": np.empty((0, 24, 5), np.float32)}
        store[s] = {"day": old["day"].tolist(), "x": list(old["x"])}
        known = set(store[s]["day"])
        missing = [d for d in days if d not in known]
        mine = [(s, missing[i:i + 25]) for i in range(0, len(missing), 25)]
        tasks += mine
        open_tasks[s] = len(mine)
    lock = threading.Lock()

    def job(task):
        s, days = task
        got = [(d, _metrics_day(s, d)) for d in days]
        with lock:
            for d, x in got:                           # fehlende Tage als leer merken, nicht erneut fragen
                if x is None and np.datetime64(d) > today() - np.timedelta64(5, "D"):
                    continue                           # kommt vielleicht noch
                store[s]["day"].append(d)
                store[s]["x"].append(np.full((24, 5), np.nan, np.float32) if x is None else x)
            open_tasks[s] -= 1
            done = store.pop(s) if open_tasks[s] == 0 else None
        if done:                                       # Coin fertig: sofort sichern
            o = np.argsort(done["day"])
            np.savez(folder / f"{s}.npz", day=np.array(done["day"])[o], x=np.array(done["x"], np.float32)[o])
        return len(days)

    _parallel("Positionierung", job, tasks, workers=FILES_AT_ONCE)


def fetch_cboe(name: str) -> int:
    r = _get(CBOE.format(name))
    if r.status_code != 200:
        raise RuntimeError(f"Cboe {name}: HTTP {r.status_code}")
    rows = [ln.split(",") for ln in r.text.strip().split("\n")[1:]]
    day = np.array([f"{d[6:10]}-{d[0:2]}-{d[3:5]}" for d in (x[0] for x in rows)], dtype="datetime64[D]")
    close = np.array([float(x[-1]) for x in rows])
    (ROOT / "cboe").mkdir(parents=True, exist_ok=True)
    np.savez(ROOT / "cboe" / f"{name}.npz", day=day, close=close)
    return len(rows)


def _parallel(label: str, fn, items: list, workers: int = WORKERS) -> None:
    done, files, failed, t0 = 0, 0, [], time.time()
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fn, x): x for x in items}
        for f in as_completed(futs):
            done += 1
            try:
                files += f.result()
            except Exception as e:                       # ein kaputter Coin stoppt nicht den Rest
                failed.append(f"{futs[f]}: {e}")
            if done % 50 == 0 or done == len(items):
                print(f"{label}: {done}/{len(items)}, {files} Dateien, {time.time() - t0:.0f} s", flush=True)
    if failed:
        print(f"{label}: {len(failed)} Fehler\n  " + "\n  ".join(failed[:20]), flush=True)
        raise SystemExit(1)


def main():
    from .universe import ever_in_universe, monthly_universe

    _parallel("Cboe", fetch_cboe, list(CBOE_INDICES))
    syms = all_symbols()
    print(f"{len(syms)} USDT-Perps gefunden, auch delistete", flush=True)
    _parallel("Tageskerzen", lambda s: fetch_klines(s, "1d"), syms, workers=FILES_AT_ONCE)
    fill_ranking()
    top = ever_in_universe()
    print(f"{len(top)} Coins waren irgendwann im Universum", flush=True)
    _parallel("Stundenkerzen", lambda s: fetch_klines(s, "1h"), top)
    _parallel("Funding", fetch_funding, top)
    _parallel("Kassamarkt", fetch_spot, [s for s in ever_in_universe(SPOT_TOP) if not s.startswith("1000")])
    universe = monthly_universe()
    newest = newest_day(universe)
    print(f"Tagesdateien bis {newest}", flush=True)
    now = sorted({s for m in sorted(universe)[-3:] for s in universe[m]})
    _parallel("Tage: Kurse", lambda s: daily_klines(s, newest), now)
    _parallel("Tage: Funding", lambda s: daily_funding(s, newest), now)
    _parallel("Tage: Kassamarkt", lambda s: daily_spot(s, newest), now)
    fetch_metrics(newest)
    _close()


if __name__ == "__main__":
    sys.exit(main())

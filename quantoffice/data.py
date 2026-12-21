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
CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"
SPOT_TOP = 20             # Zins-Strategie: Kassamarkt-Kurse für die jeweils 20 größten Coins
CBOE_INDICES = ("SPX", "VIX", "VIX9D", "VIX3M", "VIX6M", "VVIX", "SKEW")

ROOT = Path("data/office")
FIRST_MONTH = "2020-01"
WORKERS = 12

_local = threading.local()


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


def _month_of(key: str) -> str:
    return re.search(r"(\d{4}-\d{2})\.zip$", key).group(1)


def _store(path: Path, new: dict[str, np.ndarray]):
    """Neue Zeilen an die Datei anfügen, nach Zeit sortiert und ohne Doppelte."""
    if path.exists():
        old = np.load(path)
        new = {k: np.concatenate([old[k], new[k]]) for k in new}
    _, first = np.unique(new["ts"], return_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez(tmp, **{k: v[first] for k, v in new.items()})
    tmp.replace(path)


def _have_until(path: Path) -> str:
    """Letzter schon gespeicherter Monat, z. B. '2026-10'."""
    if not path.exists():
        return ""
    ts = np.load(path)["ts"]
    return str(np.datetime64(int(ts[-1]), "ms").astype("datetime64[M]")) if len(ts) else ""


def fetch_klines(sym: str, interval: str) -> int:
    path = ROOT / interval / f"{sym}.npz"
    have = _have_until(path)
    keys = [k for k in _listing(f"data/futures/um/monthly/klines/{sym}/{interval}/", folders=False)
            if _month_of(k) >= FIRST_MONTH and _month_of(k) > have]
    parts = [a for a in (_fetch_zip(k) for k in keys) if a is not None and a.size]
    if not parts:
        return 0
    a = np.concatenate([p[:, :11] for p in parts])
    num = a[:, [1, 2, 3, 4, 7, 10]].astype(float)
    _store(path, {"ts": a[:, 0].astype(np.int64), "open": num[:, 0], "high": num[:, 1], "low": num[:, 2],
                  "close": num[:, 3], "qvol": num[:, 4], "tbuy": num[:, 5]})
    return len(parts)


def fetch_funding(sym: str) -> int:
    path = ROOT / "funding" / f"{sym}.npz"
    have = _have_until(path)
    keys = [k for k in _listing(f"data/futures/um/monthly/fundingRate/{sym}/", folders=False)
            if _month_of(k) >= FIRST_MONTH and _month_of(k) > have]
    parts = [a for a in (_fetch_zip(k) for k in keys) if a is not None and a.size]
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
    parts = [a for a in (_fetch_zip(k) for k in keys) if a is not None and a.size]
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


def metric_days() -> dict[str, list[str]]:
    """Welche Coin-Tage werden gebraucht? Monate im Universum plus 60 Tage Vorlauf."""
    from .universe import monthly_universe

    need: dict[str, set] = {}
    for m, members in monthly_universe().items():
        first = np.datetime64(m, "D")
        last = (np.datetime64(m, "M") + np.timedelta64(1, "M")).astype("datetime64[D]")
        days = np.arange(max(first - 60, np.datetime64("2021-12-01")), last)
        for s in members:
            need.setdefault(s, set()).update(days.astype(str))
    return {s: sorted(d) for s, d in need.items() if d}


def fetch_metrics() -> None:
    """Open Interest und Long/Short-Verhältnisse. Viele kleine Dateien, der erste Lauf dauert."""
    need = metric_days()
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
                store[s]["day"].append(d)
                store[s]["x"].append(np.full((24, 5), np.nan, np.float32) if x is None else x)
            open_tasks[s] -= 1
            done = store.pop(s) if open_tasks[s] == 0 else None
        if done:                                       # Coin fertig: sofort sichern
            o = np.argsort(done["day"])
            np.savez(folder / f"{s}.npz", day=np.array(done["day"])[o], x=np.array(done["x"], np.float32)[o])
        return len(days)

    _parallel("Positionierung", job, tasks, workers=24)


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
    from .universe import ever_in_universe

    _parallel("Cboe", fetch_cboe, list(CBOE_INDICES))
    syms = all_symbols()
    print(f"{len(syms)} USDT-Perps gefunden, auch delistete", flush=True)
    _parallel("Tageskerzen", lambda s: fetch_klines(s, "1d"), syms)
    top = ever_in_universe()
    print(f"{len(top)} Coins waren irgendwann im Universum", flush=True)
    _parallel("Stundenkerzen", lambda s: fetch_klines(s, "1h"), top)
    _parallel("Funding", fetch_funding, top)
    _parallel("Kassamarkt", fetch_spot, [s for s in ever_in_universe(SPOT_TOP) if not s.startswith("1000")])
    fetch_metrics()


if __name__ == "__main__":
    sys.exit(main())

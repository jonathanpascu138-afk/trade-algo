"""Alles fürs 3D-Büro ausrechnen und nach office/data.json schreiben.

  python -m quantoffice.export          # trainiert (etwa 1 Minute) und schreibt die Daten
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

from .boss import PAIR_SHARE, TARGET, month_starts
from .engine import sharpe, stats, to_daily
from .ledger import books, trades
from .panel import Takt
from .pipeline import EXAM, START, Office, run
from .signals import TARGET_VOL
from .texts import RULES, feature, reasons, setting
from .training import LOOK_BACK
from .universe import ROOT
from .workers import by_key, learn, features

OUT = Path("office/data.json")
LIVE = "2026-12-01"            # ab hier kennt niemand die Kurse vorher: Die Regeln standen am 22.12.2026 fest
CAPITAL = 100_000              # Spielgeld zu Beginn der Prüfung
ENTER, LEAVE = 200.0, 60.0     # ab 200 $ zählt eine Position als Trade, unter 60 $ als geschlossen
BEFORE = 21 * 24               # so viele Stunden Kursverlauf vor der Prüfung für die Diagramme
STEP = 4                       # Kurse alle 4 Stunden, für die großen Positionen in Bitcoin und Ethereum jede Stunde


def deltas(x) -> list:
    """Lange Reihen als Differenzen ganzer Zahlen, das macht die Datei klein."""
    x = np.round(np.asarray(x, dtype=float)).astype(int)
    return np.diff(x, prepend=0).tolist()


def by_day(net: np.ndarray) -> np.ndarray:
    """Tagesrenditen. Ein angefangener Tag zählt als Tag mit den Stunden, die er bisher hat."""
    return to_daily(np.pad(net, (0, -len(net) % 24)), 24)


def short(daily: np.ndarray) -> dict:
    s = stats(daily)
    return {k: round(s[k], 4) for k in ("total", "cagr", "vol", "sharpe", "max_dd", "best_day", "worst_day", "pos_days")} if s["days"] else {}


def by_year(days: np.ndarray, daily: np.ndarray) -> list:
    year = days.astype("datetime64[Y]").astype(int) + 1970
    out = []
    for y in np.unique(year):
        r = daily[year == y]
        if np.abs(r).sum() > 0:
            out.append([int(y), round(float(np.prod(1 + r) - 1), 4), round(sharpe(r), 2)])
    return out


def trade_rows(o: Office, key: str, coins: np.ndarray, book, a: int, scale: float = 1.0):
    """Trades einer Figur mit Begründung, dazu der Gewinn der Kleinstpositionen."""
    ts, rest = trades(book, ENTER * scale, LEAVE * scale)
    w = by_key(key)
    why = reasons(key, Takt(o.panel, w.step, w.offset)) if ts else None
    rows = []
    for t in ts:
        k = (a + t.start - w.offset) // w.step
        steps, last = [], t.start
        for h, size, pnl, order in t.steps:
            steps += [h - last, round(size), round(pnl), round(order)]
            last = h
        rows.append([int(coins[t.coin]), t.side, t.start, t.end, int(t.open), round(t.pnl, 1), round(t.cost, 1),
                     round(t.funding, 1), round(t.size), why(k, int(coins[t.coin]), t.side), steps])
    return rows, round(rest)


def worker_part(o: Office, i: int, acc, coins, book, a: int, b: int) -> dict:
    key = o.keys[i]
    tr, w, days = o.trainings[key], by_key(key), o.days
    first, exam = (int(np.searchsorted(days, np.datetime64(d))) for d in (w.start, EXAM))
    average = tr.daily.mean(0)
    history = np.where(np.arange(len(days)) < first, average, tr.returns)       # vor der Probezeit: Schnitt aller Varianten
    begin = int(np.flatnonzero(np.abs(history) > 0)[0])
    curve = np.cumprod(1 + history[begin:])
    dollars = np.concatenate([[1.0], acc.equity[:-1]]) * CAPITAL
    names = list(w.grid)
    rows, rest = trade_rows(o, key, coins, book, a)
    part = {
        "key": key, "name": w.name, "job": w.job, "idea": w.idea, "source": list(w.source), "rules": RULES[key],
        "step": w.step, "offset": w.offset, "urgent": w.urgent, "pair": w.market == "pair", "start": w.start,
        "pnl": deltas(np.cumsum(acc.pnl[:, i] * dollars)),
        "cost": round(float((acc.cost[:, i] * dollars).sum())), "funding": round(float((acc.funding[:, i] * dollars).sum())),
        "trades": rows, "rest": rest,
        "history": {"from": str(days[begin]), "every": 7, "v": deltas(1000 * np.concatenate([curve[::7], curve[-1:]]))},
        "years": by_year(days[begin:], history[begin:]),
        "stats": {"training": short(average[begin:first]), "trial": short(tr.returns[first:exam]), "exam": short(tr.returns[exam:])},
        "params": [{"name": w.labels.get(n, n), "values": [setting(n, v) for v in w.grid[n]]} for n in names],
        "variants": [[[w.grid[n].index(v[n]) for n in names]] + [round(sharpe(tr.daily[j, s]), 2) for s in
                     (slice(begin, first), slice(first, exam), slice(exam, None))] for j, v in enumerate(tr.variants)],
        "mix": [[str(q[0]), sorted(int(x) for x in q[1])] for q in tr.quarters if q[0] >= np.datetime64(EXAM)],
        "worked_days": int(len(tr.variants) * (len(days) - begin)),
    }
    bench = o.alloc[exam:, i] == 0
    if bench.any():                                     # wer auf der Bank sitzt, übt weiter mit Spielgeld
        solo = o.solo_account(key, EXAM, keep_books=True)
        part["practice"] = deltas(np.cumsum(solo.net * np.concatenate([[1.0], solo.equity[:-1]]) * CAPITAL))
        if bench.all():
            c, bs = books(o.desks(a, b, [key]), o.panel.rows(a, b), solo, CAPITAL)
            rows, rest = trade_rows(o, key, c, bs[0], a, 5.0)
            rows.sort(key=lambda r: -abs(r[5]))         # sehr viele: die 400 größten, der Rest als Summe
            rest += round(sum(r[5] for r in rows[400:]))
            part["practice_trades"], part["practice_rest"], part["practice_count"] = sorted(rows[:400], key=lambda r: r[2]), rest, len(rows)
    return part


def prices(o: Office, workers: list, a: int, b: int) -> list:
    """Kursverlauf jedes gehandelten Coins, rund um die Zeit, in der er gehandelt wurde."""
    span: dict = {}
    for w in workers:
        for r in w["trades"] + w.get("practice_trades", []):
            lo, hi = span.get(r[0], (10 ** 9, 0))
            span[r[0]] = (min(lo, r[2]), max(hi, r[3]))
    out = []
    for j, (lo, hi) in sorted(span.items()):
        step = 1 if o.panel.syms[j] in ("BTCUSDT", "ETHUSDT") else STEP
        lo, hi = max(-BEFORE, (lo - 14 * 24) // STEP * STEP), min(b - a, hi + 5 * 24)
        p = np.asarray(o.panel.open[a + lo:a + hi:step, j], dtype=float)
        ok = np.flatnonzero(np.isfinite(p))
        p, lo = p[ok[0]:ok[-1] + 1], lo + int(ok[0]) * step
        out.append({"id": j, "name": o.panel.syms[j][:-4], "from": lo, "step": step, "ref": float(f"{p[0]:.6g}"), "v": deltas(p / p[0] * 10_000)})
    return out


def boss_part(o: Office) -> dict:
    begin = month_starts(o.days)
    show = [j for j, k in enumerate(begin) if o.days[k] >= np.datetime64("2025-01-01")]
    return {"months": [str(o.days[begin[j]])[:7] for j in show],
            "grades": [[round(float(x), 2) for x in o.grades[j]] for j in show],
            "budget": [[round(float(x), 3) for x in o.budget[begin[j]]] for j in show],
            "alloc": [[round(float(x), 3) for x in o.alloc[begin[j]]] for j in show],
            "leverage": [round(float(o.leverage[begin[j]]), 2) for j in show], "target": TARGET, "pair_share": PAIR_SHARE}


def halts(panel, coins, bs: list) -> dict:
    """Stillgelegte Märkte: Der Perp hatte einen Tag oder länger keinen Umsatz, die Rechnung lief dort trotzdem weiter.
    In echt wäre kein Handel möglich gewesen. Darum steht im Büro, wo das war und wie viel es ausmacht."""
    quiet = np.nan_to_num(np.asarray(panel.qvol)[:, coins]) <= 0
    out, pnl = [], 0.0
    for j in range(len(coins)):
        edges = np.flatnonzero(np.diff(np.concatenate([[0], quiet[:, j].astype(int), [0]])))
        for u, v in edges.reshape(-1, 2):
            if v - u >= 24 and any(np.abs(b.order[u:v, j]).max() >= 1 for b in bs):
                out.append([int(coins[j]), int(u), int(v)])
                pnl += sum(float((b.earned - b.paid)[u:v, j].sum()) for b in bs)
    return {"coins": out, "pnl": round(pnl)}


def ruth_part(o: Office, acc) -> dict:
    free = o.team_account(EXAM, brake=None, coin_cap=None, gross_cap=None)
    coin: dict = {}
    for h, kind, sym, before, _ in acc.events:
        if kind == "coin":
            d = coin.setdefault((h // 24, sym[:-4]), [0, 0.0])
            d[0], d[1] = d[0] + 1, max(d[1], abs(before))
    brake = [[h, round(x, 2), round(y, 2)] for h, kind, _, x, y in acc.events if kind == "bremse"]
    return {"brake": [e for e in brake if e[1] != e[2]],            # Änderungen unter einem Prozentpunkt sieht niemand
            "coin": [[d, s, n, round(x, 3)] for (d, s), (n, x) in sorted(coin.items())],
            "gross": [int(round(100 * x)) for x in acc.gross[::STEP]],
            "with": short(by_day(acc.net)), "without": short(by_day(free.net))}


def emil_part(o: Office, acc, bs: list, desks: list, coins, a: int, b: int) -> dict:
    t = Takt(o.panel.rows(a, b), 1, 0)
    dollars = np.concatenate([[1.0], acc.equity[:-1]]) * CAPITAL
    volume = sum(np.abs(x.order).sum(1) for x in bs)
    rush = sum(float((np.abs(x.order) * (t.cost_market - t.cost)[:, coins]).sum()) for x, d in zip(bs, desks) if not d.urgent)
    day = lambda x: [int(round(v)) for v in np.add.reduceat(x, np.arange(0, len(x), 24))]
    return {"volume": day(volume), "cost": day(acc.cost.sum(1) * dollars), "saved": round(float((acc.saved * dollars).sum())), "patience": round(rush),
            "orders": int(sum((x.order != 0).sum() for x in bs))}


def vanished(panel) -> list:
    """Coins, die nicht mehr gehandelt werden, mit dem letzten Tag, an dem es Umsatz gab.
    Die letzte Kerze taugt dafür nicht: Das Archiv schreibt nach dem Handelsende oft leere Kerzen weiter.
    Wessen Umsatz erst vor Kurzem und genau zum Monatsende aufhört, der wird weiter gehandelt. Einzelne Tage lädt
    data.main() nur für die Coins, die gerade zur Auswahl gehören, die anderen warten auf ihre nächste Monatsdatei."""
    busy = np.nan_to_num(np.asarray(panel.qvol)) > 0
    last = len(busy) - 1 - np.argmax(busy[::-1], axis=0)
    at = panel.hours[last].astype("datetime64[h]")
    waits = ((at.astype("datetime64[M]") + np.timedelta64(1, "M")).astype("datetime64[h]") - at <= np.timedelta64(48, "h")) & (last >= len(busy) - 62 * 24)
    return [(panel.syms[j][:-4], str(at[j])[:10]) for j in np.argsort(last, kind="stable") if last[j] < len(busy) - 48 and not waits[j]]


def data_part(o: Office) -> dict:
    p = o.panel.rows(0, o.panel.fixed or len(o.panel.hours))        # nur das Archiv, ohne vorläufige Stunden
    close = np.asarray(p.close)
    # Stichprobe: Matrix gegen Rohdatei
    rng, wrong, n = np.random.default_rng(2026), 0, 0
    for _ in range(500):
        j = int(rng.integers(len(p.syms)))
        z = np.load(ROOT / "1h" / f"{p.syms[j]}.npz")
        i = int(rng.integers(len(z["ts"])))
        h = int(z["ts"][i] // 3_600_000 - p.hours[0].astype("datetime64[h]").astype(int))
        if 0 <= h < len(p.hours):
            n, wrong = n + 1, wrong + int(abs(float(p.close[h, j]) / float(z["close"][i]) - 1) > 1e-6)
    return {"coins": len(p.syms), "hours": len(p.hours), "candles": int(np.isfinite(close).sum()), "from": str(p.hours[0])[:10],
            "to": str(p.hours[-1])[:10], "funding": int((np.asarray(p.fund) != 0).sum()),
            "crowd_days": int(sum(len(np.load(f)["day"]) for f in (ROOT / "metrics").glob("*.npz"))),
            "spot": len(list((ROOT / "spot").glob("*.npz"))), "dead": vanished(p), "checked": n, "wrong": wrong}


def ada_part(o: Office) -> dict:
    """Was Adas Modell bei jedem Lernen im Prüfungsjahr wichtig fand (mittlere Variante)."""
    w = by_key("ki")
    t = Takt(o.panel, w.step, w.offset)
    names, _, _ = features(t)
    _, weights = learn(t, 7, 730, 1)
    e = int(np.searchsorted(t.time, np.datetime64(EXAM)))
    keep = [i for i, (k, _) in enumerate(weights) if k >= e or (i + 1 < len(weights) and weights[i + 1][0] > e)]
    return {"features": [feature(n) for n in names], "learned": [[int((weights[i][0] - e) * 24 + w.offset), [round(float(1000 * x), 1) for x in weights[i][1]]] for i in keep]}


def sami_part() -> dict:
    """Praktikant Sami: der BTC-Scalper aus diesem Repo, mit seinen eigenen Regeln und 10.000 $."""
    from scalper.backtest import run_backtest
    from scalper.config import Config
    from scalper.data import download
    df = download("BTCUSDT", ["2026-01", "2026-02"])
    cfg = Config()
    ts, curve, guard = run_backtest(df, cfg)
    t0 = df.index[0]
    minutes = lambda x: int((x - t0).total_seconds() // 60)
    hourly = curve.resample("1h").last()
    return {"capital": cfg.risk.equity, "equity": deltas(hourly[: minutes(ts.exit_time.iloc[-1]) // 60 + 2]), "halted": guard.reasons,
            "trades": [[minutes(t.entry_time), minutes(t.exit_time), int(t.side), round(t.entry, 1), round(t.exit, 1), round(t.pnl, 2), t.reason]
                       for t in ts.itertuples()]}


def live_part(o: Office, acc) -> dict:
    """Der saubere Test: nur Tage, deren Kurse beim Entwickeln niemand gesehen hat."""
    net = by_day(acc.net)
    days = o.days[-len(net):]
    fresh = days >= np.datetime64(LIVE)
    if not fresh.any():
        return {}
    btc, (h, b) = o.panel.syms.index("BTCUSDT"), o.hours(LIVE)
    return {"from": LIVE, "days": int(fresh.sum()), "total": round(float(np.prod(1 + net[fresh]) - 1), 4),
            "bitcoin": round(float(o.panel.close[b - 1, btc] / o.panel.open[h, btc] - 1), 4)}


def build(o: Office) -> dict:
    a, b = o.hours(EXAM)
    panel, desks = o.panel.rows(a, b), o.desks(a, b)
    acc = o.team_account(EXAM, keep_books=True)
    coins, bs = books(desks, panel, acc, CAPITAL)
    workers = [worker_part(o, i, acc, coins, bs[i], a, b) for i in range(len(o.keys))]
    trial = o.team_account(START, str(np.datetime64(EXAM) - np.timedelta64(1, "D")))
    r_trial, r_exam = to_daily(trial.net, 24), by_day(acc.net)
    trial_days, exam_days = o.days[a // 24 - len(r_trial):a // 24], o.days[a // 24:]
    btc = o.panel.syms.index("BTCUSDT")
    btc_days = np.append(np.asarray(o.panel.open[a:b:24, btc], dtype=float), float(o.panel.close[b - 1, btc]))       # Tagesbeginn, zuletzt der Schluss
    months = exam_days.astype("datetime64[M]")
    head = subprocess.run(["git", "log", "-1", "--format=%h", "--", "quantoffice/workers.py", "quantoffice/account.py", "quantoffice/boss.py"],
                          capture_output=True, text=True).stdout.strip()
    return {
        "meta": {"from": EXAM, "to": str(exam_days[-1]), "hours": b - a, "fixed": min(b, o.panel.fixed or b) - a, "capital": CAPITAL, "commit": head, "target_vol": TARGET_VOL,
                 "look_back": LOOK_BACK, "trial_from": START},
        "team": {"equity": deltas(acc.equity * CAPITAL), "exam": short(r_exam), "trial": short(r_trial),
                 "months": [[str(m), round(float(np.prod(1 + r_exam[months == m]) - 1), 4)] for m in np.unique(months)],
                 "trial_years": by_year(trial_days, r_trial),
                 "trial_curve": {"from": str(trial_days[0]), "every": 7, "v": deltas(1000 * np.cumprod(1 + r_trial)[::7])},
                 "bitcoin": round(float(o.panel.close[b - 1, btc] / o.panel.open[a, btc] - 1), 4), "bitcoin_daily": deltas(btc_days),
                 "halts": halts(panel, coins, bs), "live": live_part(o, acc)},
        "workers": workers, "coins": prices(o, workers, a, b),
        "boss": boss_part(o), "ruth": ruth_part(o, acc), "emil": emil_part(o, acc, bs, desks, coins, a, b),
        "deniz": data_part(o), "ada": ada_part(o), "sami": sami_part(),
    }


def now(d: dict) -> dict:
    """Was die Seite zeigt: nur der heutige Stand. Rechenkonto, Rückblick und Trainingsnoten bleiben draußen."""
    names = {c["id"]: c["name"] for c in d["coins"]}
    alloc, budget = d["boss"]["alloc"][-1], d["boss"]["budget"][-1]
    workers = []
    for i, w in enumerate(d["workers"]):
        held = sorted((t for t in w["trades"] if t[4]), key=lambda t: -t[8]) if alloc[i] and not w["pair"] else []
        workers.append({**{k: w[k] for k in ("key", "name", "job", "idea", "source", "rules", "step", "offset", "urgent", "pair")},
                        "budget": budget[i], "active": alloc[i] > 0, "used": len(w["mix"][-1][1]), "variants": len(w["variants"]),
                        "holds": [[names[t[0]], t[1], t[9]] for t in held]})
    brake = d["ruth"]["brake"]
    return {"meta": {"to": d["meta"]["to"], "month": d["boss"]["months"][-1]}, "workers": workers,
            "brake": brake[-1][2] if brake else 1.0, "deniz": d["deniz"]}


def main() -> None:
    data = build(run())
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{OUT}: {OUT.stat().st_size / 1e6:.1f} MB, Team {data['team']['exam']['total']:+.2%}")


if __name__ == "__main__":
    main()

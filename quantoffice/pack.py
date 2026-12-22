"""Die Kurshistorie als kleines Paket, damit ein frischer Rechner nicht 1,5 GB laden muss.

  python -m quantoffice.pack           # Paket aus data/office bauen (nur nötig, wenn die Historie erneuert werden soll)

`unpack()` schreibt daraus wieder dieselben Dateien wie quantoffice.data; was seither dazukam, lädt data.main() nach.
Die Monate im Paket sind eingefroren (frozen.txt). So trifft jeder Lauf dieselbe Vergangenheit, auch wenn Binance sein Archiv ändert.
Kurse und Funding bleiben exakt (ganze Zahlen mal Tickgröße). Umsätze und Positionierung sind auf 0,005 % gerundet.
"""
from __future__ import annotations

import json
import lzma
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .data import ROOT, metric_days

STORE = Path("quantoffice/history")
HOUR = 3_600_000
FINE = 20_000.0                                          # Logarithmus-Stufen: 1/20000 = 0,005 %
BASE = 1_000_000                                         # verschiebt den Logarithmus ins Positive, 0 bleibt frei für "leer"
OHLC = ("open", "high", "low", "close")


def _whole(x: np.ndarray) -> tuple[np.ndarray, int]:
    """Kommazahlen als ganze Zahlen mal 10^-d, ohne Verlust."""
    for d in range(13):
        v = np.round(x * 10.0 ** d)
        if np.allclose(v / 10.0 ** d, x, rtol=1e-9, atol=1e-12):
            return v.astype(np.int64), d
    raise ValueError("Kurs mit mehr als zwölf Nachkommastellen")


def _step(v: np.ndarray) -> np.ndarray:
    return np.diff(v, prepend=0)


def _log(x: np.ndarray) -> np.ndarray:
    """0 = leer oder null, sonst gerundeter Logarithmus."""
    ok = np.isfinite(x) & (x > 0)
    return np.where(ok, np.round(np.log(np.where(ok, x, 1.0)) * FINE).astype(np.int64) + BASE, 0)


def _exp(v: np.ndarray, empty: float) -> np.ndarray:
    return np.where(v == 0, empty, np.exp((v - BASE) / FINE))


def _bytes(columns: list) -> bytes:
    """Spalten hintereinander, jedes der acht Bytes für sich: So findet lzma die Muster."""
    a = np.concatenate([np.asarray(c, dtype=np.int64).ravel() for c in columns])
    z = ((a << 1) ^ (a >> 63)).astype("<u8").view(np.uint8).reshape(-1, 8)
    used = max([i + 1 for i in range(8) if z[:, i].any()] or [1])
    return bytes([used]) + z[:, :used].T.tobytes()


def _columns(raw: bytes, sizes: list) -> list:
    used = raw[0]
    z = np.frombuffer(raw, np.uint8, offset=1).reshape(used, -1)
    full = np.zeros((z.shape[1], 8), dtype=np.uint8)
    full[:, :used] = z.T
    u = full.reshape(-1).view("<u8")
    a = (u >> np.uint64(1)).astype(np.int64) ^ -(u & np.uint64(1)).astype(np.int64)
    return np.split(a, np.cumsum(sizes)[:-1])


def _encode(kind: str, z) -> tuple[list, dict]:
    if kind == "metrics":
        x = _log(z["x"][:, :, :4].astype(float)).reshape(-1, 4)
        day = z["day"].astype("datetime64[D]").astype(np.int64)
        return [_step(day), *(_step(x[:, i]) for i in range(4))], {}
    ts = _step(z["ts"])
    if kind == "funding":
        v, d = _whole(z["rate"])
        return [ts, v], {"d": d}
    if kind == "spot":
        c, d1 = _whole(z["close"])
        o, d2 = _whole(z["open"])
        d = max(d1, d2)
        c, o = c * 10 ** (d - d1), o * 10 ** (d - d2)
        return [ts, _step(c), o - np.concatenate([[0], c[:-1]])], {"d": d}
    if kind == "1d":
        return [ts, _step(_log(z["close"])), _step(_log(z["qvol"]))], {}
    p = [_whole(z[f]) for f in OHLC]
    d = max(x[1] for x in p)
    o, h, lo, c = (v * 10 ** (d - k) for v, k in p)
    share = np.round(40_000 * z["tbuy"] / np.maximum(z["qvol"], 1e-9)).astype(np.int64)
    return [ts, _step(c), o - np.concatenate([[0], c[:-1]]), h - np.maximum(o, c), np.minimum(o, c) - lo, _step(_log(z["qvol"])), share], {"d": d}


def _decode(kind: str, c: list, meta: dict) -> dict:
    if kind == "metrics":
        x = np.stack([_exp(np.cumsum(v), np.nan) for v in c[1:]] + [np.full(len(c[1]), np.nan)], -1).reshape(-1, 24, 5)
        return {"day": np.cumsum(c[0]).astype("datetime64[D]").astype("U10"), "x": x.astype(np.float32)}
    ts = np.cumsum(c[0])
    if kind == "funding":
        return {"ts": ts, "rate": c[1] / 10.0 ** meta["d"]}
    if kind == "1d":
        q, close = _exp(np.cumsum(c[2]), 0.0), _exp(np.cumsum(c[1]), np.nan)
        return {"ts": ts, "open": close, "high": close, "low": close, "close": close, "qvol": q, "tbuy": q / 2}
    s = 10.0 ** meta["d"]
    close = np.cumsum(c[1])
    o = c[2] + np.concatenate([[0], close[:-1]])
    if kind == "spot":
        return {"ts": ts, "open": o / s, "close": close / s}
    q = _exp(np.cumsum(c[5]), 0.0)
    return {"ts": ts, "open": o / s, "high": (c[3] + np.maximum(o, close)) / s, "low": (np.minimum(o, close) - c[4]) / s,
            "close": close / s, "qvol": q, "tbuy": q * c[6] / 40_000}


KINDS = ("1h", "1d", "funding", "spot", "metrics")


def _cut(kind: str, z, until: int) -> dict:
    """Nur vollständige Monate: Die laufenden Tage lädt data.main() jedes Mal frisch, bis die Monatsdatei da ist."""
    z = {k: z[k] for k in z.files if k != "full"}
    ok = z["day"].astype("datetime64[D]").astype(np.int64) < until if kind == "metrics" else z["ts"] < until * 24 * HOUR
    return {k: v[ok] for k, v in z.items()}


def _pack_part(args) -> int:
    kind, part, files, until = args
    head, by_column = [], []
    for f in files:
        z = _cut(kind, np.load(f), until)
        if not len(z["day" if kind == "metrics" else "ts"]):
            continue
        cols, meta = _encode(kind, z)
        head.append([f.stem, [len(c) for c in cols], meta])
        by_column.append(cols)
    if not head:
        return 0
    streams = [_bytes([c[i] for c in by_column]) for i in range(len(by_column[0]))]
    index = json.dumps([[len(s) for s in streams], head]).encode()
    raw = lzma.compress(len(index).to_bytes(4, "little") + index + b"".join(streams), preset=6)
    (STORE / f"{kind}-{part}.xz").write_bytes(raw)
    return len(raw)


def _missing(until: str) -> int:
    """So viele alte Coin-Tage der Positionierung müsste jeder Lauf trotz Paket frisch laden."""
    def known(s):
        f = ROOT / "metrics" / f"{s}.npz"
        return set(np.load(f)["day"].tolist()) if f.exists() else set()
    return sum(len(set(days) - known(s)) for s, days in metric_days(str(np.datetime64(until, "D") - np.timedelta64(1, "D"))).items())


def pack(until: str) -> None:
    """Alles bis vor den Tag `until` (ein Monatserster)."""
    if n := _missing(until):
        raise SystemExit(f"Es fehlen {n} Coin-Tage der Positionierung. Zuerst python -m quantoffice.data laufen lassen.")
    STORE.mkdir(exist_ok=True)
    for f in STORE.glob("*.xz"):
        f.unlink()
    end, jobs = int(np.datetime64(until, "D").astype(int)), []
    for kind, n in zip(KINDS, (8, 1, 1, 1, 4)):
        files = sorted((ROOT / kind).glob("*.npz"))
        jobs += [(kind, i, files[i::n], end) for i in range(n)]
    with ProcessPoolExecutor() as ex:
        for j, size in zip(jobs, ex.map(_pack_part, jobs)):
            print(f"{j[0]}-{j[1]}: {size / 1e6:.1f} MB", flush=True)
    (STORE / "frozen.txt").write_text(str(np.datetime64(until, "M") - np.timedelta64(1, "M")), encoding="utf-8")


def _unpack_part(f: Path) -> int:
    kind = f.stem.rsplit("-", 1)[0]
    raw = lzma.decompress(f.read_bytes())
    n = int.from_bytes(raw[:4], "little")
    lengths, head = json.loads(raw[4:4 + n])
    at, columns = 4 + n, []
    for i, size in enumerate(lengths):
        columns.append(_columns(raw[at:at + size], [h[1][i] for h in head]))
        at += size
    folder = ROOT / kind
    folder.mkdir(parents=True, exist_ok=True)
    for j, (name, _, meta) in enumerate(head):
        np.savez(folder / f"{name}.npz", **_decode(kind, [c[j] for c in columns], meta))
    return len(head)


def unpack() -> bool:
    """Nur auf einem frischen Rechner. Schon geladene Originaldaten werden nie überschrieben."""
    if (ROOT / "1h").exists() or not STORE.exists():
        return False
    ROOT.mkdir(parents=True, exist_ok=True)
    shutil.copy(STORE / "frozen.txt", ROOT)
    with ProcessPoolExecutor() as ex:
        n = sum(ex.map(_unpack_part, sorted(STORE.glob("*.xz"))))
    print(f"Historie entpackt: {n} Dateien", flush=True)
    return True


if __name__ == "__main__":
    pack(sys.argv[1] if len(sys.argv) > 1 else str(np.datetime64("now", "M")) + "-01")

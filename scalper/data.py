"""Historische 1m-Daten von Binance USD-M Perpetuals (öffentlich, data.binance.vision)."""
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://data.binance.vision/data/futures/um/monthly/klines/{s}/1m/{s}-1m-{m}.zip"


def download(symbol: str, months: list[str], out_dir: str = "data") -> pd.DataFrame:
    Path(out_dir).mkdir(exist_ok=True)
    frames = []
    for m in months:
        f = Path(out_dir) / f"{symbol}-1m-{m}.csv"
        if not f.exists():
            raw = urllib.request.urlopen(URL.format(s=symbol, m=m), timeout=60).read()
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                f.write_bytes(z.read(z.namelist()[0]))
        frames.append(load_csv(f))
    return pd.concat(frames).sort_index()


def load_csv(path) -> pd.DataFrame:
    df = pd.read_csv(path, header=None, usecols=range(6))
    if not str(df.iloc[0, 0]).isdigit():          # Header-Zeile vorhanden
        df = df.iloc[1:]
    df.columns = ["ts", "open", "high", "low", "close", "volume"]
    df.index = pd.to_datetime(df.pop("ts").astype("int64"), unit="ms", utc=True)
    return df.astype(float)


if __name__ == "__main__":
    download(sys.argv[1], sys.argv[2:])

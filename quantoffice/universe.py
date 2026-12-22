"""Welche Coins darf das Team in welchem Monat handeln?

Für jeden Monat: die N meistgehandelten USDT-Perps der letzten 30 Tage VOR Monatsbeginn, die
mindestens 60 Tage gelistet sind. Coins, die später pleitegingen, sind also dabei, solange sie
damals groß genug waren. Es wird nie in die Zukunft geschaut.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

ROOT = Path("data/office")
N_UNIVERSE = 40
VOLUME_DAYS = 30
MIN_HISTORY_DAYS = 60
MAY_LACK = 3                 # so viele Tage vor dem Monatsersten dürfen noch fehlen. Die Liste ist dann vorläufig

# Keine freien Krypto-Kurse: Stablecoins, Index-Kontrakte, tokenisiertes Gold
NOT_A_COIN = set("USDC BUSD TUSD USDP FDUSD USDE USD1 BTCDOM DEFI FOOTBALL BLUEBIRD PAXG XAUT USTC".split())

# Aktien, ETFs, Rohstoffe und Währungen, die Binance seit Ende 2025 ebenfalls als Perps führt.
# Anlageklasse, nicht Wertentwicklung, entscheidet: andere Handelszeiten, andere Treiber.
TRADFI = set("""
AAOI AAPL ABBV ACN ADBE AGPU AKAM ALAB AMAT AMC AMD AMDL AMGN AMZN ANET ANTHROPIC APLD APP ARM ASML ASTS
AVGO AXTI BABA BAC BE BITO BMNR BOT BRKB BWET BX BYD BZ CBRS CCJ CEG CIEN CL COHR COIN COPPER COST CRCL
CRDO CRML CRM CRWD CRWV CSCO CSOPSAMSUNG2L CSOPSKHYNIX2L CVNA CVX CXMT CYPH DDOG DELL DIS DJT DKNG DRAM
EBAY EQT EWJ EWT EWY EWZ EWZS FLEX FLNC FRHC FWDI GDX GEV GIGADEV GLW GME GOOGL GPRO GS GTLB HANMI HD
HIMS HIVE HK0625 HK0700 HK0992 HK1810 HK1888 HOOD HPE HUT HYUNDAI IBIT IBKR IBM IGV INTC INTW IONQ IREN
IRYS IWM JNJ JPM KLAC KODEX200 KORU KSTR KUAISHOU LGELECTRONICS LITE LLY LRCX MARA MCD MDB MEITUAN MELI
META MINIMAX MP MRK MRNA MRVL MSFT MSTR MSTU MU MUU MVLL NATGAS NAVER NBIS NET NFLX NKE NOK NOW NVDA NVDL
NVO OKLO ONDS OPENAI ORCL PANW PATH PAYP PDD PENG PFE PLTR POPMART PYPL QCOM QNTX QQQ RDDT RDW RIVN RKLB
SAMSUNG SAMSUNGEM SHOP SKDD SKHY SKHYNIX SKUU SMCI SMH SMR SNDK SNOW SNPS SNXX SOFI SONY SOXL SOXS SOXX
SPCX SPY SQQQ STRC STXX TBT TEAM TEM TENCENT TER TMF TQQQ TSLA TSLL TSM TTWO TXN TZA UBER UNH UNITREE
URNM USAR USDBRL UVXY VKTX VRT VST WDC WEN WMT XAG XAU XBI XIAOMI XLE XOM XPD XPT ZHIPU ZHONGJI ZM ZS
""".split())


def is_crypto(sym: str) -> bool:
    base = sym[:-4]
    return base not in NOT_A_COIN and base not in TRADFI


def load_daily(until: str | None = None):
    """Tages-Schlusskurse und Umsätze aller Coins als Matrix (Tage x Coins)."""
    files = sorted((ROOT / "1d").glob("*.npz"))
    files = [f for f in files if is_crypto(f.stem)]
    raw = {f.stem: np.load(f) for f in files}
    end = max(int(z["ts"][-1]) for z in raw.values()) // 86_400_000
    if until:
        end = min(end, int(np.datetime64(until, "D").astype(int)))
    start = int(np.datetime64("2020-01-01", "D").astype(int))
    days = np.arange(start, end + 1)
    syms = list(raw)
    qvol = np.full((len(days), len(syms)), np.nan)
    close = np.full_like(qvol, np.nan)
    for j, s in enumerate(syms):
        d = raw[s]["ts"] // 86_400_000 - start
        ok = (d >= 0) & (d < len(days))
        qvol[d[ok], j] = raw[s]["qvol"][ok]
        close[d[ok], j] = raw[s]["close"][ok]
    return days.astype("datetime64[D]"), syms, close, qvol


def monthly_universe(n: int = N_UNIVERSE, until: str | None = None) -> dict[str, list[str]]:
    """{'2022-05': ['BTCUSDT', ...]} – Rangliste nach Median-Umsatz der 30 Tage vor dem Monat.

    Auch für den Monat direkt nach den Daten: Seine Liste steht am Vorabend fest. Fehlen im Archiv noch bis zu drei
    Tage, zählen die vorhandenen, und die Liste wird beim nächsten Lauf endgültig."""
    days, syms, _, qvol = load_daily(until)
    out = {}
    ahead = days[-1] + np.arange(1, MAY_LACK + 2).astype("timedelta64[D]")
    for m in np.unique(np.append(days, ahead).astype("datetime64[M]")):
        k = int((m.astype("datetime64[D]") - days[0]).astype(int))
        if k < MIN_HISTORY_DAYS:
            continue
        window = qvol[k - VOLUME_DAYS:k]
        listed = np.isfinite(qvol[k - MIN_HISTORY_DAYS]) & np.isfinite(window[-1])
        med = np.where(listed, np.nanmedian(np.where(np.isfinite(window), window, 0), axis=0), -1)
        order = np.argsort(-med, kind="stable")[:n]
        out[str(m)] = [syms[j] for j in order if med[j] > 0]
    return out


def ever_in_universe(n: int = N_UNIVERSE) -> list[str]:
    return sorted({s for month in monthly_universe(n).values() for s in month})

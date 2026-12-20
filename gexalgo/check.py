"""Prüf-Befehl: Holt die echte NDX- (und QQQ-) Optionskette von Cboe und zeigt die Walls
mit verschiedenen Einstellungen. Zum Vergleich mit GEX-Webseiten (ZeroGEX, GEXmetrix ...).

    python -m gexalgo.check
"""
from __future__ import annotations

import pandas as pd

from .cboe import fetch_chain, spot_of
from .gex import chain_to_frame, gex_profile, levels_from_profile

WINDOWS = [("nur 0DTE", 0), ("bis 7 Tage", 7), ("bis 45 Tage (Standard)", 45), ("alle Verfälle", 3650)]


def show(name: str, symbol: str, scale_to: float | None = None):
    data = fetch_chain(symbol)
    spot = spot_of(data)
    chain = chain_to_frame(data["options"])
    asof = pd.Timestamp.now(tz="America/New_York")
    f = scale_to / spot if scale_to else 1.0
    print(f"\n=== {name}: Spot {spot:,.2f}"
          + (f"  (umgerechnet auf NDX, Faktor {f:.3f})" if scale_to else "")
          + f" | {len(chain):,} Optionen, Open Interest gesamt {chain['oi'].sum():,.0f}")
    print(f"{'Verfälle':<24}{'Call Wall':>12}{'Put Wall':>12}{'Zero Gamma':>12}")
    for label, dte in WINDOWS:
        prof = gex_profile(chain, spot, asof, max_dte=dte)
        if prof.empty:
            print(f"{label:<24}{'–':>12}")
            continue
        lv = levels_from_profile(prof, spot)
        print(f"{label:<24}{lv.call_wall * f:>12,.0f}{lv.put_wall * f:>12,.0f}{lv.zero_gamma * f:>12,.0f}")
    prof = gex_profile(chain, spot, asof, max_dte=45)
    for col, title in (("C", "Größte Call-Strikes"), ("P", "Größte Put-Strikes")):
        s = prof[col].abs()
        s = s[s > 0]
        top = (s / s.sum() * 100).sort_values(ascending=False).head(3)
        print(f"  {title} (bis 45 Tage): " + ", ".join(f"{k * f:,.0f} ({v:.0f} %)" for k, v in top.items()))
    return spot


def main():
    ndx = show("NDX-Optionen", "_NDX")
    try:
        show("QQQ-Optionen", "QQQ", scale_to=ndx)
    except Exception as e:  # QQQ ist nur zum Vergleich
        print(f"\nQQQ nicht abrufbar: {e}")
    print("\nVergleich: NDX-Seite von gexmetrix.com oder zerogex.io öffnen (gleicher Handelstag).")
    print("Liegen Call/Put Wall dort beim selben Strike oder max. ein Strike daneben, passt die Rechnung.")


if __name__ == "__main__":
    main()

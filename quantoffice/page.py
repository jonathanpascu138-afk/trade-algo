"""Das Büro als eine einzige Datei: office/quant-buero.html. Doppelklick genügt, kein Server nötig.

  python -m quantoffice.page          # braucht office/data.json aus quantoffice.export

Das Demo-Konto steht nur in der Seite, die hourly.py und broker.py bauen, nicht in dieser Datei.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .export import OUT as DATA, now

WEB = Path(__file__).parent / "web"
OUT = Path("office/quant-buero.html")


def inline(code: str) -> str:
    """Kein Text darf das umgebende Script- oder Style-Element vorzeitig schließen."""
    return re.sub(r"</(script|style)", r"<\\/\1", code, flags=re.IGNORECASE)


def embed(data: str) -> str:
    """JSON gefahrlos ins Dokument: '<' kommt nur in Texten vor und darf dort als \\u003c stehen."""
    return data.replace("<", "\\u003c")


def build(data: str) -> str:
    html = (WEB / "index.html").read_text(encoding="utf-8")
    css = '<link rel="stylesheet" href="style.css">'
    assert css in html
    html = html.replace(css, "<style>\n" + inline((WEB / "style.css").read_text(encoding="utf-8")) + "</style>")
    html = html.replace("<script>\n", f'<script type="application/json" id="data">{embed(data)}</script>\n<script>\n', 1)
    return re.sub(r'<script src="([\w.]+)"></script>',
                  lambda m: "<script>\n" + inline((WEB / m[1]).read_text(encoding="utf-8")) + "\n</script>", html)


def main() -> None:
    small = now(json.loads(DATA.read_text(encoding="utf-8")))
    OUT.write_text(build(json.dumps(small, ensure_ascii=False, separators=(",", ":"))), encoding="utf-8")
    print(f"{OUT}: {OUT.stat().st_size / 1e6:.1f} MB. Doppelklick öffnet das Büro.")


if __name__ == "__main__":
    main()

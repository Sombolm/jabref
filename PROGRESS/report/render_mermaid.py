"""Render the Mermaid diagrams of the audit to SVG (vector, for the Markdown and the PDF export) and PNG (preview).

Sources: PROGRESS/report/diagrams/*.mmd  ->  PROGRESS/report/diagrams/<name>.svg and <name>.png

Works offline: it uses a local mermaid.min.js (from the Markdown Preview Enhanced VS Code extension, or the path in
the MERMAID_JS environment variable) and renders with headless Microsoft Edge (or the browser in BROWSER).
Labels are plain SVG text (htmlLabels off), so the SVG looks the same in any viewer and in the PDF.

Run from the repository root:  .venv/Scripts/python PROGRESS/report/render_mermaid.py
"""

from __future__ import annotations

import html
import os
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIAGRAMS = HERE / "diagrams"
HOME = Path.home()
MERMAID_JS = Path(os.environ.get("MERMAID_JS") or next(
    (HOME / ".vscode/extensions").glob("shd101wyy.markdown-preview-enhanced-*/crossnote/dependencies/mermaid/mermaid.min.js")))
BROWSER = os.environ.get("BROWSER") or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# same palette as the charts (PROGRESS/charts/generate_stage2_charts.py)
THEME = {
    "theme": "base",
    "fontFamily": "Segoe UI, Helvetica, Arial, sans-serif",
    "fontSize": "14px",
    "primaryColor": "#eef5fd",
    "primaryBorderColor": "#257de0",
    "primaryTextColor": "#1f2328",
    "lineColor": "#5b6470",
    "clusterBkg": "#f6f7f9",
    "clusterBorder": "#bdbdbd",
    "edgeLabelBackground": "#ffffff",
    "titleColor": "#1f2328",
}

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<script src="{js}"></script>
<style>body{{margin:0;background:#fff}} #out{{display:inline-block;padding:8px}}</style></head><body>
<pre id="src" style="display:none">{src}</pre><div id="out"></div>
<script>
mermaid.initialize({{startOnLoad:false, securityLevel:'loose', theme:'base', themeVariables:{theme},
  flowchart:{{htmlLabels:false, curve:'basis', nodeSpacing:28, rankSpacing:36, padding:10, wrappingWidth:260}}}});
mermaid.render('d', document.getElementById('src').textContent).then(r => {{
  document.getElementById('out').innerHTML = r.svg;
  const s = document.querySelector('#out svg');
  document.title = 'OK';
}}).catch(e => {{ document.title = 'ERR ' + e; }});
</script></body></html>"""


def browser(*args: str) -> str:
    return subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                           "--virtual-time-budget=8000", *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120).stdout


def render(mmd: Path) -> None:
    import json
    page = PAGE.format(js=MERMAID_JS.as_uri(), src=html.escape(mmd.read_text(encoding="utf-8")), theme=json.dumps(THEME))
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "page.html"
        f.write_text(page, encoding="utf-8")
        dom = browser("--dump-dom", f.as_uri())
        m = re.search(r"<title>(.*?)</title>", dom)
        if not m or not m.group(1).startswith("OK"):
            raise SystemExit(f"{mmd.name}: render failed: {m.group(1) if m else dom[:300]}")
        svg = re.search(r"<svg.*?</svg>", dom, re.S).group(0)
        # fixed size from the viewBox, so the image has its natural size in Markdown viewers and in the PDF
        vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
        w, h = int(round(vb[2])), int(round(vb[3]))
        svg = re.sub(r'<svg([^>]*?) width="100%"', rf'<svg\1 width="{w}" height="{h}"', svg, count=1)
        svg = re.sub(r'style="max-width: [^"]*"', "", svg, count=1)
        svg = svg.replace("<br>", "<br/>")
        if "xmlns=" not in svg[:300]:
            svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        out = mmd.with_suffix(".svg")
        out.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + svg, encoding="utf-8")
        # PNG preview at 2x, from the SVG itself
        png = mmd.with_suffix(".png")
        browser(f"--screenshot={png}", f"--window-size={w},{h}", "--force-device-scale-factor=2",
                "--hide-scrollbars", out.as_uri())
        print(f"{mmd.name}: {w}x{h} -> {out.name}, {png.name}")


def main() -> None:
    for mmd in sorted(DIAGRAMS.glob("*.mmd")):
        render(mmd)


if __name__ == "__main__":
    main()

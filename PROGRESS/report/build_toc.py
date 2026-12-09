"""Write the contents of PROGRESS/REPORT.md.

The block between <!-- toc:begin --> and <!-- toc:end --> is regenerated from the section headings
(## with a <span class="num">, plus unnumbered ## such as the glossary); every entry links to its section. Subsections (###) are not listed,
so that the contents fit on the first page next to the title block.  Figures and tables are
not listed: the text links to them where it mentions them, and the link check below covers them.

Page numbers come from a PDF exported with the Markdown PDF extension (--pdf): Chrome writes a
named destination for every linked id, and the script reads its page.  Without --pdf the page
numbers already in the block are kept.  Because the block has a fixed length, re-exporting after
this script does not move any page.  The script also fails if a link points to a missing anchor.

    python PROGRESS/report/build_toc.py [--pdf PROGRESS/REPORT.pdf]

Needs pypdfium2 only with --pdf.
"""
import argparse
import ctypes
import html
import re
import sys
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / "REPORT.md"
BEGIN, END = "<!-- toc:begin -->", "<!-- toc:end -->"


def slug(text):
    """githubSlugify of yzane.markdown-pdf for ASCII headings: drop punctuation, spaces to '-'."""
    text = re.sub(r"<[^>]+>", "", text).replace("`", "").strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text))


def plain(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text).replace("`", "")).strip()


def entries(md):
    body = md.split(END, 1)[1] if END in md else md
    fence, heads = False, []
    for line in body.split("\n"):
        if line.startswith("```"):
            fence = not fence
        m = None if fence else re.match(r'^(#{2,3}) <span class="num">([^<]+)</span> (.+)$', line)
        u = None if fence or m else re.match(r'^## ([^<#].*)$', line)
        if u:  # unnumbered section, e.g. the glossary
            heads.append((2, "", plain(u.group(1)), slug(u.group(1))))
        if m:
            num = m.group(2).replace("Appendix ", "")
            heads.append((len(m.group(1)), num, plain(m.group(3)), slug(f"{m.group(2)} {m.group(3)}")))
    figs = [(int(n), html.unescape(tt)) for n, tt in re.findall(r'<figure id="fig-(\d+)" data-title="([^"]+)"', body)]
    tabs = [(int(n), html.unescape(tt)) for n, tt in re.findall(r'id="tab-(\d+)" data-title="([^"]+)"', body)]
    return heads, figs, tabs


def pages_from_pdf(pdf):
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw

    doc = pdfium.PdfDocument(pdf)
    out = {}
    for i in range(raw.FPDF_CountNamedDests(doc.raw)):
        size = ctypes.c_long(0)
        raw.FPDF_GetNamedDest(doc.raw, i, None, ctypes.byref(size))
        buf = ctypes.create_string_buffer(size.value)
        dest = raw.FPDF_GetNamedDest(doc.raw, i, buf, ctypes.byref(size))
        name = buf.raw[: max(size.value - 2, 0)].decode("utf-16-le")
        out[name] = raw.FPDFDest_GetDestPageIndex(doc.raw, dest) + 1
    return out


def old_pages(md):
    block = md.split(BEGIN, 1)[1].split(END, 1)[0] if BEGIN in md else ""
    return dict(re.findall(r'href="#([^"]+)".*?<span class="p">(\d*)</span>', block))


def row(cls, anchor, num, title, page):
    return (f'<a class="{cls}" href="#{anchor}"><span class="n">{num}</span>'
            f'<span class="t">{html.escape(title, quote=False)}</span><span class="p">{page}</span></a>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf")
    args = ap.parse_args()
    md = REPORT.read_text(encoding="utf-8")
    heads, figs, tabs = entries(md)
    pages = old_pages(md)
    if args.pdf:
        pages.update(pages_from_pdf(args.pdf))
    pg = lambda a: pages.get(a, "")

    lines = [BEGIN, '<div class="toc">', '<div class="toc-title">Contents</div>']
    lines += [row("toc-1", a, n, t, pg(a)) for lvl, n, t, a in heads if lvl == 2]  # sections only
    lines += ["</div>", END]
    block = "\n".join(lines)

    if BEGIN in md:
        md = md.split(BEGIN, 1)[0] + block + md.split(END, 1)[1]
    else:
        sys.exit(f"{BEGIN} marker missing in {REPORT}")

    # link check: every internal target must exist
    ids = {a for _, _, _, a in heads} | {f"fig-{n}" for n, _ in figs} | {f"tab-{n}" for n, _ in tabs}
    ids |= set(re.findall(r'<a id="([^"]+)"></a>', md))
    targets = set(re.findall(r"\]\(#([^)]+)\)", md)) | set(re.findall(r'href="#([^"]+)"', md))
    missing = sorted(targets - ids)
    if missing:
        sys.exit("links to missing anchors: " + ", ".join(missing))
    blank = [h[3] for h in heads if h[0] == 2 and not pg(h[3])]

    REPORT.write_text(md, encoding="utf-8")
    print(f"{len(heads)} headings in the contents; {len(figs)} figures, {len(tabs)} tables; {len(targets)} link targets ok;"
          f" {len(blank)} entries without a page number")


if __name__ == "__main__":
    main()

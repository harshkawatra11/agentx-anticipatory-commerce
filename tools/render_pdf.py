"""Renders a small Markdown document (headings, paragraphs, numbered lists, bold, code) to an A4 PDF
with headless Chrome through Playwright, and reports the page count.

    python tools/render_pdf.py docs/architecture.md docs/architecture.pdf
"""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CSS = """
@page { size: A4; margin: 12mm 13mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.6pt; line-height: 1.38; color: #141824; }
h1 { font-size: 15pt; margin: 0 0 4px; } h2 { font-size: 11.5pt; margin: 10px 0 4px; }
p { margin: 0 0 6px; } ol, ul { margin: 0 0 6px; padding-left: 18px; } li { margin: 0 0 3px; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #eef0f6; padding: 0 3px; border-radius: 3px; }
strong { color: #2a2f7a; }
"""


def inline(text):
    t = html.escape(text)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t)
    return t


def md_to_html(md):
    out, para, lst = [], [], None

    def flush():
        nonlocal para, lst
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if lst:
            tag, items = lst
            out.append("<{0}>{1}</{0}>".format(tag, "".join("<li>" + inline(i) + "</li>" for i in items)))
            lst = None

    for line in md.splitlines():
        s = line.rstrip()
        m = re.match(r"^(#{1,3}) (.*)", s)
        if m:
            flush()
            out.append("<h{0}>{1}</h{0}>".format(len(m.group(1)), inline(m.group(2))))
            continue
        m = re.match(r"^\s*(\d+\.|[*-]) (.*)", s)
        if m:
            if para:
                out.append("<p>" + inline(" ".join(para)) + "</p>")
                para = []
            tag = "ol" if m.group(1)[0].isdigit() else "ul"
            if lst is None or lst[0] != tag:
                flush()
                lst = (tag, [])
            lst[1].append(m.group(2))
            continue
        if not s:
            flush()
            continue
        if lst is not None and line.startswith("   "):
            lst[1][-1] += " " + s.strip()
            continue
        flush() if lst else None
        para.append(s.strip())
    flush()
    return "<!doctype html><meta charset='utf-8'><style>{}</style>{}".format(CSS, "".join(out))


def main(src, dst):
    page = md_to_html(Path(src).read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp()) / "doc.html"
    tmp.write_text(page, encoding="utf-8")
    js = """
const { chromium } = require('@playwright/test');
(async () => {
  const b = await chromium.launch({ channel: 'chrome' });
  const p = await b.newPage();
  await p.goto(process.argv[2]);
  await p.pdf({ path: process.argv[3], format: 'A4', printBackground: true, preferCSSPageSize: true });
  await b.close();
})();
"""
    runner = ROOT / "web" / "render.tmp.cjs"
    runner.write_text(js, encoding="utf-8")
    try:
        subprocess.run(["node", str(runner), tmp.as_uri(), str(Path(dst).resolve())], check=True, cwd=ROOT / "web")
    finally:
        runner.unlink()
    data = Path(dst).read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page[^s]", data))
    print("wrote {} ({} page{})".format(dst, pages, "" if pages == 1 else "s"))
    return pages


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

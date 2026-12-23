"""Render the local review packet with python-markdown. No browser scripts or remote assets."""

import re
from pathlib import Path

import markdown

folder = Path(__file__).resolve().parents[1] / "docs/phase2"
topics = {
    "REPORT": "Summary",
    "performance": "Performance",
    "verification": "QA & platforms",
    "ux": "Design",
    "naming": "Names",
    "licensing": "License",
    "dependencies": "Dependencies",
}
blocks = []
for slug in topics:
    html = markdown.markdown(
        (folder / f"{slug}.md").read_text(encoding="utf-8"),
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
    )
    html = re.sub(
        r"<table>",
        '<div class="table" tabindex="0" role="region" aria-label="Scrollable data table"><table>',
        html,
    ).replace("</table>", "</table></div>")
    html = html.replace(' id="', f' id="{slug}-')
    if slug == "REPORT":
        html = re.sub(
            r'<br\s*/?>\s*<a href="performance.md">Performance and raw evidence.*?</p>',
            "</p>",
            html,
            count=1,
        )
    for doc in topics:
        html = re.sub(
            r'href="' + doc + r'\.md(#[^"]*)?"',
            lambda m, doc=doc: (
                'href="#' + doc + (("-" + m[1][1:]) if m[1] else "") + '"'
            ),
            html,
        )
    html = re.sub(r"<img (.*?) />", r'<img loading="lazy" \1 />', html)
    blocks.append(f'<section id="{slug}">{html}</section>')

nav = "".join(f'<a href="#{key}">{value}</a>' for key, value in topics.items())
template = """<!doctype html>
<html lang="en">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'">
<title>LogVeil · Phase 2 engineering review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#fafaf6;color:#172d25;font:16px/1.63 system-ui,sans-serif}
header{padding:24px 5%;background:#142b22;color:#fbfff6;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header b{font-size:24px;letter-spacing:-1px}header span{font:13px monospace;color:#c8eea6}
nav{position:sticky;top:0;z-index:1;padding:0 5%;display:flex;gap:24px;white-space:nowrap;overflow:auto;border-bottom:1px solid #d0dcd3;background:#fafaf6}
nav a{color:#1a382f;text-decoration:none;padding:16px 0;font-size:14px;font-weight:600}nav a:hover{color:#05643f;text-decoration:underline}
main{margin:auto;width:min(90%,1090px)}section{padding:56px 0;border-bottom:2px solid #264331;scroll-margin-top:50px;overflow-wrap:anywhere}
h1,h2,h3{letter-spacing:-.04em;line-height:1.13;text-wrap:balance;scroll-margin-top:86px}
h1{font-size:clamp(38px,5vw,65px);margin:0 0 28px}h2{font-size:clamp(25px,3vw,36px);margin-top:1.4em}
a{color:#13603e;text-underline-offset:3px}a:focus-visible,.table:focus-visible{outline:3px solid #589441;outline-offset:2px}
img{width:100%;height:auto}p,li{max-width:86ch}li{margin:.6em 0}pre,code{font-family:Consolas,monospace;font-size:.93em}
code{background:#e6efe5;padding:.1em .3em;border-radius:3px}pre{padding:20px;overflow:auto;background:#132a22;color:#ecf8de}pre code{background:none}
.table{overflow:auto;margin:24px 0}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.5;font-variant-numeric:tabular-nums}
th,td{text-align:left;vertical-align:top;padding:12px;border-bottom:1px solid #d3ded0;min-width:105px;overflow-wrap:normal}
th{background:#dcebd3}tr:nth-child(even){background:#f2f4ed}td:first-child,th:first-child{font-weight:600;min-width:138px}
#naming th:last-child{min-width:184px}#naming td,#naming th{padding:10px;min-width:76px}
#naming td:first-child{white-space:nowrap}#naming td:last-child{min-width:180px}
@media(max-width:660px){body{font-size:15px}section{padding:30px 0}nav{gap:18px}ol,ul{padding-left:20px}}
@media print{nav{display:none}section{break-before:page}main{width:100%}table{font-size:9px}th,td{min-width:0}.table,pre{overflow:visible}pre{white-space:pre-wrap}}
</style>
<header><b>LogVeil</b><span>PRIVATE &nbsp; / &nbsp; ENGINEERING REVIEW &nbsp; · &nbsp; 02</span></header>
<nav aria-label="Review">NAVIGATION<a href="gallery.html">Full screenshots ↗</a></nav>
<main>BLOCKS</main></html>"""
(folder / "index.html").write_text(
    template.replace("NAVIGATION", nav).replace("BLOCKS", "\n".join(blocks)),
    encoding="utf-8",
)

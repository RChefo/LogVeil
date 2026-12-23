"""Produce a local gallery and a portable GitHub-style Markdown review fixture."""

import html
import json
from pathlib import Path

import markdown

root = Path(__file__).resolve().parents[1]
review = root / "docs/phase4"
rows = json.loads((review / "screens/measurements.json").read_bytes())
links = []
sections = []
for row in rows:
    if row["device"] != "desktop":
        continue
    slug = row["route"].replace("/", "-")
    for theme in (
        ["", "-dark"] if slug in ("home", "docs", "playground", "benchmarks") else [""]
    ):
        id_ = slug + theme
        title = html.escape("Homepage" if slug == "home" else row["title"]) + (
            " · dark" if theme else ""
        )
        links.append(f'<a href="#{id_}">{title}</a>')
        pics = []
        for device, width in [("desktop", 1440), ("tablet", 820), ("mobile", 390)]:
            src = f"screens/{device}-{id_}.png"
            assert (review / src).is_file()
            pics.append(
                f'<a href="{src}">{device} · {width}px<img src="{src}" alt="{device} {title}"></a>'
            )
        sections.append(
            f'<section id="{id_}"><h2>{title}</h2><div>{"".join(pics)}</div></section>'
        )
(review / "gallery.html").write_text(
    """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>LogVeil · Rendered pages</title>
<style>
body{max-width:1430px;margin:32px auto;padding:0 4%;background:#eef1ea;color:#16271e;font:16px/1.6 system-ui}
h1,h2{font-weight:600;letter-spacing:-.04em;line-height:1.1}
h1{font-size:48px}h2{margin:8px 0 12px}a{color:#195938;text-underline-offset:4px}
nav{display:flex;flex-wrap:wrap;gap:8px 20px}nav a{padding-block:8px}
section{padding:24px 0 32px;border-top:1px solid #bdccbf;margin-top:24px}
section div{display:grid;grid-template-columns:1.78fr 1fr .5fr;gap:14px}
section a{font:13px monospace;text-decoration:none;display:block;text-transform:uppercase}
img{display:block;margin-top:10px;width:100%;box-shadow:0 1px 6px #1f452a16;border-radius:4px}
@media(max-width:680px){section div{display:block}section a{margin-bottom:20px}h1{font-size:36px}}
</style><body><h1>LogVeil / Browser review</h1><p>Local 0.1.0-rc.3 production build in Chrome. Select a capture for full resolution. All examples are synthetic.</p><nav>"""
    + " ".join(links)
    + "</nav>"
    + "".join(sections)
    + "</body></html>",
    encoding="utf8",
)

stage = root / ".local/phase4"
stage.mkdir(exist_ok=True, parents=True)
doc = markdown.markdown(
    (root / "README.md").read_text(encoding="utf8"),
    extensions=["fenced_code", "tables", "sane_lists"],
)
(stage / "readme.html").write_text(
    """<!doctype html><html lang="en"><meta charset="utf-8"><base href="../../">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>LogVeil · README</title>
<style>
*{box-sizing:border-box}body{max-width:920px;margin:24px auto;border:1px solid #d1d9e0;border-radius:6px;padding:28px 32px;font:16px/1.5 "Segoe UI",system-ui;color:#1f2328;overflow-wrap:anywhere}
img{max-width:100%;height:auto}h1,h2{padding-bottom:.3em;border-bottom:1px solid #d1d9e0}h1,h2,h3{font-weight:600;line-height:1.25}
p,pre,table,blockquote{margin:0 0 16px}blockquote{padding:0 1em;color:#59636e;border-left:.25em solid #d1d9e0}
pre,code{font-family:Consolas,monospace}pre{padding:16px;border-radius:6px;background:#f6f8fa;overflow:auto;line-height:1.45}
code{font-size:85%;background:#818b981f;border-radius:4px;padding:.2em .4em}pre code{background:none;padding:0}
a{color:#0969da;text-decoration:underline}table{border-collapse:collapse;display:block;max-width:100%;overflow:auto}td,th{padding:6px 13px;border:1px solid #d1d9e0}tr:nth-child(even){background:#f6f8fa}
@media(max-width:700px){body{padding:16px 14px;margin:0;border:0}td,th{padding:6px 8px;min-width:105px}}
</style><body>"""
    + doc
    + "</body></html>",
    encoding="utf8",
)

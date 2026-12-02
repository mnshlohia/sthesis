"""Convert briefs/YYYY-MM-DD.md to mobile-friendly HTML for email.

  python scripts/render_email.py briefs/2026-12-02.md   -> briefs/2026-12-02.html
"""
from __future__ import annotations

import sys
from pathlib import Path

import markdown

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:680px;margin:auto;padding:12px;color:#1a1a1a;line-height:1.45;font-size:15px}
h1{font-size:20px;margin:4px 0 12px} h2{font-size:16px;border-bottom:1px solid #ddd;padding-bottom:4px;margin-top:22px}
table{border-collapse:collapse;width:100%;font-size:13px} th,td{border-bottom:1px solid #eee;padding:5px 4px;text-align:left}
th{background:#f6f6f6} code{background:#f3f3f3;padding:0 3px;border-radius:3px}
blockquote{border-left:3px solid #c80;margin:8px 0;padding:4px 10px;background:#fff8ec}
small,.foot{color:#777;font-size:12px}
"""


def render(md_path: str) -> Path:
    p = Path(md_path)
    body = markdown.markdown(p.read_text(), extensions=["tables", "sane_lists"])
    html = f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'><style>{CSS}</style></head><body>{body}</body></html>"
    out = p.with_suffix(".html")
    out.write_text(html)
    return out


if __name__ == "__main__":
    print(render(sys.argv[1]))

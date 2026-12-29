#!/usr/bin/env python3
"""Add a "this is a preview" bar above the navbar of every rendered page.

Run only by the preview workflow (.github/workflows/preview.yml), after
rendering, so the bar never appears on the live site.

Usage: python3 scripts/add_preview_banner.py [site_dir]
"""
import re
import sys
from pathlib import Path

LIVE_URL = "https://" + (Path(__file__).resolve().parent.parent / "CNAME").read_text().strip()

TEXT = {
    "en": ("PREVIEW SITE: draft content, not the official website.", "Go to the official site"),
    "ja": ("プレビュー版：公開前の下書きです。正式なウェブサイトではありません。", "正式サイトへ"),
}


def banner(lang):
    message, link = TEXT[lang]
    url = LIVE_URL + ("/ja/" if lang == "ja" else "/")
    return (
        '<div role="note" style="background:#ffe69a;color:#1f2933;font-weight:600;'
        'text-align:center;padding:0.5rem 1rem;border-bottom:2px solid #d9a400;">'
        f'{message} <a href="{url}" style="color:#1f2933;text-decoration:underline;">{link}</a></div>'
    )


def main():
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
    pages = list(site.rglob("*.html"))
    count = 0
    for page in pages:
        html = page.read_text(encoding="utf-8")
        lang = "ja" if page.relative_to(site).parts[0] == "ja" else "en"
        # Inside Quarto's fixed header, so the page is padded to make room.
        html, n = re.subn(
            r'<header id="quarto-header"[^>]*>',
            lambda m: m[0] + banner(lang),
            html,
            count=1,
        )
        if n:
            page.write_text(html, encoding="utf-8")
            count += 1
    print(f"Added the preview banner to {count} of {len(pages)} pages")
    if not count:
        sys.exit("No page had a Quarto header; the banner was not added.")


if __name__ == "__main__":
    main()

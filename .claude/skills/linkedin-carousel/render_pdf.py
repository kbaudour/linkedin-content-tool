#!/usr/bin/env python3
"""
render_pdf.py  ·  Export a Kyle Baudour carousel to a print-ready PDF.

Drives the same @media print block baked into carousel-template.html that the
manual Chrome "Save as PDF" step used to trigger, but scriptably and
reproducibly. One .slide per 1080x1350 page, no margins, backgrounds on. The
output is the carousel document you upload to LinkedIn.

Setup (once per environment):
    pip install playwright
    python -m playwright install chromium

Usage:
    python render_pdf.py path/to/carousel.html
    # writes path/to/carousel.pdf next to the html

    python render_pdf.py path/to/carousel.html path/to/out.pdf
    # writes the PDF to an explicit path

After exporting, open the PDF and confirm the page count matches the slide
count and nothing is clipped at the page edges. Then upload as a document post.
"""
import sys
import pathlib
from playwright.sync_api import sync_playwright


def render_pdf(html_path: str, pdf_path: str = None):
    p = pathlib.Path(html_path).resolve()
    if not p.exists():
        sys.exit(f"Not found: {p}")
    out = pathlib.Path(pdf_path).resolve() if pdf_path else p.with_suffix(".pdf")
    url = "file://" + str(p)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(
            viewport={"width": 1080, "height": 1350},
            device_scale_factor=1,
        )
        page.goto(url)
        page.wait_for_timeout(2800)  # let Google Fonts load before printing
        page.emulate_media(media="print")
        page.pdf(
            path=str(out),
            width="1080px",
            height="1350px",
            print_background=True,
            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
        )
        browser.close()
    print(f"Wrote PDF: {out}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python render_pdf.py path/to/carousel.html [path/to/out.pdf]")
    render_pdf(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)

# TechClave DocExtract

Local-first PDF extraction, evolved from the original 2022 image scraper (preserved in img-scrape1.py).

## Install and run

    python -m pip install .
    docextract invoice.pdf catalogue.pdf --output extracted

Each input receives its own new directory with JSON (schema version 1), Markdown, per-page table CSVs and content-addressed images. Existing output directories are never overwritten. Exit code 1 indicates any failed or partial input; other inputs continue. Native text and heuristic table extraction use pdfplumber; image extraction uses pypdf. No cloud calls or API keys.

Python integration:

    from docextract import extract
    result = extract("invoice.pdf", "new-output-directory")

The Python API returns structured data and writes extracted images; the CLI also writes the document exports.

## Limits and safety

Only trusted local PDFs are supported in this release. Default input limit 50 MB, 500 pages. These are not a sandbox or decompression/memory limits. For untrusted input use isolated workers with resource and time limits; do not expose as a public API yet. Encrypted PDFs are rejected. Scanned pages use optional offline OCR; missing OCR dependencies or failures are reported. Complex layouts, inline images, masks and tables may be incomplete. Image bytes are those returned by pypdf, not guaranteed original encoded streams. A complete status means no detected extraction errors, not verified accuracy. Fatal errors may leave partial output directories; use a fresh directory on retry. CSVs contain raw extracted text and should be treated as untrusted when opening in spreadsheet software.

## Development

    python -m pip install ".[test]"
    python -m pytest

Roadmap: labelled image/table fixtures, isolated workers, improved OCR layout and bounding-box provenance, confidence evaluation, MCP/API integration. No accuracy targets have been demonstrated yet. New core avoids the legacy PyMuPDF dependency; licensing of the repository and all transitive dependencies must be reviewed before commercial distribution.

## Scanned documents (v0.3.0)

Install Tesseract separately (Ubuntu: sudo apt install tesseract-ocr; macOS: brew install tesseract; Windows: install Tesseract and add it to PATH). Install Python extras:

    python -m pip install ".[ocr]"
    docextract scan.pdf photo.png multipage.tiff -o extracted --ocr auto --lang eng

Auto mode recognizes pages with no native text or fewer than 20 characters and embedded images. Use --ocr always to handle mixed content on a single page; native text is retained separately. Use --ocr never for native-only extraction. OCR JSON includes words, pixel bounding boxes and engine-reported confidence (not calibrated accuracy). PDF rendering is capped at roughly 25 million pixels per page, OCR subprocess timeout 60 seconds per page. These do not sandbox malicious documents. Scanned table reconstruction and handwriting are not supported reliably. Install extra Tesseract language packs as needed. Only local PNG/JPEG/TIFF images and PDFs are supported.

"""Deterministic PDF extraction. Inputs must be trusted local files."""
import hashlib
from pathlib import Path
import pdfplumber
from pypdf import PdfReader

def extract(source, output, *, max_bytes=50_000_000, max_pages=500):
    source, output = Path(source), Path(output)
    with source.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("PDF exceeds input size limit")
    import io
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported")
    if len(reader.pages) > max_pages:
        raise ValueError("PDF exceeds page limit")
    output.mkdir(parents=True, exist_ok=False)
    images = output / "images"
    images.mkdir()
    result = {"schema_version": 1, "source": source.name,
              "sha256": hashlib.sha256(data).hexdigest(),
              "metadata": {str(k): str(v) for k, v in (reader.metadata or {}).items()},
              "pages": [], "warnings": []}
    seen = {}
    with pdfplumber.open(io.BytesIO(data)) as layout:
        for number, (page, layout_page) in enumerate(zip(reader.pages, layout.pages), 1):
            record = {"page": number, "text": "", "tables": [], "images": [], "warnings": []}
            for key, operation in (
                ("text", lambda: layout_page.extract_text() or ""),
                ("tables", layout_page.extract_tables),
            ):
                try:
                    record[key] = operation()
                except Exception as exc:
                    record["warnings"].append(f"{key}: {type(exc).__name__}")
            if not record["text"].strip():
                record["warnings"].append("No native text; OCR may be required")
            try:
                for image in page.images:
                    payload = image.data
                    digest = hashlib.sha256(payload).hexdigest()
                    if digest not in seen:
                        suffix = Path(image.name).suffix.lower()
                        if suffix not in {".png", ".jpg", ".jpeg", ".jp2", ".tif", ".tiff", ".bmp", ".gif"}:
                            suffix = ".bin"
                        target = images / (digest + suffix)
                        target.write_bytes(payload)
                        seen[digest] = target.relative_to(output).as_posix()
                    record["images"].append({"sha256": digest, "path": seen[digest]})
            except Exception as exc:
                record["warnings"].append(f"images: {type(exc).__name__}")
            result["pages"].append(record)
    result["status"] = "partial" if any(p["warnings"] for p in result["pages"]) else "complete"
    return result

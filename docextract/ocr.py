"""Optional offline OCR. Coordinates are pixels in the preprocessed image."""
import io
from pathlib import Path

def recognize(image, *, lang="eng", timeout=60):
    import pytesseract
    from PIL import ImageOps
    image = ImageOps.autocontrast(ImageOps.grayscale(image))
    data = pytesseract.image_to_data(image, lang=lang, config="--psm 3",
                                    output_type=pytesseract.Output.DICT, timeout=timeout)
    words, lines = [], {}
    for i, value in enumerate(data["text"]):
        value = value.strip()
        if not value:
            continue
        confidence = float(data["conf"][i])
        box = [int(data[k][i]) for k in ("left", "top", "width", "height")]
        words.append({"text": value, "confidence": confidence, "box": box})
        key = tuple(data[k][i] for k in ("page_num", "block_num", "par_num", "line_num"))
        lines.setdefault(key, []).append(value)
    return {"text": "\n".join(" ".join(line) for line in lines.values()),
            "words": words, "coordinate_system": "pixel_xywh_top_left",
            "image_size": list(image.size),
            "mean_confidence": sum(w["confidence"] for w in words)/len(words) if words else None}

def pdf_page(data, index, *, lang="eng", dpi=300, max_pixels=25_000_000):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(data)
    try:
        page = doc[index]
        try:
            width, height = page.get_size()
            scale = dpi / 72
            if width * height * scale**2 > max_pixels:
                scale = (max_pixels / (width * height))**0.5 * 0.99
            bitmap = page.render(scale=scale)
            try:
                result = recognize(bitmap.to_pil(), lang=lang)
                result["effective_dpi"] = scale * 72
                return result
            finally:
                bitmap.close()
        finally:
            page.close()
    finally:
        doc.close()

def image_pages(data, *, lang="eng", max_pages=500, max_pixels=25_000_000):
    from PIL import Image, ImageOps
    with Image.open(io.BytesIO(data)) as image:
        if image.format not in {"PNG", "JPEG", "TIFF"}:
            raise ValueError("Unsupported image format")
        count = getattr(image, "n_frames", 1)
        if count > max_pages:
            raise ValueError("Image exceeds page limit")
        for index in range(count):
            image.seek(index)
            if image.width * image.height > max_pixels:
                raise ValueError("Image exceeds pixel limit")
            yield recognize(ImageOps.exif_transpose(image), lang=lang)

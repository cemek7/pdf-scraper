import shutil
import pytest
from docextract import extract

pytest.importorskip("pytesseract")
pytest.importorskip("pypdfium2")
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas

pytestmark = pytest.mark.skipif(not shutil.which("tesseract"), reason="Tesseract unavailable")

def make_scan(tmp_path):
    image = Image.new("RGB", (1200, 400), "white")
    font = ImageFont.load_default(size=64)
    ImageDraw.Draw(image).text((60, 100), "TECHCLAVE INVOICE 12345", font=font, fill="black")
    path = tmp_path / "scan.png"
    image.save(path)
    return path

def test_image(tmp_path):
    result = extract(make_scan(tmp_path), tmp_path / "out")
    page = result["pages"][0]
    assert "12345" in page["text"]
    assert page["text_source"] == "ocr"
    assert page["ocr"]["words"]

def test_mixed_pdf(tmp_path):
    scan = make_scan(tmp_path)
    source = tmp_path / "mixed.pdf"
    c = canvas.Canvas(str(source))
    c.drawString(72, 700, "Native document content")
    c.showPage()
    c.drawImage(str(scan), 40, 400, width=500, height=167)
    c.showPage()
    c.save()
    result = extract(source, tmp_path / "out")
    assert result["pages"][0]["text_source"] == "native"
    assert result["pages"][1]["text_source"] == "ocr"
    assert "12345" in result["pages"][1]["text"]

def test_disabled(tmp_path):
    with pytest.raises(ValueError, match="requires OCR"):
        extract(make_scan(tmp_path), tmp_path / "out", ocr="never")

import json
import pytest
from reportlab.pdfgen import canvas
from pypdf import PdfWriter
from docextract import extract
from docextract.cli import main

@pytest.fixture
def sample(tmp_path):
    path = tmp_path / "sample.pdf"
    c = canvas.Canvas(str(path))
    c.drawString(72, 700, "TechClave sample")
    c.showPage()
    c.save()
    return path

def test_text_and_provenance(sample, tmp_path):
    result = extract(sample, tmp_path / "out")
    assert result["status"] == "complete"
    assert result["pages"][0]["page"] == 1
    assert "TechClave sample" in result["pages"][0]["text"]
    assert len(result["sha256"]) == 64

def test_no_overwrite(sample, tmp_path):
    target = tmp_path / "out"
    extract(sample, target)
    with pytest.raises(FileExistsError):
        extract(sample, target)

def test_size_limit(sample, tmp_path):
    with pytest.raises(ValueError, match="size limit"):
        extract(sample, tmp_path / "out", max_bytes=1)

def test_encrypted(tmp_path):
    path = tmp_path / "locked.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.encrypt("secret")
    with path.open("wb") as handle:
        writer.write(handle)
    with pytest.raises(ValueError, match="Encrypted"):
        extract(path, tmp_path / "out")

def test_cli(sample, tmp_path):
    output = tmp_path / "batch"
    assert main([str(sample), "-o", str(output)]) == 0
    result = json.loads((output / "0001-sample" / "document.json").read_text())
    assert result["status"] == "complete"
    assert main([str(sample), "-o", str(output)]) == 1

def test_blank_page(tmp_path):
    path = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    with path.open("wb") as handle:
        writer.write(handle)
    result = extract(path, tmp_path / "out")
    assert result["status"] == "partial"
    assert result["pages"][0]["warnings"]

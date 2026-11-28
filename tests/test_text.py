import pytest

from app.text import EmptyDocumentError, UnsupportedFileError, file_to_text


def make_pdf(text: str) -> bytes:
    """Build a minimal one-page PDF containing `text`."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def test_plain_text_upload():
    assert file_to_text(b"  Invoice #42  ", "text/plain") == "Invoice #42"


def test_pdf_upload():
    text = file_to_text(make_pdf("Invoice INV-001 Total 99.00"), "application/pdf")
    assert "INV-001" in text


def test_type_detected_from_filename():
    assert file_to_text(b"Receipt", None, "receipt.TXT") == "Receipt"


def test_unsupported_type():
    with pytest.raises(UnsupportedFileError):
        file_to_text(b"\x89PNG", "image/png", "scan.png")


def test_empty_document():
    with pytest.raises(EmptyDocumentError):
        file_to_text(b"   \n ", "text/plain")

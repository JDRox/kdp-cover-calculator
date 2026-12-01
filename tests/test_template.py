"""The optional PDF guide is a real, internally consistent PDF."""

from __future__ import annotations

from kdp_cover import calculate
from kdp_cover.template import build_template, write_template


def test_template_pdf_uses_the_cover_size_and_a_valid_xref() -> None:
    cover = calculate(300, "6x9", paper="white")
    data = build_template(cover)
    assert data.startswith(b"%PDF-1.4\n")
    assert data.rstrip(b"\n").endswith(b"%%EOF")
    # 12.9256 in * 72 = 930.6432 pt; 9.25 in * 72 = 666 pt.
    assert b"930.6432" in data
    assert b"666.0000" in data
    assert b"(BACK)" in data
    assert b"(FRONT)" in data
    assert b"(BARCODE)" in data
    assert b"0.6756" in data

    marker = b"\nstartxref\n"
    start = data.rfind(marker)
    xref_at = int(data[start + len(marker) :].splitlines()[0])
    assert data[xref_at:].startswith(b"xref\n")
    body = data[xref_at:].split(b"trailer", 1)[0]
    offsets = []
    for line in body.splitlines()[2:]:
        if not line.strip():
            continue
        offset, _generation, flag = line.split()
        if flag == b"n":
            offsets.append(int(offset))
    assert offsets
    for number, offset in enumerate(offsets, start=1):
        assert data[offset:].startswith(f"{number} 0 obj\n".encode())


def test_write_template(tmp_path) -> None:  # type: ignore[no-untyped-def]
    path = tmp_path / "guide.pdf"
    write_template(calculate(120, "5x8", paper="cream"), str(path))
    assert path.read_bytes().startswith(b"%PDF-1.4\n")

"""A two-page PDF cover guide, drawn with the standard library.

Page 1 is the full wrap at actual size (72 points per inch): bleed, trim
panels, safe areas, and the suggested barcode box. Page 2 is the same text
report the CLI prints. Nothing here is a print-ready cover; it is a guide.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from kdp_cover.models import CoverResult, Rect
from kdp_cover.report import render_text


def write_template(result: CoverResult, path: str) -> None:
    Path(path).write_bytes(build_template(result))


def build_template(result: CoverResult) -> bytes:
    page_one = _guide_page(result)
    page_two = _notes_page(render_text(result))
    font = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>",
        _page(page_one[0], page_one[1], contents="4 0 R"),
        _stream(page_one[2]),
        _page(page_two[0], page_two[1], contents="6 0 R"),
        _stream(page_two[2]),
        font,
    ]
    return _document(objects)


def _guide_page(result: CoverResult) -> tuple[str, str, bytes]:
    width = _pt(result.full_width.inches)
    height = _pt(result.full_height.inches)
    commands = [
        _fill(0, 0, result.full_width.inches, result.full_height.inches, (0.86, 0.86, 0.86)),
        _fill_rect(result.back_trim, (1, 1, 1)),
        _fill_rect(result.front_trim, (1, 1, 1)),
        _fill_rect(result.spine_trim, (0.75, 0.86, 0.95)),
        _stroke_rect(result.back_trim, (0, 0, 0), 0.8),
        _stroke_rect(result.spine_trim, (0.15, 0.3, 0.55), 0.8),
        _stroke_rect(result.front_trim, (0, 0, 0), 0.8),
        _stroke_rect(result.back_safe, (0.1, 0.45, 0.25), 0.6),
        _stroke_rect(result.front_safe, (0.1, 0.45, 0.25), 0.6),
        _stroke_rect(result.spine_safe, (0.1, 0.45, 0.25), 0.6),
        _fill_rect(result.barcode_suggested, (1, 0.95, 0.75)),
        _stroke_rect(result.barcode_suggested, (0.75, 0.4, 0.05), 0.8),
        _label(result.back_trim, "BACK"),
        _label(result.front_trim, "FRONT"),
        _label(result.barcode_suggested, "BARCODE", from_bottom=True),
    ]
    if result.spine.inches >= Decimal("0.4"):
        commands.append(_label(result.spine_trim, "SPINE"))
    return width, height, "".join(commands).encode("ascii")


def _notes_page(report: str) -> tuple[str, str, bytes]:
    wrapped: list[str] = []
    for line in report.splitlines():
        wrapped.extend(_wrap(line, 92))
    margin = 36
    leading = 11
    height = margin * 2 + leading * max(len(wrapped), 1)
    commands = ["BT", "/F1 9 Tf", "0 0 0 rg"]
    y = height - margin - 9
    for line in wrapped:
        commands.append(f"1 0 0 1 {margin} {y} Tm ({_escape(line)}) Tj")
        y -= leading
    commands.append("ET")
    body = "\n".join(commands).encode("ascii") + b"\n"
    return "612.0000", f"{height:.4f}", body


def _wrap(line: str, limit: int) -> list[str]:
    if len(line) <= limit:
        return [line]
    parts: list[str] = []
    remaining = line
    while len(remaining) > limit:
        cut = remaining.rfind(" ", 0, limit)
        if cut <= 0:
            cut = limit
        parts.append(remaining[:cut])
        remaining = remaining[cut:].lstrip()
    parts.append(remaining)
    return parts


def _fill(
    x: int | Decimal,
    y: int | Decimal,
    width: Decimal,
    height: Decimal,
    color: tuple[float, float, float],
) -> str:
    red, green, blue = color
    return (
        f"{red:.3f} {green:.3f} {blue:.3f} rg "
        f"{_pt(Decimal(x))} {_pt(Decimal(y))} {_pt(width)} {_pt(height)} re f\n"
    )


def _fill_rect(rect: Rect, color: tuple[float, float, float]) -> str:
    return _fill(rect.x.inches, rect.y.inches, rect.width.inches, rect.height.inches, color)


def _stroke_rect(rect: Rect, color: tuple[float, float, float], weight: float) -> str:
    red, green, blue = color
    return (
        f"{red:.3f} {green:.3f} {blue:.3f} RG {weight:.2f} w "
        f"{_pt(rect.x.inches)} {_pt(rect.y.inches)} "
        f"{_pt(rect.width.inches)} {_pt(rect.height.inches)} re S\n"
    )


def _label(rect: Rect, text: str, *, from_bottom: bool = False) -> str:
    if from_bottom:
        x = rect.x.inches + Decimal("0.06")
        y = rect.y.inches + Decimal("0.06")
    else:
        x = rect.x.inches + Decimal("0.08")
        y = rect.top.inches - Decimal("0.22")
    return f"BT /F1 8 Tf 0 0 0 rg {_pt(x)} {_pt(y)} Td ({_escape(text)}) Tj ET\n"


def _pt(inches: Decimal) -> str:
    points = (inches * Decimal(72)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return f"{points:.4f}"


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _page(width: str, height: str, *, contents: str) -> bytes:
    return (
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] "
        f"/Contents {contents} /Resources << /Font << /F1 7 0 R >> >> >>"
    ).encode("ascii")


def _stream(content: bytes) -> bytes:
    payload = content if content.endswith(b"\n") else content + b"\n"
    return (
        b"<< /Length "
        + str(len(payload)).encode("ascii")
        + b" >>\nstream\n"
        + payload
        + b"endstream"
    )


def _document(objects: list[bytes]) -> bytes:
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{number} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")
    xref = len(out)
    count = len(objects) + 1
    out.extend(f"xref\n0 {count}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    out.extend(
        (f"trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n").encode("ascii")
    )
    return bytes(out)

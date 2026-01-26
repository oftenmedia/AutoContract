from __future__ import annotations

from typing import Iterable


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _content_stream(lines: Iterable[str]) -> str:
    escaped_lines = [_escape(line) for line in lines]
    content = ["BT", "/F1 10 Tf", "14 TL", "50 770 Td"]
    for index, line in enumerate(escaped_lines):
        if index:
            content.append("T*")
        content.append(f"({line}) Tj")
    content.append("ET")
    return "\n".join(content)


def create_pdf(text: str) -> bytes:
    lines = text.splitlines() or [""]
    stream_content = _content_stream(lines)
    stream_bytes = stream_content.encode("utf-8")

    objects = []
    objects.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objects.append("2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    objects.append(
        "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Contents 5 0 R /Resources << /Font << /F1 4 0 R >> >> >>\nendobj\n"
    )
    objects.append("4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
    objects.append(
        f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n" + stream_content + "\nendstream\nendobj\n"
    )

    xref_positions = []
    pdf_parts = [b"%PDF-1.4\n"]
    for obj in objects:
        xref_positions.append(sum(len(part) for part in pdf_parts))
        pdf_parts.append(obj.encode("utf-8"))

    xref_start = sum(len(part) for part in pdf_parts)
    xref_lines = ["xref", f"0 {len(objects) + 1}", "0000000000 65535 f "]
    for pos in xref_positions:
        xref_lines.append(f"{pos:010} 00000 n ")

    trailer = [
        "trailer",
        "<< /Size {size} /Root 1 0 R >>".format(size=len(objects) + 1),
        "startxref",
        str(xref_start),
        "%%EOF",
    ]

    pdf_parts.append("\n".join(xref_lines).encode("utf-8") + b"\n")
    pdf_parts.append("\n".join(trailer).encode("utf-8") + b"\n")
    return b"".join(pdf_parts)

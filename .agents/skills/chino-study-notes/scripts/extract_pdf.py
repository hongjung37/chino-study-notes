"""Extract text page-by-page from a lecture PDF for study note generation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pypdf import PdfReader


def parse_page_range(spec: str | None, total_pages: int) -> list[int]:
    """Parse 1-based page range spec like '1-5,8,10-12' into 0-based indices."""
    if not spec:
        return list(range(total_pages))
    indices: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start = max(1, int(start_s.strip()))
            end = min(total_pages, int(end_s.strip()))
            for p in range(start, end + 1):
                indices.add(p - 1)
        else:
            p = int(part)
            if 1 <= p <= total_pages:
                indices.add(p - 1)
    return sorted(indices)


def extract_pdf(pdf_path: Path, page_spec: str | None = None) -> tuple[str, dict]:
    """Extract formatted page text and extraction metadata from a PDF."""
    reader = PdfReader(str(pdf_path))
    total = len(reader.pages)
    indices = parse_page_range(page_spec, total)

    chunks: list[str] = []
    empty_pages: list[int] = []

    for idx in indices:
        page_num = idx + 1
        text = (reader.pages[idx].extract_text() or "").strip()
        if not text:
            empty_pages.append(page_num)
            chunks.append(f"=== Page {page_num} / {total} ===\n[No extractable text — likely image/diagram slide]")
        else:
            chunks.append(f"=== Page {page_num} / {total} ===\n{text}")

    meta = {
        "file": str(pdf_path),
        "total_pages": total,
        "extracted_pages": len(indices),
        "empty_pages": empty_pages,
    }
    return "\n\n".join(chunks), meta


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Extract lecture PDF text page-by-page.")
    parser.add_argument("pdf_path", help="Path to the input PDF file.")
    parser.add_argument("--out", "-o", help="Optional output .txt file path.")
    parser.add_argument("--pages", "-p", help="Optional 1-based page ranges, e.g. '1-10,15'.")
    args = parser.parse_args()

    pdf_path = Path(args.pdf_path)
    if not pdf_path.is_file():
        print(f"Error: PDF file not found: {pdf_path}", file=sys.stderr)
        return 1

    content, meta = extract_pdf(pdf_path, args.pages)
    header = (
        f"# Extracted PDF: {pdf_path.name}\n"
        f"# Pages: {meta['extracted_pages']}/{meta['total_pages']}\n"
        f"# Empty/Image-only pages: {meta['empty_pages'] or 'None'}\n\n"
    )
    full_output = header + content + "\n"

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(full_output, encoding="utf-8")
        print(f"Extracted {meta['extracted_pages']}/{meta['total_pages']} pages -> {out_path}")
        if meta["empty_pages"]:
            print(f"Note: Pages with no extractable text: {meta['empty_pages']}")
    else:
        print(full_output)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

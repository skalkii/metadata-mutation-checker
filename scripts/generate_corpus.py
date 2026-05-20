"""Generate a corpus of PDFs (and a non-PDF) for end-to-end testing.

Each output is named so the expected behavior is obvious from the filename.
Run from the repo root after installing backend requirements:

    cd backend && source .venv/bin/activate && cd ..
    python scripts/generate_corpus.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import pikepdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "samples"
OUT.mkdir(parents=True, exist_ok=True)


def _build(
    name: str,
    info: dict[str, str] | None = None,
    xmp: dict[str, Any] | None = None,
    pages: int = 1,
) -> Path:
    pdf = pikepdf.Pdf.new()
    for _ in range(pages):
        pdf.add_blank_page(page_size=(612, 792))
    if xmp:
        # Write XMP first so a subsequent docinfo write wins where they overlap.
        # update_docinfo=False keeps the XMP/Info layers independent — exactly
        # the divergent state we want to test STRUCT_XMP_INFO_AUTHOR_MISMATCH.
        with pdf.open_metadata(
            set_pikepdf_as_editor=False, update_docinfo=False
        ) as meta:
            for k, v in xmp.items():
                meta[k] = v
    if info:
        for k, v in info.items():
            pdf.docinfo[pikepdf.Name(k)] = pikepdf.String(v)
    path = OUT / name
    pdf.save(path)
    return path


def _build_with_incremental(name: str, info: dict[str, str]) -> Path:
    """Two consecutive saves of the same Pdf -> two %%EOF markers."""
    pdf = pikepdf.Pdf.new()
    pdf.add_blank_page(page_size=(612, 792))
    for k, v in info.items():
        pdf.docinfo[pikepdf.Name(k)] = pikepdf.String(v)
    path = OUT / name
    pdf.save(path)
    first = path.read_bytes()
    second_path = OUT / (name + ".tmp")
    pdf.save(second_path)
    second = second_path.read_bytes()
    second_path.unlink()
    path.write_bytes(first + b"\n" + second)
    return path


def _build_encrypted(name: str, info: dict[str, str], password: str) -> Path:
    pdf = pikepdf.Pdf.new()
    pdf.add_blank_page(page_size=(612, 792))
    for k, v in info.items():
        pdf.docinfo[pikepdf.Name(k)] = pikepdf.String(v)
    path = OUT / name
    pdf.save(path, encryption=pikepdf.Encryption(owner=password, user=password, R=4))
    return path


def _build_non_pdf(name: str) -> Path:
    path = OUT / name
    path.write_bytes(b"This is not a PDF. It is plain text masquerading as one.\n")
    return path


def _build_oversize_pdf(name: str) -> Path:
    # 21 MB — exceeds the 20 MB API cap, should trigger 413.
    path = OUT / name
    pdf = pikepdf.Pdf.new()
    pdf.add_blank_page(page_size=(612, 792))
    pdf.docinfo[pikepdf.Name("/Author")] = pikepdf.String("Bulk Test")
    pdf.save(path)
    base = path.read_bytes()
    padding = b"%% padding " + b"A" * (21 * 1024 * 1024)
    path.write_bytes(base + b"\n" + padding)
    return path


def main() -> None:
    cases: list[tuple[Path, str]] = []

    # 01 — Clean: every standard field present, dates consistent.
    cases.append((_build(
        "01_clean.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/Title": "Mortgage application — clean baseline",
            "/Subject": "Loan documentation",
            "/Keywords": "mortgage, application",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
    ), "Expect: 0 findings. Risk = Low. Score ~0."))

    # 02 — Single Low: only author missing, everything else clean.
    cases.append((_build(
        "02_missing_author_only.pdf",
        info={
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/Title": "Title present",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
    ), "Expect: MISSING_AUTHOR only. Risk = Low. Score ~2."))

    # 03 — Missing creator AND producer (Medium).
    cases.append((_build(
        "03_missing_creator_and_producer.pdf",
        info={
            "/Author": "Jane Doe",
            "/Title": "Title",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
    ), "Expect: MISSING_CREATOR_AND_PRODUCER. Risk = Low (single Medium ~11)."))

    # 04 — All metadata stripped.
    cases.append((_build(
        "04_missing_all_metadata.pdf",
    ), "Expect: MISSING_AUTHOR + MISSING_CREATOR_AND_PRODUCER + MISSING_ALL_METADATA + DATE_BOTH_MISSING. Risk = Low or low Medium."))

    # 05 — Date: modified strictly before created (the canonical High).
    cases.append((_build(
        "05_date_modified_before_created.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/CreationDate": "D:20240315120000",
            "/ModDate": "D:20240101120000",
        },
    ), "Expect: DATE_MODIFIED_BEFORE_CREATED (High). Score ~30 (top of Low, by design — a single strong signal does not auto-escalate)."))

    # 06 — Modified with no creation date.
    cases.append((_build(
        "06_date_modified_without_created.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/ModDate": "D:20240315120000",
        },
    ), "Expect: DATE_MODIFIED_NO_CREATED. Risk = Low."))

    # 07 — Modified more than a year after creation.
    cases.append((_build(
        "07_date_modified_much_later.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/CreationDate": "D:20200101000000",
            "/ModDate": "D:20240315120000",
        },
    ), "Expect: DATE_MODIFIED_MUCH_LATER. Risk = Low."))

    # 08 — Date format invalid.
    cases.append((_build(
        "08_date_format_invalid.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/CreationDate": "garbage non-date string",
            "/ModDate": "also garbage",
        },
    ), "Expect: DATE_FORMAT_INVALID. Risk = Low."))

    # 09 — Tool rule: Preview as producer.
    cases.append((_build(
        "09_tool_preview_producer.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Apple Preview 15.0",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
    ), "Expect: TOOL_EDITOR_IN_PRODUCER + TOOL_CREATOR_PRODUCER_MISMATCH. Risk = Low. NOT High — Preview must not scream fraud."))

    # 10 — Tool rule: Canva as creator.
    cases.append((_build(
        "10_tool_canva_creator.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Canva",
            "/Producer": "Canva PDF Engine",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
    ), "Expect: TOOL_EDITOR_IN_CREATOR + TOOL_EDITOR_IN_PRODUCER. Risk = Low."))

    # 11 — Acrobat producer + Word creator (mismatch but normal workflow).
    cases.append((_build(
        "11_tool_word_to_acrobat.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Adobe Acrobat 23.6",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
    ), "Expect: TOOL_CREATOR_PRODUCER_MISMATCH + TOOL_EDITOR_IN_PRODUCER. Risk = Low."))

    # 12 — Structural: incremental updates (multiple %%EOF).
    cases.append((_build_with_incremental(
        "12_struct_incremental_updates.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
    ), "Expect: STRUCT_INCREMENTAL_UPDATES (Medium). Risk = Low (single Medium ~13)."))

    # 13 — Structural: XMP author differs from Info dict author.
    cases.append((_build(
        "13_struct_xmp_info_author_mismatch.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
        xmp={"dc:creator": ["John Smith"]},
    ), "Expect: STRUCT_XMP_INFO_AUTHOR_MISMATCH. Risk = Low."))

    # 14 — Encrypted PDF (informational signal).
    cases.append((_build_encrypted(
        "14_struct_encrypted.pdf",
        info={
            "/Author": "Jane Doe",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240102120000",
        },
        password="test",
    ), "Expect: STRUCT_ENCRYPTED (Low, informational). page_count may be null."))

    # 15 — Combo: multiple Medium+High signals -> intentional High candidate.
    cases.append((_build_with_incremental(
        "15_combo_multi_signal_high_candidate.pdf",
        info={
            "/Creator": "Apple Preview",
            "/Producer": "iLovePDF online editor",
            "/CreationDate": "D:20240315120000",
            "/ModDate": "D:20240101120000",  # before created -> High
        },
    ), "Expect: DATE_MODIFIED_BEFORE_CREATED (High) + STRUCT_INCREMENTAL_UPDATES (Medium) + several Low signals. Score ~50, Risk = Medium. Demonstrates that even 6 stacked findings do not produce High without sufficient corroboration — exactly the conservatism the spec requires."))

    # 16 — Multi-page realistic-looking document.
    cases.append((_build(
        "16_clean_multipage.pdf",
        info={
            "/Author": "Loan Origination Service",
            "/Creator": "Microsoft Word",
            "/Producer": "Microsoft Word",
            "/Title": "5-page disclosure pack",
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240105100000",
        },
        pages=5,
    ), "Expect: 0 findings. Risk = Low. page_count = 5."))

    # 17 — Not a PDF (rejected by API with 415).
    cases.append((_build_non_pdf(
        "17_not_a_pdf.txt",
    ), "Expect: API returns 415 'Only PDF files are supported.'"))

    # 18 — Fake PDF: .pdf extension but invalid magic bytes (rejected with 400).
    fake_pdf = OUT / "18_fake_extension.pdf"
    fake_pdf.write_bytes(b"this file has a .pdf extension but is not a PDF\n")
    cases.append((fake_pdf,
                  "Expect: API returns 400 'File does not appear to be a valid PDF.'"))

    # 19 — Oversize PDF (>20MB) — rejected with 413.
    cases.append((_build_oversize_pdf(
        "19_oversize.pdf",
    ), "Expect: API returns 413 'File too large (max 20 MB).'"))

    # Manifest
    manifest = OUT / "README.md"
    with manifest.open("w", encoding="utf-8") as fh:
        fh.write("# Sample corpus\n\n")
        fh.write(
            "Generated by `scripts/generate_corpus.py`. Each file is named after "
            "the rule(s) it is designed to trigger. The 'Expect' line states the "
            "intended behavior of the analyzer when the file is uploaded.\n\n"
        )
        fh.write("| File | Expected behavior |\n|---|---|\n")
        for path, description in cases:
            size = os.path.getsize(path)
            size_str = f"{size:,} bytes" if size < 1024 * 1024 else f"{size / 1024 / 1024:.1f} MB"
            fh.write(f"| `{path.name}` ({size_str}) | {description} |\n")
        fh.write("\n## How to test\n\n")
        fh.write(
            "Point `API` at your backend (local or deployed) and loop through "
            "the corpus:\n\n"
            "```bash\n"
            'API="${API:-http://localhost:8000}"\n'
            "for f in samples/*.pdf samples/*.txt; do\n"
            '  echo "=== $f ==="\n'
            '  curl -s -X POST -F "file=@$f" "$API/analyze" \\\n'
            "    | python -m json.tool | head -20\n"
            "done\n"
            "```\n\n"
            "Or drag each file into the React UI in your browser."
        )

    print(f"Wrote {len(cases)} sample files to {OUT}")
    print(f"Manifest: {manifest}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        raise

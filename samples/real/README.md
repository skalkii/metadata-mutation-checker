# Real-world PDF corpus

Public-domain or freely-distributable PDFs from a range of authoring pipelines.
The point of this corpus is the *opposite* of the synthetic one: nothing here
is meant to be suspicious. The analyzer should stay at **Low risk** for all of
them — that is the "no drama machine" promise from the spec.

## Sources & download URLs

| File | Source | URL |
|------|--------|-----|
| `irs_w9.pdf` | IRS Form W-9 | https://www.irs.gov/pub/irs-pdf/fw9.pdf |
| `irs_1040.pdf` | IRS Form 1040 | https://www.irs.gov/pub/irs-pdf/f1040.pdf |
| `irs_4506t.pdf` | IRS Form 4506-T (used in mortgage origination!) | https://www.irs.gov/pub/irs-pdf/f4506t.pdf |
| `cfpb_home_loan_toolkit.pdf` | CFPB Your Home Loan Toolkit | https://files.consumerfinance.gov/f/201503_cfpb_your-home-loan-toolkit-web.pdf |
| `nist_sp800_63_3.pdf` | NIST SP 800-63-3 Digital Identity Guidelines | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63-3.pdf |
| `arxiv_2305_10403.pdf` | arXiv preprint (LaTeX pipeline) | https://arxiv.org/pdf/2305.10403.pdf |
| `adobe_sample.pdf` | Adobe legacy sample (Acrobat Distiller, encrypted) | https://www.adobe.com/support/products/enterprise/knowledgecenter/media/c4611_sample_explain.pdf |
| `w3c_dummy.pdf` | W3C WAI test fixture (OpenOffice) | https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf |
| `iso_pdf32000_spec.pdf` | ISO/Adobe PDF 32000 spec (~21 MB → 413 test case) | https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/PDF32000_2008.pdf |

## Observed analyzer output

| File | HTTP | Level | Score | Notes |
|------|------|-------|-------|-------|
| `irs_w9.pdf` | 200 | Low | 13 | Designer 6.5 (Adobe LiveCycle) + incremental updates — expected for a signed gov form. |
| `irs_1040.pdf` | 200 | Low | 13 | Same as above. |
| `irs_4506t.pdf` | 200 | Low | 13 | Same as above — relevant to mortgage workflows. |
| `cfpb_home_loan_toolkit.pdf` | 200 | Low | 14 | InDesign → Adobe PDF Library, missing author, incremental updates. |
| `nist_sp800_63_3.pdf` | 200 | Low | 17 | Word → Acrobat PDFMaker, modified ~1+ year after creation, incremental updates. |
| `arxiv_2305_10403.pdf` | 200 | Low | 4 | LaTeX → pdfTeX, no author field. |
| `adobe_sample.pdf` | 200 | Low | 16 | Acrobat Distiller 4.05, encrypted, incremental updates. |
| `w3c_dummy.pdf` | 200 | Low | 3 | OpenOffice creator + Writer producer (family mismatch). |
| `iso_pdf32000_spec.pdf` | 413 | — | — | Exceeds 20 MB cap — confirms upload size enforcement on real files. |

## What this proves

- The analyzer does not flag the IRS, NIST, CFPB, or arXiv PDFs as alarming
  despite all of them showing combinations of: tool mismatches, missing
  author, incremental updates. The scoring is conservative by design.
- The 4506-T (used for income verification during mortgage underwriting) is
  produced by Adobe LiveCycle Designer with signature regions, which the
  analyzer correctly notes as "incremental updates" — a Medium finding —
  while keeping overall risk Low because no corroborating signals are present.
- The 21 MB ISO PDF spec is rejected by the API with HTTP 413, demonstrating
  the upload-size guard on real-world content.

## How to test

Set `API` to your deployed backend (or the local URL if running locally):

```bash
API="${API:-http://localhost:8000}"
for f in samples/real/*.pdf; do
  echo "=== $f ==="
  curl -s -X POST -F "file=@$f" "$API/analyze" | python -m json.tool | head -20
done
```

Or upload each file via the React UI in your browser.

## Re-downloading

If the files go missing or you want fresh copies:

```bash
bash scripts/download_real_corpus.sh
```

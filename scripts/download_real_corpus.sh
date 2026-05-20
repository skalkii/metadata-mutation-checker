#!/usr/bin/env bash
# Download a curated set of real-world PDFs into samples/real/.
# Skips files that already exist locally. Validates each is a real PDF by
# checking the %PDF- magic bytes.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/samples/real"
mkdir -p "$DEST"
cd "$DEST"

declare -a TARGETS=(
  "irs_w9.pdf|https://www.irs.gov/pub/irs-pdf/fw9.pdf"
  "irs_1040.pdf|https://www.irs.gov/pub/irs-pdf/f1040.pdf"
  "irs_4506t.pdf|https://www.irs.gov/pub/irs-pdf/f4506t.pdf"
  "cfpb_home_loan_toolkit.pdf|https://files.consumerfinance.gov/f/201503_cfpb_your-home-loan-toolkit-web.pdf"
  "nist_sp800_63_3.pdf|https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63-3.pdf"
  "arxiv_2305_10403.pdf|https://arxiv.org/pdf/2305.10403.pdf"
  "adobe_sample.pdf|https://www.adobe.com/support/products/enterprise/knowledgecenter/media/c4611_sample_explain.pdf"
  "w3c_dummy.pdf|https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
  "iso_pdf32000_spec.pdf|https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/PDF32000_2008.pdf"
)

for entry in "${TARGETS[@]}"; do
  name="${entry%%|*}"
  url="${entry##*|}"
  if [[ -f "$name" ]] && head -c 5 "$name" | grep -q "%PDF-"; then
    printf "  ok      %s (already present)\n" "$name"
    continue
  fi
  printf "  fetch   %-35s  " "$name"
  code=$(curl -sL -o "$name" -w "%{http_code}" --max-time 60 "$url")
  if [[ "$code" == "200" ]] && head -c 5 "$name" | grep -q "%PDF-"; then
    size=$(wc -c < "$name" | tr -d ' ')
    printf "%s bytes\n" "$size"
  else
    rm -f "$name"
    printf "FAILED (http %s)\n" "$code"
  fi
done

echo ""
echo "Done. Files in $DEST:"
ls -lh "$DEST"

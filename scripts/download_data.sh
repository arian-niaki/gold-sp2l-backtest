#!/usr/bin/env bash
# Download 5-minute bid candles from Dukascopy for the 11 test symbols.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/raw

SYMBOLS=(
  usatechidxusd
  usa30idxusd
  ethusd
  brentcmdusd
  xauusd
  usa500idxusd
  deuidxeur
  xagusd
  dshusd
  ltcusd
  eurusd
)

printf '%s\n' "${SYMBOLS[@]}" | xargs -P 3 -I{} bash -c '
  npx dukascopy-node -i "{}" -from 2021-01-01 -to 2025-12-31 -t m5 \
    -f csv -dir data/raw -bs 500 -bp 200 -s > "data/raw/{}.log" 2>&1
  echo "{}: done"
'

ls -lh data/raw/*.csv

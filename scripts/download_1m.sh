#!/usr/bin/env bash
# Download 1-minute bid candles from Dukascopy for the 11 test symbols (2021-01-01..2025-12-31).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/raw1m
SYMBOLS=(usatechidxusd usa30idxusd ethusd brentcmdusd xauusd usa500idxusd deuidxeur xagusd dshusd ltcusd eurusd)
printf '%s\n' "${SYMBOLS[@]}" | xargs -P 2 -I{} bash -c '
  npx dukascopy-node -i "{}" -from 2021-01-01 -to 2025-12-31 -t m1 -f csv -dir data/raw1m -bs 500 -bp 200 -s > "data/raw1m/{}.log" 2>&1
  echo "{}: done $(wc -l < data/raw1m/{}-m1-bid-2021-01-01-2025-12-31.csv)"
'

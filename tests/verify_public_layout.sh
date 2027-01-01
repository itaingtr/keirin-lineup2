#!/usr/bin/env bash
set -euo pipefail

public_dir=$1
node tests/test_grand_prix.cjs "$public_dir"

node tests/test_history_refinements.cjs "$public_dir"
if [[ "${LAYOUT_BROWSER:-chromium}" != webkit ]]; then
  node tests/test_payout_layout.cjs "$public_dir"
  node tests/test_desktop_view.cjs "$public_dir"
fi
node tests/test_lineup_fit.cjs "$public_dir"

if [[ -f "$public_dir/promotion-riders/202701.json" ]]; then
  node tests/test_promotion_directory.cjs "$public_dir"
fi

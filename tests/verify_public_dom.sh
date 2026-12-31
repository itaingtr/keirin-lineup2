#!/usr/bin/env bash
set -euo pipefail

public_dir=$1
report=$2

node tests/test_pages.cjs "$report"
node tests/test_contest_odds.cjs
node tests/test_odds_polling.cjs
node tests/test_contest_odds.cjs "$public_dir"
node tests/test_odds_polling.cjs "$public_dir"
node tests/test_exacta_prediction.cjs
node tests/test_odds_report.cjs
node tests/test_odds_overlay.cjs "$public_dir"
node tests/test_race_results.cjs
node tests/test_race_result_payouts.cjs
node tests/test_compact_navigation.cjs
node tests/test_daily_results.cjs "$public_dir" 20261114
node tests/test_rider_search_stock.cjs
node tests/test_result_conditions.cjs
node tests/test_promotion_display.cjs

data_path() {
  python3 - "$report" "$1" "$2" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as file:
    report = json.load(file)
print((report.get(sys.argv[2]) or {}).get(sys.argv[3], ""))
PY
}

daily_data=$(data_path previous_daily data_path)
if [[ -n "$daily_data" ]]; then
  node tests/test_previous_meetings.cjs "$public_dir/index.html" "$public_dir/$daily_data"
fi
if [[ -f "$public_dir/index2.html" ]]; then
  preview_data=$(data_path previous_preview data_path)
  node tests/test_previous_meetings.cjs "$public_dir/index2.html" "$public_dir/$preview_data"
fi
if [[ -f "$public_dir/ten-meetings.js" ]]; then
  ten_data=$(data_path ten_preview ten_data_path)
  node tests/test_ten_meetings.cjs "$public_dir/index2.html" "$public_dir/$ten_data"
fi
ten_daily=$(data_path ten_daily data_path)
if [[ -n "$ten_daily" ]]; then
  node tests/test_ten_meetings.cjs "$public_dir/index.html" "$public_dir/$ten_daily"
fi

node tests/test_all_display_nav.cjs

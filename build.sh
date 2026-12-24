#!/usr/bin/env bash
# Build a standalone Linux executable for Xiangqi: Doi Dau Cuoc Song.
set -euo pipefail
cd "$(dirname "$0")"

pyinstaller --noconfirm --onefile --name xiangqi-boss-rush \
    --add-data "data/opponents_base.json:data" \
    main.py

echo
echo "Built: dist/xiangqi-boss-rush"
echo "Run it with: ./dist/xiangqi-boss-rush"

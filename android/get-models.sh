#!/usr/bin/env bash
# Lấy hai file model từ nhánh của trang demo, vì nhánh main không chứa model.
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch --depth 1 origin gh-pages
for f in det.onnx rec.onnx; do git show "FETCH_HEAD:models/$f" > "web/models/$f"; done

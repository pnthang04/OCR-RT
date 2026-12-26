#!/usr/bin/env bash
# PaddleOCR ép mọi dòng về 40 bước đọc khi train, nên dòng dài (~80 ký tự) không học được.
# Dùng cùng phép gộp với lúc chấm. Cách dùng: bash patch_paddleocr.sh <thư mục PaddleOCR>
set -euo pipefail
file="$1/ppocr/modeling/backbones/rec_lcnetv4.py"
sed -i 's/x = F.adaptive_avg_pool2d(x, \[1, 40\])/x = F.avg_pool2d(x, [3, 2])/' "$file"
! grep -q "adaptive_avg_pool2d(x, \[1, 40\])" "$file"
echo "patched $file"
# Gom bề rộng lô thành bội số 192 px để bộ nhớ GPU không bị phân mảnh, luôn làm tròn lên cho khỏi bóp chữ.
python3 - "$1/ppocr/data/simple_dataset.py" <<'P'
import sys

path = sys.argv[1]
source = open(path, encoding="utf-8").read()
old = """            img_width = img_height * (
                1 if int(round(wh_ratio)) == 0 else int(round(wh_ratio))
            )
"""
new = "            img_width = max(1, math.ceil(img_height * wh_ratio * 1.02 / 192)) * 192\n"
if new not in source:
    assert source.count(old) == 1
    open(path, "w", encoding="utf-8").write(source.replace(old, new))
print("patched", path)
P

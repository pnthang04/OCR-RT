#!/usr/bin/env bash
# Dựng máy Colab hoặc Kaggle: môi trường, trọng số gốc, dữ liệu dòng chữ. Chạy trong /content cùng các file của training/.
# Bộ tạo dữ liệu dùng hạt giống cố định nên dựng lại ra cùng tập train/val.
# RECEIPT=0.45 thêm dòng kiểu hoá đơn; khi đó tải thêm phông máy tính tiền (Google Fonts, giấy phép OFL) và model thầy PP-OCRv5.
# DATA=<file tar> dùng dữ liệu đã dựng sẵn ở máy khác, khỏi tải và tạo lại.
cd /content; H=https://huggingface.co; PP=PaddleOCR
get() {  # tải nối tiếp cho tới khi đủ, vì đường truyền hay đứt với file lớn
  for _ in $(seq 20); do curl -sfL -C - --connect-timeout 20 --speed-limit 20000 --speed-time 30 -o "$1" "$2" && return; sleep 5; done
  echo "HỎNG TẢI $1"
}
(git clone -q --depth 1 https://github.com/PaddlePaddle/PaddleOCR.git; bash patch_paddleocr.sh $PP) &
(uv venv -q --python 3.12 env && uv pip install -q --python env/bin/python paddlepaddle-gpu==3.3.1 \
  --index-url https://www.paddlepaddle.org.cn/packages/stable/cu126/ --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match
 uv pip install -q --python env/bin/python -r <(curl -s https://raw.githubusercontent.com/PaddlePaddle/PaddleOCR/main/requirements.txt) pyarrow fonttools setuptools onnxruntime-gpu==1.22.0) &
(uv venv -q --python 3.12 cenv && uv pip install -q --python cenv/bin/python paddlepaddle paddle2onnx onnxruntime onnx setuptools numpy opencv-python-headless rapidfuzz pyarrow pyyaml) &
if [ -n "${DATA:-}" ]; then
  tar xf "$DATA" & wait
  echo SETUP_DONE; exit
fi
get wiki0.parquet $H/datasets/wikimedia/wikipedia/resolve/main/20231101.vi/train-00000-of-00004.parquet &
get scan_train.parquet $H/datasets/ademax/ocr_scan_vi_01/resolve/main/data/train-00000-of-00001-2f5fcc01788814cd.parquet &
get scan_test.parquet $H/datasets/ademax/ocr_scan_vi_01/resolve/main/data/test-00000-of-00001-1bcf35ff94fdbac2.parquet &
get tiny_pre.pdparams https://paddle-model-ecology.bj.bcebos.com/paddlex/official_pretrained_model/PP-OCRv6_tiny_rec_pretrained.pdparams &
(apt-get install -y -qq fonts-liberation fonts-dejavu fonts-noto-core fonts-roboto fonts-open-sans > apt.log 2>&1) &
if [ -n "${RECEIPT:-}" ]; then
  mkdir -p rfonts rstacked
  xargs -P 8 -I{} sh -c 'curl -sfL --retry 3 -o "rfonts/$(basename {} | tr -c "A-Za-z0-9.\n-" _)" https://raw.githubusercontent.com/google/fonts/main/ofl/{}' < receipt_fonts.txt &
  for f in ppocrv5_vi_rec.onnx vi_dict.txt; do get v5_$f $H/dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588/resolve/main/$f & done
fi
wait
env/bin/python adapt_weights.py --weights tiny_pre.pdparams --old_dict $PP/ppocr/utils/dict/ppocrv6_tiny_dict.txt --new_dict vi_dict.txt --out tiny_vi_init.pdparams
env/bin/python stacked_fonts.py --out stacked $(find /usr/share/fonts \( -name "Liberation*.ttf" -o -name "NotoS*-*.ttf" -o -name "DejaVuS*.ttf" -o -name "Roboto*.ttf" -o -name "OpenSans*.ttf" \) | grep -vE "Mono|Math")
if [ -n "${RECEIPT:-}" ]; then
  head -926 v5_vi_dict.txt > v5_dict.txt
  env/bin/python stacked_fonts.py --out rstacked $(ls rfonts/*.ttf | grep -v _ )
fi
env/bin/python make_lines.py --wiki wiki0.parquet --scan scan_train.parquet --test scan_test.parquet --dict vi_dict.txt --out lines --count "${COUNT:-150000}" --seed "${SEED:-10000000}" --fonts stacked --receipt "${RECEIPT:-0}" --receipt_fonts rfonts rstacked
echo SETUP_DONE

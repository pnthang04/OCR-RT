#!/usr/bin/env bash
# Dựng máy Colab: môi trường, trọng số gốc, dữ liệu dòng chữ. Chạy trong /content cùng các file của training/.
# Bộ tạo dữ liệu dùng hạt giống cố định nên dựng lại ra cùng tập train/val.
cd /content; H=https://huggingface.co; PP=PaddleOCR
curl -sL -o wiki0.parquet $H/datasets/wikimedia/wikipedia/resolve/main/20231101.vi/train-00000-of-00004.parquet &
curl -sL -o scan_train.parquet $H/datasets/ademax/ocr_scan_vi_01/resolve/main/data/train-00000-of-00001-2f5fcc01788814cd.parquet &
curl -sL -o scan_test.parquet $H/datasets/ademax/ocr_scan_vi_01/resolve/main/data/test-00000-of-00001-1bcf35ff94fdbac2.parquet &
curl -sL -o tiny_pre.pdparams https://paddle-model-ecology.bj.bcebos.com/paddlex/official_pretrained_model/PP-OCRv6_tiny_rec_pretrained.pdparams &
(git clone -q --depth 1 https://github.com/PaddlePaddle/PaddleOCR.git; bash patch_paddleocr.sh $PP) &
(apt-get install -y -qq fonts-liberation fonts-dejavu fonts-noto-core fonts-roboto fonts-open-sans > apt.log 2>&1) &
(uv venv -q --python 3.12 env && uv pip install -q --python env/bin/python paddlepaddle-gpu==3.3.1 \
  --index-url https://www.paddlepaddle.org.cn/packages/stable/cu126/ --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match
 uv pip install -q --python env/bin/python -r <(curl -s https://raw.githubusercontent.com/PaddlePaddle/PaddleOCR/main/requirements.txt) pyarrow fonttools setuptools) &
(uv venv -q --python 3.12 cenv && uv pip install -q --python cenv/bin/python paddlepaddle paddle2onnx onnxruntime onnx setuptools numpy opencv-python-headless rapidfuzz pyarrow pyyaml) &
wait
env/bin/python adapt_weights.py --weights tiny_pre.pdparams --old_dict $PP/ppocr/utils/dict/ppocrv6_tiny_dict.txt --new_dict vi_dict.txt --out tiny_vi_init.pdparams
env/bin/python stacked_fonts.py --out stacked $(find /usr/share/fonts \( -name "Liberation*.ttf" -o -name "NotoS*-*.ttf" -o -name "DejaVuS*.ttf" -o -name "Roboto*.ttf" -o -name "OpenSans*.ttf" \) | grep -vE "Mono|Math")
env/bin/python make_lines.py --wiki wiki0.parquet --scan scan_train.parquet --test scan_test.parquet --dict vi_dict.txt --out lines --count "${COUNT:-150000}" --seed "${SEED:-10000000}" --fonts stacked
echo SETUP_DONE

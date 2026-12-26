#!/usr/bin/env bash
# Dựng máy Colab CPU để chấm các bộ đọc có sẵn. Chạy các script của benchmarks/ trong /content/p1.
mkdir -p /content/p1/v5vi && cd /content/p1; H=https://huggingface.co
(curl -sL -o test.parquet $H/datasets/ademax/ocr_scan_vi_01/resolve/main/data/test-00000-of-00001-1bcf35ff94fdbac2.parquet) &
for f in ppocrv5_vi_rec.onnx vi_dict.txt ppocrv5_det.onnx; do curl -sL -o v5vi/$f $H/dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588/resolve/main/$f & done
mkdir -p v6m tiny; for f in inference.json inference.pdiparams inference.yml; do curl -sL -o v6m/$f $H/tieubaoca/pp-ocrv6-medium-rec-vietnamese/resolve/main/$f & curl -sL -o tiny/$f $H/PaddlePaddle/PP-OCRv6_tiny_rec/resolve/main/$f & done
(apt-get install -y -qq tesseract-ocr tesseract-ocr-vie >/dev/null 2>&1; tesseract --version | head -1) &
(uv venv -q --python 3.12 env && uv pip install -q --python env/bin/python paddlepaddle paddle2onnx onnxruntime onnx pyarrow rapidfuzz pytesseract opencv-python-headless pyyaml setuptools) &
wait; ls -la . v5vi v6m tiny | head -40; . env/bin/activate
for m in v6m tiny; do paddle2onnx --model_dir $m --model_filename inference.json --params_filename inference.pdiparams --save_file $m.onnx --opset_version 14 2>&1 | tail -2; cp $m/inference.yml $m.yml; done; ls -la *.onnx; nproc
echo SETUP_DONE

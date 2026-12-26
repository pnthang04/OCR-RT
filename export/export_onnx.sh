#!/usr/bin/env bash
# Xuất trọng số đã train sang ONNX và kiểm tra khớp với Paddle.
# Cách dùng: bash export_onnx.sh <trọng số không đuôi> <thư mục ra>   (chạy trong /content, có env/ và cenv/)
set -euo pipefail
weights="$1"; out="$2"
CUDA_VISIBLE_DEVICES= env/bin/python export_model.py PaddleOCR -c tiny_vi.yml -o Global.use_gpu=False \
  Global.pretrained_model="$weights.pdparams" Global.save_inference_dir="$out" > "$out.log" 2>&1
cenv/bin/paddle2onnx --model_dir "$out" --model_filename inference.json --params_filename inference.pdiparams \
  --save_file "$out/tiny_vi.onnx" --opset_version 14 >> "$out.log" 2>&1 || { tail -20 "$out.log"; exit 1; }
cenv/bin/python - "$out" <<'P'
import sys

import numpy as np
import onnxruntime as ort
import paddle.inference as pi

out = sys.argv[1]
config = pi.Config(f"{out}/inference.json", f"{out}/inference.pdiparams")
config.disable_gpu()
predictor = pi.create_predictor(config)
session = ort.InferenceSession(f"{out}/tiny_vi.onnx", providers=["CPUExecutionProvider"])
worst = 0.0
for width in (64, 320, 1111):
    x = np.random.default_rng(width).uniform(-1, 1, (1, 3, 48, width)).astype(np.float32)
    handle = predictor.get_input_handle(predictor.get_input_names()[0])
    handle.reshape(x.shape)
    handle.copy_from_cpu(x)
    predictor.run()
    a = predictor.get_output_handle(predictor.get_output_names()[0]).copy_to_cpu()
    b = session.run(None, {session.get_inputs()[0].name: x})[0]
    assert a.shape == b.shape, (a.shape, b.shape)
    worst = max(worst, float(np.abs(a - b).max()))
print("lệch lớn nhất Paddle/ONNX:", worst)
assert worst < 1e-3
P
ls -la "$out"/*.onnx

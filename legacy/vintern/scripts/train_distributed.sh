#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NUM_GPUS="${NUM_GPUS:-2}"
CONFIG="${CONFIG:-configs/vintern_ocr.yaml}"

cd "$PROJECT_DIR"

python - "$NUM_GPUS" <<'PY'
import sys
import torch

requested = int(sys.argv[1])
available = torch.cuda.device_count()
if requested < 2:
    raise SystemExit(f"NUM_GPUS phải >= 2 cho DDP, nhận được {requested}.")
if available < requested:
    raise SystemExit(f"Yêu cầu {requested} GPU nhưng PyTorch chỉ thấy {available} GPU.")
print(f"Khởi chạy DDP trên {requested}/{available} GPU CUDA.")
PY

exec torchrun \
  --standalone \
  --nnodes=1 \
  --nproc-per-node="$NUM_GPUS" \
  train.py \
  --config "$CONFIG" \
  "$@"

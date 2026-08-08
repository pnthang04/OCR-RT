# OCR-VLM — Vintern full-page OCR

Fine-tune `5CD-AI/Vintern-1B-v3_5` trên `Leo1903/meddiesOCR` để chép lại toàn bộ
trang tài liệu (giữ cả tiếng Việt và tiếng Anh). Mặc định config chạy LoRA; dữ liệu
được chia train/validation theo `doc_id` để không rò rỉ trang của cùng tài liệu.

Yêu cầu: Linux, Python 3.10+, GPU NVIDIA/CUDA và khoảng 25 GB dung lượng trống cho
model, cache, ảnh giải nén và file zip. Có thể đặt `HF_HOME` và `HF_TOKEN` trong môi
trường; không commit file `.env`.

## Lệnh sử dụng

```bash
# Setup server
bash setup_server.sh

# Prepare data
python scripts/prepare_dataset.py

# Smoke test
python scripts/smoke_test.py --max_samples 2

# Train 1 GPU
python train.py --config configs/vintern_ocr.yaml

# Train multi-GPU
torchrun --nproc_per_node=2 train.py --config configs/vintern_ocr.yaml

# Eval
python eval.py --checkpoint <checkpoint_path>
```

`train.py` tự resume checkpoint mới nhất trong `outputs/`. Để kiểm tra nhanh tối đa
16 mẫu, thêm `--max_samples 16`. Để full/selective fine-tune, đổi
`finetuning.mode` trong `configs/vintern_ocr.yaml`; selective dùng ba cờ `train_*`.

Preprocessing dùng đúng cấu hình model: dynamic tiling tối đa 4 ô 448×448 và thêm
thumbnail toàn trang khi có nhiều ô. FlashAttention 2 là tùy chọn: nếu package `flash-attn` đã được cài tương thích với
CUDA/PyTorch, loader sẽ dùng nó; nếu không sẽ tự fallback. Có thể cài riêng bằng
`pip install flash-attn --no-build-isolation` sau khi cài requirements.

API FastAPI/Tesseract từ skeleton vẫn được giữ nguyên và có thể chạy bằng
`uvicorn app.main:app --reload`.

# Vintern full-page OCR (đã dừng, giữ để tham khảo)

Chạy mọi lệnh bên dưới từ trong thư mục `legacy/vintern/`. Số đo và quyết định nằm ở `NOTES.md`.

Fine-tune `5CD-AI/Vintern-1B-v3_5` trên `Leo1903/meddiesOCR` để chép lại toàn bộ
trang tài liệu (giữ cả tiếng Việt và tiếng Anh). Pipeline dùng full fine-tuning để
cập nhật toàn bộ vision encoder, projection MLP và language model; dữ liệu
được chia train/validation/test theo `doc_id` (90/5/5) để không rò rỉ trang của cùng tài liệu.

Yêu cầu: Linux, Python 3.10+, GPU NVIDIA/CUDA và ít nhất 40 GB dung lượng trống cho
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

# Hoặc launcher có kiểm tra đủ GPU trước khi chạy
bash scripts/train_distributed.sh

# Eval
python eval.py --checkpoint <checkpoint_path> --batch_size 16
```

`train.py` tự resume checkpoint mới nhất trong `outputs/`. Để kiểm tra nhanh tối đa
16 mẫu, thêm `--max_samples 16`. Checkpoint được lưu dưới dạng model đầy đủ và có thể
dùng làm đầu vào cho pipeline pruning/quantization sau huấn luyện.

Launcher mặc định dùng 2 GPU trên một máy qua NCCL. Có thể đổi config hoặc số GPU:

```bash
NUM_GPUS=2 CONFIG=configs/vintern_ocr.yaml bash scripts/train_distributed.sh
```

Batch hiệu dụng bằng `per_device_train_batch_size × gradient_accumulation_steps × số GPU`;
với config mặc định là `1 × 8 × 2 = 16`. Mỗi process chỉ dùng một GPU, còn Trainer
tự chia dữ liệu giữa các rank, đồng bộ gradient và chỉ lưu checkpoint ở process chính.
Trọng số luôn ở FP32, còn FP16/BF16 chỉ dùng trong autocast. Trên Tesla T4 16 GB cần
batch 1, gradient checkpointing và AdamW 8-bit (`optim: adamw_bnb_8bit`); đo được đỉnh
khoảng 12,4 GiB với các trang dài nhất. Training có trần 20 epochs; early stopping theo `eval_loss` có
patience 8 lần đánh giá và Trainer tự nạp lại checkpoint tốt nhất khi kết thúc.
Thanh tiến độ tqdm được bật; loss, learning rate và epoch được cập nhật/log mỗi 10 steps.

`train.py --max_train_hours N` lưu checkpoint rồi dừng sạch trước khi hết phiên; chạy lại lệnh để train tiếp.

### Nhãn lệch trang

Khoảng 16% số trang của `meddiesOCR` có nhãn trượt sang trang bên cạnh, vì email trong văn bản
đã bị thay bằng địa chỉ `example.com` nhưng trang vẫn được cắt theo offset cũ.
`data.skip_shifted_labels: true` bỏ các trang này khỏi train/val. `eval.py` luôn chấm đủ tập
test và báo thêm `aligned_labels_only` cho các trang không bị trượt.

Preprocessing dùng đúng cấu hình model: dynamic tiling tối đa 4 ô 448×448 và thêm
thumbnail toàn trang khi có nhiều ô. FlashAttention 2 là tùy chọn: nếu package `flash-attn` đã được cài tương thích với
CUDA/PyTorch, loader sẽ dùng nó; nếu không sẽ tự fallback. Có thể cài riêng bằng
`pip install flash-attn --no-build-isolation` sau khi cài requirements.

# Ghi chú kỹ thuật: Vintern OCR cả trang (đã dừng)

Dự án chuyển sang model nhỏ chạy trên điện thoại từ 26/12/2026. Giữ lại số đo và quyết định để tham khảo; đường dẫn tính từ `legacy/vintern/`.

## Purpose

Fine-tune `5CD-AI/Vintern-1B-v3_5` for direct full-page document transcription using `Leo1903/meddiesOCR`. The model receives a complete page image and produces its full text without a detector, line crops, or language filtering.

## Đã làm

- [x] Tạo module dùng chung cho Vintern preprocessing, SFT encoding, assistant-only loss masking, collator và metrics tại `src/vintern_ocr.py`.
- [x] Tạo script download/cache model: `scripts/download_model.py`.
- [x] Tạo pipeline dataset không dùng `load_dataset`: tải file trực tiếp, unzip an toàn/idempotent, kiểm tra ảnh, bỏ text rỗng/ảnh lỗi, normalize NFC và split theo `doc_id` tại `scripts/prepare_dataset.py`.
- [x] Tạo smoke test forward, generate và finite loss cho 1–16 samples tại `scripts/smoke_test.py`.
- [x] Tạo `train.py` cho full fine-tune, single GPU, `torchrun`, save checkpoint và auto-resume.
- [x] Thêm launcher DDP một node có kiểm tra số GPU, cấu hình NCCL/timeout/data workers, log batch hiệu dụng và ghi final artifact an toàn ở rank chính.
- [x] Tạo `eval.py` tính CER, WER, exact match và ghi `outputs/eval_results.json`.
- [x] Tạo config mặc định `configs/vintern_ocr.yaml`, dependencies, `.env.example`, `.gitignore`, server bootstrap và README commands.
- [x] Đối chiếu preprocessing với cấu hình Vintern/InternVL: dynamic tiling 448×448, tối đa 4 local tiles và global thumbnail.
- [x] Kiểm tra annotation thật, schema, số documents và split deterministic.
- [x] Chạy lint, compile/import checks khả dụng và unit tests local.
- [x] Load Vintern trên Tesla T4 và chạy smoke test 2 mẫu FP16 end-to-end: 5 patches/mẫu, finite loss 0.2910/0.4773, forward/generate thành công, peak allocated VRAM 2.60 GiB.
- [x] Sửa các lỗi khiến `train.py` không chạy được: thiếu `timm`/`einops`; `InternVLChatModel` không hỗ trợ gradient checkpointing qua Trainer; trọng số FP16 đi cùng GradScaler; OOM do tính logits cho mọi token.
- [x] Prompt khi train khớp `model.chat()` (không có newline sau `<|im_end|>`); có unit test.
- [x] Full fine-tune chạy trọn trên một Tesla T4 (chạy thử 16 mẫu, 4 steps): train, eval, lưu `final`, resume từ checkpoint, dừng theo `--max_train_hours`, rồi `eval.py` đọc lại checkpoint.
- [x] `eval.py` sinh theo batch, ghi prediction từng trang và báo riêng `aligned_labels_only`.

## Stable configuration and decisions

- Model: `5CD-AI/Vintern-1B-v3_5`, loaded with Transformers and `trust_remote_code=True`.
- Image preprocessing: InternVL-compatible 448×448 dynamic tiling, at most 4 local tiles plus a global thumbnail.
- Prompt: Vietnamese full-page transcription instruction defined once as `PROMPT` in `src/vintern_ocr.py`.
- Maximum sequence length: 4096.
- Fine-tuning mode: full fine-tune toàn bộ vision encoder, projection MLP và language model; không dùng LoRA/PEFT.
- Default training: maximum 20 epochs, learning rate `5e-6`, per-device batch size 1, gradient accumulation 8 (global batch 16 on two GPUs), gradient checkpointing enabled.
- Target server has two Tesla T4 GPUs with 14.56 GiB visible VRAM each. Use FP16 rather than BF16 on T4. Early stopping monitors `eval_loss`, patience 8 evaluations, and reloads the best checkpoint. Tqdm is enabled and training metrics log every 10 steps, including the first step.
- Khi train, trọng số luôn FP32 và FP16/BF16 chỉ dùng trong autocast. T4 dùng `adamw_bnb_8bit`; RTX dùng `adamw_torch_fused`.
- Attention: `attn_implementation: sdpa` cho cả LLM và InternViT (thay `_naive_attn`). FlashAttention 2 chỉ được thử khi package đã cài.
- Loss khi train chỉ tính logits ở token có nhãn (`use_answer_only_loss`); đo trên model thật: 0,46498 so với 0,46509 của forward gốc (FP16).
- `configs/vintern_ocr_rtx6000.yaml` dành cho một RTX PRO 6000 96 GB, giữ batch hiệu dụng 16.
- `data.skip_shifted_labels: true` bỏ trang có nhãn lệch khỏi train/val; tập test luôn giữ đủ.
- Dataset split: 90/5/5 train/validation/test by `doc_id`, seed 42. Vietnamese and English are both retained.
- Target text is normalized to Unicode NFC only. Metrics preserve case and Vietnamese diacritics.

## Data status

The complete dataset is prepared locally and ignored by Git:

- 41,986 valid annotated pages across 5,498 distinct documents; no rows rejected;
- deterministic split: 37,629 train pages / 4,948 docs, 2,123 validation pages / 275 docs, and 2,234 test pages / 275 docs;
- zero `doc_id` overlap and zero missing image paths across splits;
- `data/meddiesOCR` uses 31 GB including the 16.1 GB zip and extracted images; processed JSONL files use 111 MB;
- **nhãn lệch trang:** email trong text đã bị thay bằng địa chỉ `example.com` nhưng dataset vẫn cắt trang theo offset cũ, nên từ email đầu tiên trở đi nhãn của tài liệu bị trượt. Có 6.886/41.986 trang (16,4%) thuộc diện này; 53% trang nằm sau email bắt đầu bằng chữ thường, so với 19% ở trang bình thường;
- một số PDF được tải lại sau khi đã đổi phiên bản nên nhãn khác ảnh, và nhãn có thể thiếu bảng; tỉ lệ của hai loại lỗi này chưa được đo;
- median target length is 1,888/2,041/1,886 characters for train/validation/test; train p95 is 4,135 and maximum is 32,429 characters.

## Verification status

- `ruff check .`: passed.
- Python compile/import-oriented checks: passed for available dependencies.
- Bộ test cũ gồm 6 test Vintern và 2 test API: 8 passed (Colab T4, Python 3.12, PyTorch 2.6.0, Transformers 4.49.0).
- Complete dataset download/extraction, image integrity filtering, paths, counts, and deterministic train/validation/test split: verified.
- Model weights đã được tải vào Hugging Face cache cục bộ.
- Vintern load, GPU forward/generate và finite loss đã xác nhận trên một Tesla T4 với Transformers 4.49.0. Smoke peak 2.60 GiB chỉ là inference/forward, không đại diện peak full training có backward và optimizer.
- Full fine-tune trên T4: đỉnh VRAM 12,36 GiB với các trang dài nhất (batch 1, checkpointing, AdamW 8-bit). Resume từ step 4 đưa `eval_loss` từ 0,3267 xuống 0,3247.
- RTX PRO 6000 (Python 3.13, PyTorch 2.11): batch 2 không checkpointing đạt đỉnh 41,4 GiB với các trang dài nhất; batch 4 không checkpointing bị OOM khi ViT còn dùng eager attention.
- RTX PRO 6000, 768 trang ngẫu nhiên: batch 2 và batch 4 không checkpointing cùng đạt khoảng 9,8 trang/giây; batch 4 có checkpointing 7,9; batch 8 có checkpointing 7,3.
- Vintern gốc trên 2.234 trang test (4 ô ảnh, tối đa 2.048 token): CER 0,876, WER 0,966, CER trung vị mỗi trang 0,764; riêng 1.765 trang không lệch nhãn: CER 0,886. Lệch nhãn không giải thích được điểm kém này.
- Với `max_dynamic_patches: 4`, trang A4 dọc 1241x1754 bị thu còn 448x896 (36% chiều rộng); mức 6 cho 896x1344. Chưa đo ảnh hưởng lên CER.
- Full training trên toàn bộ dữ liệu và distributed training chưa được xác nhận.

Do not upgrade any unverified item above to “passed” without preserving the confirming command output or resulting artifact.

## Chưa làm

- [ ] Chưa cài/xác nhận FlashAttention 2; hiện dùng SDPA.
- [ ] Chưa full fine-tune trên toàn bộ dữ liệu; mới chỉ chạy thử vài steps.
- [ ] Chưa có CER/WER trên tập test cho model fine-tune (đã có số của model gốc).
- [ ] Chưa kiểm thử multi-GPU bằng `torchrun`.
- [ ] Chưa tích hợp checkpoint Vintern đã fine-tune vào API `app/`; API hiện vẫn dùng Tesseract.
- [ ] Chưa triển khai inference service, benchmark latency/throughput hoặc production deployment.

Khi hoàn thành một mục, chuyển nó sang `Đã làm`, ghi kết quả đo được vào đúng section hiện có và xóa mục tương ứng khỏi checklist này. Không đánh dấu hoàn thành chỉ vì code path đã tồn tại.

## Resource estimate

Model metadata reports 938,193,024 parameters; full fine-tune cập nhật toàn bộ tham số.

VRAM đo thực tế nằm ở phần Verification status. T4 chỉ phù hợp để gỡ lỗi; train toàn bộ dữ liệu nên dùng RTX PRO 6000.

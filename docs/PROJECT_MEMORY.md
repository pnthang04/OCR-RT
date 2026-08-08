# OCR-RT Project Memory

Last verified: 2026-08-08

## Purpose

Fine-tune `5CD-AI/Vintern-1B-v3_5` for direct full-page document transcription using `Leo1903/meddiesOCR`. The model receives a complete page image and produces its full text without a detector, line crops, or language filtering.

The repository also retains the original FastAPI/Tesseract OCR skeleton under `app/`; the VLM training pipeline is currently separate from that serving path.

## Đã làm

- [x] Giữ nguyên FastAPI/Tesseract skeleton dưới `app/`.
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
- [x] Tạo project skill, `AGENTS.md` và persistent memory để các phiên sau tiếp tục đúng ngữ cảnh.

## Stable configuration and decisions

- Model: `5CD-AI/Vintern-1B-v3_5`, loaded with Transformers and `trust_remote_code=True`.
- Image preprocessing: InternVL-compatible 448×448 dynamic tiling, at most 4 local tiles plus a global thumbnail.
- Prompt: Vietnamese full-page transcription instruction defined once as `PROMPT` in `src/vintern_ocr.py`.
- Maximum sequence length: 4096.
- Fine-tuning mode: full fine-tune toàn bộ vision encoder, projection MLP và language model; không dùng LoRA/PEFT.
- Default training: maximum 20 epochs, learning rate `5e-6`, per-device batch size 1, gradient accumulation 8 (global batch 16 on two GPUs), gradient checkpointing enabled.
- Target server has two Tesla T4 GPUs with 14.56 GiB visible VRAM each. Use FP16 rather than BF16 on T4. Early stopping monitors `eval_loss`, patience 8 evaluations, and reloads the best checkpoint. Tqdm is enabled and training metrics log every 10 steps, including the first step.
- Precision mặc định của server T4: FP16; CPU fallback dùng FP32.
- FlashAttention 2 chỉ được thử khi package đã cài; hiện chưa cài và loader dùng eager attention mặc định.
- Dataset split: 90/5/5 train/validation/test by `doc_id`, seed 42. Vietnamese and English are both retained.
- Target text is normalized to Unicode NFC only. Metrics preserve case and Vietnamese diacritics.

## Data status

The complete dataset is prepared locally and ignored by Git:

- 41,986 valid annotated pages across 5,498 distinct documents; no rows rejected;
- deterministic split: 37,629 train pages / 4,948 docs, 2,123 validation pages / 275 docs, and 2,234 test pages / 275 docs;
- zero `doc_id` overlap and zero missing image paths across splits;
- `data/meddiesOCR` uses 31 GB including the 16.1 GB zip and extracted images; processed JSONL files use 111 MB;
- median target length is 1,888/2,041/1,886 characters for train/validation/test; train p95 is 4,135 and maximum is 32,429 characters.

## Verification status

- `ruff check .`: passed.
- Python compile/import-oriented checks: passed for available dependencies.
- Test suite: 3 tests passed.
- Complete dataset download/extraction, image integrity filtering, paths, counts, and deterministic train/validation/test split: verified.
- Model weights đã được tải vào Hugging Face cache cục bộ.
- Vintern load, GPU forward/generate và finite loss đã xác nhận trên một Tesla T4 với Transformers 4.49.0. Smoke peak 2.60 GiB chỉ là inference/forward, không đại diện peak full training có backward và optimizer.
- Full training, distributed training và evaluation checkpoint chưa được xác nhận.

Do not upgrade any unverified item above to “passed” without preserving the confirming command output or resulting artifact.

## Chưa làm

- [ ] Chưa cài/xác nhận FlashAttention 2; smoke test hiện dùng eager attention.
- [ ] Chưa đo peak VRAM thực tế cho full fine-tune.
- [ ] Chưa bắt đầu full fine-tune sanity-training, chưa có checkpoint và training loss thực tế.
- [ ] Chưa chạy validation/evaluation; chưa có CER, WER hoặc exact-match thực đo.
- [ ] Chưa kiểm thử resume từ checkpoint trên server.
- [ ] Chưa kiểm thử multi-GPU bằng `torchrun`.
- [ ] Chưa tích hợp checkpoint Vintern đã fine-tune vào API `app/`; API hiện vẫn dùng Tesseract.
- [ ] Chưa triển khai inference service, benchmark latency/throughput hoặc production deployment.

Khi hoàn thành một mục, chuyển nó sang `Đã làm`, ghi kết quả đo được vào đúng section hiện có và xóa mục tương ứng khỏi checklist này. Không đánh dấu hoàn thành chỉ vì code path đã tồn tại.

## Resource estimate

Model metadata reports 938,193,024 parameters; full fine-tune cập nhật toàn bộ tham số.

- Full fine-tune expected peak: roughly 18–24 GB; prefer 32 GB because page tile count and transcription length affect activation/logit memory.

Full-training estimate trên chưa được đo. Smoke forward/generate đo peak 2.60 GiB nhưng không gồm gradient và optimizer; thay estimate bằng profiler sau sanity-training đầu tiên.

## Next milestone

On the GPU server:

```bash
bash setup_server.sh
```

Confirm the script reports final train/validation counts and a successful two-sample finite-loss/generation smoke test. Then start the default full fine-tune run:

```bash
source .venv/bin/activate
python train.py --config configs/vintern_ocr.yaml
```

For two GPUs:

```bash
source .venv/bin/activate
bash scripts/train_distributed.sh
```

After the first verified run, update this memory with final processed counts, GPU model, CUDA/PyTorch versions, peak VRAM, checkpoint path, loss, and evaluation metrics.

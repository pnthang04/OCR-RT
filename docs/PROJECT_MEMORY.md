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
- [x] Tạo `train.py` hỗ trợ LoRA, selective/full fine-tune, single GPU, `torchrun`, save checkpoint và auto-resume.
- [x] Tạo `eval.py` tính CER, WER, exact match và ghi `outputs/eval_results.json`.
- [x] Tạo config mặc định `configs/vintern_ocr.yaml`, dependencies, `.env.example`, `.gitignore`, server bootstrap và README commands.
- [x] Đối chiếu preprocessing với cấu hình Vintern/InternVL: dynamic tiling 448×448, tối đa 4 local tiles và global thumbnail.
- [x] Kiểm tra annotation thật, schema, số documents và split deterministic.
- [x] Chạy lint, compile/import checks khả dụng và unit tests local.
- [x] Tạo project skill, `AGENTS.md` và persistent memory để các phiên sau tiếp tục đúng ngữ cảnh.

## Stable configuration and decisions

- Model: `5CD-AI/Vintern-1B-v3_5`, loaded with Transformers and `trust_remote_code=True`.
- Image preprocessing: InternVL-compatible 448×448 dynamic tiling, at most 4 local tiles plus a global thumbnail.
- Prompt: Vietnamese full-page transcription instruction defined once as `PROMPT` in `src/vintern_ocr.py`.
- Maximum sequence length: 4096.
- Default mode: LoRA on Qwen attention and MLP projections, rank 16, alpha 32, dropout 0.05.
- Default training: 3 epochs, learning rate `2e-5`, batch size 1, gradient accumulation 8, gradient checkpointing enabled.
- Precision: BF16 when supported, otherwise FP16 on CUDA and FP32 on CPU.
- FlashAttention 2 is attempted when CUDA is available and falls back to default attention.
- Dataset split: 95/5 by `doc_id`, seed 42. Vietnamese and English are both retained.
- Target text is normalized to Unicode NFC only. Metrics preserve case and Vietnamese diacritics.

## Data status

The remote `annotations.jsonl` was inspected locally:

- 41,986 annotated pages;
- 5,498 distinct documents;
- deterministic annotation split: 39,863 train pages and 2,123 validation pages;
- no empty annotation text found.

These counts are before image integrity filtering. The 16.1 GB `images.zip` has not been downloaded or extracted in the last verified local environment, so final processed counts must come from `scripts/prepare_dataset.py` on the server. Local dataset files are ignored by Git.

## Verification status

- `ruff check .`: passed.
- Python compile/import-oriented checks: passed for available dependencies.
- Test suite: 3 tests passed.
- Dataset annotation schema and deterministic split: verified.
- Model weights were not downloaded locally.
- Vintern model load, GPU forward/generate, finite loss, training, and evaluation have not yet been verified on GPU.
- The local environment lacked `peft`; server installation is handled by `requirements.txt` and `setup_server.sh`.

Do not upgrade any unverified item above to “passed” without preserving the confirming command output or resulting artifact.

## Chưa làm

- [ ] Chưa tải `images.zip` 16.1 GB và chưa giải nén toàn bộ dataset trên GPU server.
- [ ] Chưa chạy `scripts/prepare_dataset.py` đến hết để lấy train/validation counts sau image integrity filtering.
- [ ] Chưa download/cache model weights trong môi trường server đích.
- [ ] Chưa xác nhận cài đặt đầy đủ CUDA, PyTorch, Transformers, PEFT và FlashAttention 2 trên server.
- [ ] Chưa load Vintern thành công trên GPU bằng implementation hiện tại.
- [ ] Chưa chạy smoke test hai samples để xác nhận preprocess, forward, generate và finite loss end-to-end.
- [ ] Chưa đo peak VRAM thực tế cho LoRA hoặc full fine-tune.
- [ ] Chưa bắt đầu LoRA sanity-training, chưa có checkpoint và training loss thực tế.
- [ ] Chưa chạy validation/evaluation; chưa có CER, WER hoặc exact-match thực đo.
- [ ] Chưa kiểm thử resume từ checkpoint trên server.
- [ ] Chưa kiểm thử multi-GPU bằng `torchrun`.
- [ ] Chưa tích hợp checkpoint Vintern đã fine-tune vào API `app/`; API hiện vẫn dùng Tesseract.
- [ ] Chưa triển khai inference service, benchmark latency/throughput hoặc production deployment.

Khi hoàn thành một mục, chuyển nó sang `Đã làm`, ghi kết quả đo được vào đúng section hiện có và xóa mục tương ứng khỏi checklist này. Không đánh dấu hoàn thành chỉ vì code path đã tồn tại.

## Resource estimate

Model metadata reports 938,193,024 parameters. Current LoRA targets add approximately 8,798,208 trainable parameters.

- LoRA expected peak: roughly 8–14 GB VRAM; use a 16 GB or larger GPU.
- Full fine-tune expected peak: roughly 18–24 GB; prefer 32 GB because page tile count and transcription length affect activation/logit memory.

These are implementation-derived estimates, not measurements. Replace them with measured `torch.cuda.max_memory_allocated()` or profiler results after the first server smoke/train run.

## Next milestone

On the GPU server:

```bash
bash setup_server.sh
```

Confirm the script reports final train/validation counts and a successful two-sample finite-loss/generation smoke test. Then start the default LoRA run:

```bash
source .venv/bin/activate
python train.py --config configs/vintern_ocr.yaml
```

For two GPUs:

```bash
source .venv/bin/activate
torchrun --nproc_per_node=2 train.py --config configs/vintern_ocr.yaml
```

After the first verified run, update this memory with final processed counts, GPU model, CUDA/PyTorch versions, peak VRAM, checkpoint path, loss, and evaluation metrics.

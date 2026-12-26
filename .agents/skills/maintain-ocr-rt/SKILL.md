---
name: maintain-ocr-rt
description: Maintain the OCR-RT/OCR-VLM repository and its persistent project memory. Use whenever Codex works inside this repository or is asked to prepare data, fine-tune, evaluate, benchmark, deploy, debug, review, or report the status of the on-device Vietnamese OCR project.
---

# Maintain OCR-RT

## Start every task

1. Locate the repository root with `git rev-parse --show-toplevel`.
2. Read `AGENTS.md` and `docs/PROJECT_MEMORY.md` completely before planning or editing.
3. For server setup, training, evaluation, benchmarking, or deployment, also read `README.md`, `docs/KE_HOACH.md`, and the scripts involved in the requested flow.
4. Inspect `git status --short`. Preserve unrelated user changes.
5. Treat current code, config, command output, and generated artifacts as the source of truth when memory is stale.

## Project invariants

- Goal: offline Vietnamese OCR on Android (about 6 MB of models) that flags lines it may have misread. The plan, gates, and scope live in `docs/KE_HOACH.md`.
- Base model: PP-OCRv6 tiny detection + recognition, extended to every accented Vietnamese letter. Fallbacks, in order: PP-OCRv6 small, PP-OCRv5 mobile.
- Preserve Unicode content; NFC normalization is allowed. Never lowercase or strip Vietnamese diacritics from targets or metrics.
- Keep test data out of training, threshold selection, and synthetic text sources. Choose thresholds on validation data and score the test set once.
- Report diacritic and digit errors alongside CER, and measure speed on the device being claimed.
- Record the licence of every dataset and model used; do not publish anything without the user's approval.
- Keep model weights, datasets, caches, checkpoints, W&B files, and secrets out of Git.
- Never write secrets to the repository or memory.
- `legacy/` (Vintern pipeline, Tesseract API) is reference only. Run its commands from inside each subfolder.
- The GitHub repository is public: never commit account names, quotas, or details of the machines used.

## Verification

- Run the smallest relevant checks after changes: `ruff check .`, import/compile checks, and focused tests.
- Run dataset preparation or GPU smoke tests only when the required storage, dependencies, model cache, images, and hardware are available.
- Never claim model loading, smoke testing, training, or evaluation succeeded without command output proving it.
- Report skipped GPU or large-data checks explicitly.

## Maintain project memory

After material verified work, update existing sections of `docs/PROJECT_MEMORY.md` with durable facts:

- current implementation and configuration;
- completed work and pending work as explicit checklists;
- measured dataset/model/training results;
- verification status and known blockers;
- exact next commands or next milestone.

Replace stale facts instead of appending a chronological chat log. Keep estimates clearly separate from measurements.

## User communication

Use friendly Vietnamese. Lead with the outcome, then give verification, limitations, and the next executable command.

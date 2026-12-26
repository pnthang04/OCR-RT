# OCR-RT agent instructions

Current goal (since 2026-12-26): an offline Vietnamese OCR for Android built on PP-OCRv6 tiny that also flags lines it may have misread. Follow `docs/KE_HOACH.md`. Earlier work (Vintern full-page pipeline, Tesseract API) lives in `legacy/` for reference only.

When working anywhere in this repository:

- Use the `maintain-ocr-rt` skill.
- Read this file and `docs/PROJECT_MEMORY.md` completely before planning or editing.
- Treat code, config, command output, and artifacts as the source of truth when memory is stale.
- Preserve the project invariants recorded in the skill and memory.
- Do not start real model training unless explicitly requested.
- Never commit model weights, dataset files, caches, checkpoints, W&B output, `.env`, tokens, or secrets.
- After material verified changes, update existing sections in `docs/PROJECT_MEMORY.md`; keep it concise and non-chronological.
- Use friendly Vietnamese for user-facing messages.

Priority inside repository documentation: current user request > this file > `docs/PROJECT_MEMORY.md` > other project documentation. System and developer instructions remain higher priority.

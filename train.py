#!/usr/bin/env python3
from __future__ import annotations

import argparse
import inspect
import os
from pathlib import Path

import torch
from transformers import EarlyStoppingCallback, Trainer, TrainingArguments, set_seed

from src.vintern_ocr import OCRCollator, OCRDataset, load_model_and_tokenizer, read_config, resolve_dtype


def latest_checkpoint(output_dir: str, value):
    if value != "auto":
        return value or None
    candidates = list(Path(output_dir).glob("checkpoint-*"))
    return str(max(candidates, key=lambda p: int(p.name.rsplit("-", 1)[1]))) if candidates else None


def evaluation_strategy_argument() -> str:
    """Support both Transformers 4.x and the renamed argument in 5.x."""
    parameters = inspect.signature(TrainingArguments.__init__).parameters
    return "eval_strategy" if "eval_strategy" in parameters else "evaluation_strategy"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/vintern_ocr.yaml")
    parser.add_argument("--max_samples", type=int)
    args = parser.parse_args()
    config = read_config(args.config)
    train_cfg, model_cfg, data_cfg = config["training"], config["model"], config["data"]
    world_size = int(os.environ.get("WORLD_SIZE", "1"))
    local_rank = int(os.environ.get("LOCAL_RANK", "0"))
    if world_size > 1 and not torch.cuda.is_available():
        raise RuntimeError("Huấn luyện phân tán yêu cầu CUDA.")
    if world_size > 1 and torch.cuda.device_count() < 1:
        raise RuntimeError(f"Rank {local_rank} không thấy GPU CUDA nào.")
    set_seed(train_cfg["seed"])
    dtype = resolve_dtype(train_cfg["bf16"], train_cfg["fp16"])
    model, tokenizer, attention = load_model_and_tokenizer(
        model_cfg["name"], dtype, model_cfg.get("use_flash_attention", True)
    )
    print(f"Attention: {attention}; dtype: {dtype}")
    model.img_context_token_id = tokenizer.convert_tokens_to_ids("<IMG_CONTEXT>")
    if train_cfg["gradient_checkpointing"]:
        model.vision_model.gradient_checkpointing = True
        model.language_model.gradient_checkpointing_enable()
        model.config.use_cache = False
        model.language_model.enable_input_require_grads()
    trainable = sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
    total = sum(parameter.numel() for parameter in model.parameters())
    if trainable != total:
        raise RuntimeError(f"Full fine-tune yêu cầu mọi tham số trainable: {trainable:,}/{total:,}.")
    if local_rank == 0:
        print(f"Full fine-tune: {trainable:,}/{total:,} tham số trainable (100%).")
    common = dict(
        tokenizer=tokenizer, model=model, max_length=data_cfg["max_length"],
        image_size=model_cfg["image_size"], max_patches=model_cfg["max_dynamic_patches"]
    )
    train_data = OCRDataset(data_cfg["train_file"], **common)
    val_data = OCRDataset(data_cfg["val_file"], **common)
    if args.max_samples:
        train_data.rows = train_data.rows[:args.max_samples]
        val_data.rows = val_data.rows[:args.max_samples]
    strategy_argument = evaluation_strategy_argument()
    training_kwargs = dict(
        output_dir=train_cfg["output_dir"], num_train_epochs=train_cfg["epochs"],
        learning_rate=train_cfg["learning_rate"],
        per_device_train_batch_size=train_cfg["per_device_train_batch_size"],
        per_device_eval_batch_size=train_cfg["per_device_eval_batch_size"],
        gradient_accumulation_steps=train_cfg["gradient_accumulation_steps"],
        gradient_checkpointing=train_cfg["gradient_checkpointing"],
        bf16=dtype == torch.bfloat16, fp16=dtype == torch.float16,
        save_steps=train_cfg["save_steps"], eval_steps=train_cfg["eval_steps"],
        logging_steps=train_cfg["logging_steps"], max_grad_norm=train_cfg["max_grad_norm"],
        logging_first_step=train_cfg.get("logging_first_step", True),
        disable_tqdm=train_cfg.get("disable_tqdm", False),
        seed=train_cfg["seed"], save_total_limit=train_cfg["save_total_limit"],
        save_strategy="steps", report_to="none",
        load_best_model_at_end=True, metric_for_best_model="eval_loss", greater_is_better=False,
        remove_unused_columns=False, ddp_find_unused_parameters=False,
        dataloader_num_workers=train_cfg.get("dataloader_num_workers", 0),
    )
    if world_size > 1:
        training_kwargs.update(
            ddp_backend=train_cfg.get("ddp_backend", "nccl"),
            ddp_timeout=train_cfg.get("ddp_timeout", 1800),
        )
    training_kwargs[strategy_argument] = "steps"
    training_args = TrainingArguments(**training_kwargs)
    callbacks = [
        EarlyStoppingCallback(
            early_stopping_patience=train_cfg.get("early_stopping_patience", 3),
            early_stopping_threshold=train_cfg.get("early_stopping_threshold", 0.0),
        )
    ]
    trainer = Trainer(
        model=model, args=training_args, train_dataset=train_data, eval_dataset=val_data,
        data_collator=OCRCollator(tokenizer.pad_token_id), tokenizer=tokenizer,
        callbacks=callbacks,
    )
    if trainer.is_world_process_zero():
        effective_batch = (
            train_cfg["per_device_train_batch_size"]
            * train_cfg["gradient_accumulation_steps"]
            * world_size
        )
        print(
            f"Distributed: world_size={world_size}; batch hiệu dụng={effective_batch} "
            f"({train_cfg['per_device_train_batch_size']} x "
            f"{train_cfg['gradient_accumulation_steps']} x {world_size})"
        )
    trainer.train(resume_from_checkpoint=latest_checkpoint(train_cfg["output_dir"], train_cfg["resume_from_checkpoint"]))
    final_dir = Path(train_cfg["output_dir"]) / "final"
    trainer.save_model(final_dir)
    trainer.accelerator.wait_for_everyone()
    if trainer.is_world_process_zero():
        tokenizer.save_pretrained(final_dir)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import Trainer, TrainingArguments, set_seed

from src.vintern_ocr import OCRCollator, OCRDataset, load_model_and_tokenizer, read_config, resolve_dtype


def configure_trainable(model, config):
    mode = config["finetuning"]["mode"]
    if mode == "lora":
        targets = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
        lora = LoraConfig(
            r=config["finetuning"]["lora_r"],
            lora_alpha=config["finetuning"]["lora_alpha"],
            lora_dropout=config["finetuning"]["lora_dropout"],
            target_modules=targets,
            bias="none",
        )
        model = get_peft_model(model, lora)
        model.print_trainable_parameters()
    elif mode == "selective":
        flags = {
            "language_model": config["finetuning"]["train_language_model"],
            "vision_model": config["finetuning"]["train_vision_model"],
            "mlp1": config["finetuning"]["train_mlp"],
        }
        for name, parameter in model.named_parameters():
            parameter.requires_grad = any(key in name and enabled for key, enabled in flags.items())
    elif mode != "full":
        raise ValueError(f"finetuning.mode không hợp lệ: {mode}")
    return model


def latest_checkpoint(output_dir: str, value):
    if value != "auto":
        return value or None
    candidates = list(Path(output_dir).glob("checkpoint-*"))
    return str(max(candidates, key=lambda p: int(p.name.rsplit("-", 1)[1]))) if candidates else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/vintern_ocr.yaml")
    parser.add_argument("--max_samples", type=int)
    args = parser.parse_args()
    config = read_config(args.config)
    train_cfg, model_cfg, data_cfg = config["training"], config["model"], config["data"]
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
    model = configure_trainable(model, config)
    common = dict(
        tokenizer=tokenizer, model=model, max_length=data_cfg["max_length"],
        image_size=model_cfg["image_size"], max_patches=model_cfg["max_dynamic_patches"]
    )
    train_data = OCRDataset(data_cfg["train_file"], **common)
    val_data = OCRDataset(data_cfg["val_file"], **common)
    if args.max_samples:
        train_data.rows = train_data.rows[:args.max_samples]
        val_data.rows = val_data.rows[:args.max_samples]
    training_args = TrainingArguments(
        output_dir=train_cfg["output_dir"], num_train_epochs=train_cfg["epochs"],
        learning_rate=train_cfg["learning_rate"],
        per_device_train_batch_size=train_cfg["per_device_train_batch_size"],
        per_device_eval_batch_size=train_cfg["per_device_eval_batch_size"],
        gradient_accumulation_steps=train_cfg["gradient_accumulation_steps"],
        gradient_checkpointing=train_cfg["gradient_checkpointing"],
        bf16=dtype == torch.bfloat16, fp16=dtype == torch.float16,
        save_steps=train_cfg["save_steps"], eval_steps=train_cfg["eval_steps"],
        logging_steps=train_cfg["logging_steps"], max_grad_norm=train_cfg["max_grad_norm"],
        seed=train_cfg["seed"], save_total_limit=train_cfg["save_total_limit"],
        evaluation_strategy="steps", save_strategy="steps", report_to="none",
        remove_unused_columns=False, ddp_find_unused_parameters=False,
    )
    trainer = Trainer(
        model=model, args=training_args, train_dataset=train_data, eval_dataset=val_data,
        data_collator=OCRCollator(tokenizer.pad_token_id), tokenizer=tokenizer,
    )
    trainer.train(resume_from_checkpoint=latest_checkpoint(train_cfg["output_dir"], train_cfg["resume_from_checkpoint"]))
    trainer.save_model(Path(train_cfg["output_dir"]) / "final")
    tokenizer.save_pretrained(Path(train_cfg["output_dir"]) / "final")


if __name__ == "__main__":
    main()

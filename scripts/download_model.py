#!/usr/bin/env python3
import argparse
import os

from huggingface_hub import snapshot_download


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="5CD-AI/Vintern-1B-v3_5")
    args = parser.parse_args()
    path = snapshot_download(args.model, token=os.getenv("HF_TOKEN") or None)
    print(f"Model đã cache tại: {path}")


if __name__ == "__main__":
    main()

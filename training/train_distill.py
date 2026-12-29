"""Train PP-OCRv6 tiny có thầy: thêm KL giữa phân bố từng bước đọc của trò và của PP-OCRv5 mobile tiếng Việt.

Hai model đều nhận ảnh cao 48, chuẩn hoá [-1, 1] và cho W/8 bước, nên so được từng bước. Chỉ học thầy ở dòng thầy đọc đúng hết.
Cách dùng: python train_distill.py <thư mục PaddleOCR> <thầy.onnx> <bộ chữ thầy> <bộ chữ trò> <trọng số KL> -c <config> -o ...
"""

import os
import runpy
import sys
import time

import numpy as np


def class_map(student_chars, teacher_chars):
    """Chỉ số lớp của thầy ứng với từng lớp của trò (0 = ô trống, cuối = dấu cách); -1 nếu thầy không có chữ đó."""
    index = {c: i + 1 for i, c in enumerate(teacher_chars)}
    return np.array([0] + [index.get(c, -1) for c in student_chars] + [len(teacher_chars) + 1])


def to_student(probs, mapping):
    """Đổi phân bố của thầy sang bộ chữ của trò rồi chuẩn hoá lại."""
    picked = np.where(mapping >= 0, probs[..., np.maximum(mapping, 0)], 0)
    return picked / np.maximum(picked.sum(-1, keepdims=True), 1e-6)


def reads_right(probs, labels, lengths):
    """Dòng nào thầy đọc đúng hoàn toàn (so bằng chỉ số lớp của trò)."""
    best = probs.argmax(-1)
    keep = (best != 0) & np.concatenate([np.ones_like(best[:, :1], bool), best[:, 1:] != best[:, :-1]], 1)
    return np.array([np.array_equal(b[k], y[:n]) for b, k, y, n in zip(best, keep, labels, lengths)])


def read_chars(path):
    with open(path, encoding="utf-8") as f:
        return f.read().rstrip("\n").split("\n")


def main():
    root, teacher_path, teacher_dict, student_dict, weight = sys.argv[1:6]
    import paddle
    import paddle.nn.functional as F

    provider = os.environ.get("TEACHER_PROVIDER", "CUDAExecutionProvider")  # CPUExecutionProvider để chạy thử
    if provider.startswith("CUDA"):
        paddle.zeros([1]).cuda()  # nạp thư viện CUDA của Paddle trước
    import onnxruntime as ort

    if hasattr(ort, "preload_dlls"):
        ort.preload_dlls(directory="")
    options = ort.SessionOptions()
    options.log_severity_level = 3
    settings = {"arena_extend_strategy": "kSameAsRequested"} if provider.startswith("CUDA") else {}
    session = ort.InferenceSession(teacher_path, options, providers=[(provider, settings)])
    assert session.get_providers()[0] == provider, session.get_providers()
    name = session.get_inputs()[0].name
    mapping = class_map(read_chars(student_dict), read_chars(teacher_dict))
    sys.path.insert(0, root)
    from ppocr.losses.rec_multi_loss import MultiLoss

    original, seen = MultiLoss.forward, {"step": 0, "right": 0, "lines": 0, "time": 0.0}

    def forward(self, predicts, batch):
        losses = original(self, predicts, batch)
        start = time.perf_counter()
        probs = session.run(None, {name: batch[0].numpy()})[0]
        target = to_student(probs, mapping).astype(np.float32)
        right = reads_right(target, batch[1].numpy(), batch[3].numpy().reshape(-1))
        seen["time"] += time.perf_counter() - start
        logits = predicts["ctc"]
        assert tuple(logits.shape) == target.shape, (logits.shape, target.shape)
        target = paddle.to_tensor(target)
        gap = target * (paddle.log(target + 1e-6) - F.log_softmax(logits.astype("float32"), axis=-1))
        per_line = gap.sum(axis=[1, 2]) * paddle.to_tensor(right.astype(np.float32))
        losses["KDLoss"] = per_line.mean() * float(weight)
        losses["loss"] = losses["loss"] + losses["KDLoss"]
        seen["step"] += 1
        seen["right"] += int(right.sum())
        seen["lines"] += len(right)
        if seen["step"] % 500 == 1:
            share, delay = (seen["right"] / seen["lines"], 1000 * seen["time"] / seen["step"])
            print(f"THẦY bước {seen['step']}: đọc đúng {share:.1%} dòng, {delay:.0f} ms/lô", flush=True)
        return losses

    MultiLoss.forward = forward
    sys.argv = [f"{root}/tools/train.py", *sys.argv[6:]]
    runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    main()

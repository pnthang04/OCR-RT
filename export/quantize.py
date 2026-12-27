"""Nén model đọc dòng xuống INT8 rồi đo CER, tốc độ, dung lượng.

Cách dùng: python quantize.py <model.onnx> <bộ chữ> <ảnh hiệu chỉnh.pkl> <val.pkl> <thư mục ra> [test.pkl <tên bản được chọn>]
Các file .pkl là danh sách (ảnh BGR, nhãn). Chọn bản nén trên val; chỉ truyền test.pkl khi đã chọn xong.
"""

import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from onnxruntime.quantization import CalibrationDataReader, CalibrationMethod, QuantFormat, QuantType, quantize_dynamic, quantize_static
from onnxruntime.quantization.shape_inference import quant_pre_process

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from common import ctc, nfc, photo, prep  # noqa: E402
from metrics import norm  # noqa: E402
from rapidfuzz.distance import Levenshtein  # noqa: E402


class Lines(CalibrationDataReader):
    def __init__(self, name, lines):
        self.items = iter([{name: prep(image)} for image, _ in lines])

    def get_next(self):
        return next(self.items, None)


def load(path):
    with open(path, "rb") as f:
        return pickle.load(f)


def session(path):
    options = ort.SessionOptions()
    options.log_severity_level = 3
    options.intra_op_num_threads = 2
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def evaluate(path, chars, lines):
    model = session(path)
    name = model.get_inputs()[0].name
    out = {}
    for condition in ("clean", "photo"):
        rng = np.random.default_rng(0)
        errors = total = 0
        spent = []
        for image, label in lines:
            x = prep(image if condition == "clean" else photo(image, rng))
            start = time.perf_counter()
            probs = model.run(None, {name: x})[0][0]
            spent.append(time.perf_counter() - start)
            truth = norm(nfc(label))
            errors += Levenshtein.distance(truth, norm(nfc(ctc(probs, chars)[0])))
            total += len(truth)
        out[condition] = (100 * errors / total, 1000 * float(np.median(spent)))
    return out


def report(tag, path, scores):
    clean, shot = scores["clean"], scores["photo"]
    print(f"{tag:22s} {os.path.getsize(path) / 1e6:5.2f} MB | scan {clean[0]:5.2f}% {clean[1]:5.1f} ms | chụp {shot[0]:5.2f}% {shot[1]:5.1f} ms", flush=True)


def main():
    source, dictionary, calibration, val, target = sys.argv[1:6]
    with open(dictionary, encoding="utf-8") as f:
        chars = f.read().rstrip("\n").split("\n")
    folder = Path(target)
    folder.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 7:
        for path in (Path(source), folder / f"{sys.argv[7]}.onnx"):
            report("TEST " + path.stem, path, evaluate(path, chars, load(sys.argv[6])))
        return
    prepared = folder / "prepared.onnx"
    quant_pre_process(source, str(prepared), skip_symbolic_shape=True)
    name = session(prepared).get_inputs()[0].name
    static = {"quant_format": QuantFormat.QDQ, "per_channel": True, "weight_type": QuantType.QInt8, "activation_type": QuantType.QUInt8}
    builds = {
        "dynamic_matmul": lambda out: quantize_dynamic(prepared, out, op_types_to_quantize=["MatMul", "Gemm"], per_channel=True),
        "static_conv": lambda out: quantize_static(prepared, out, Lines(name, load(calibration)), op_types_to_quantize=["Conv"], **static),
        "static_all": lambda out: quantize_static(prepared, out, Lines(name, load(calibration)), op_types_to_quantize=["Conv", "MatMul", "Gemm"], **static),
        "static_all_percentile": lambda out: quantize_static(
            prepared, out, Lines(name, load(calibration)[:60]), op_types_to_quantize=["Conv", "MatMul", "Gemm"],
            calibrate_method=CalibrationMethod.Percentile, extra_options={"CalibPercentile": 99.99}, **static,
        ),
    }
    lines = load(val)
    report("gốc", source, evaluate(source, chars, lines))
    for tag, build in builds.items():
        out = folder / f"{tag}.onnx"
        try:
            build(str(out))
            report(tag, out, evaluate(out, chars, lines))
        except Exception as error:  # một cách nén không hợp với model thì vẫn thử các cách còn lại
            print(f"{tag}: lỗi {type(error).__name__}: {str(error)[:200]}", flush=True)


if __name__ == "__main__":
    main()

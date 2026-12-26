"""Chạy tools/export_model.py của PaddleOCR nhưng tách nn.Linear thành matmul + add.

Paddle 3.3 sinh toán tử linear_v2 mà paddle2onnx chưa hỗ trợ; tách ra cho cùng kết quả.
Cách dùng: python export_model.py <thư mục PaddleOCR> -c <config> -o ...
"""

import runpy
import sys

import paddle


def split_linear(x, weight, bias=None, name=None):
    out = paddle.matmul(x, weight)
    return out if bias is None else out + bias


paddle.nn.functional.linear = split_linear
root = sys.argv.pop(1)
sys.argv[0] = f"{root}/tools/export_model.py"
sys.path.insert(0, root)
runpy.run_path(sys.argv[0], run_name="__main__")

"""Đổi bộ ký tự của PP-OCRv6 tiny: bỏ chữ Hán, thêm chữ tiếng Việt, giữ trọng số của ký tự đã có."""

import argparse
import unicodedata


def base_letter(char, known):
    """Ký tự gần nhất đã có trong bộ cũ: bỏ dấu thanh trước, rồi bỏ dấu mũ/móc."""
    parts = unicodedata.normalize("NFD", char)
    for end in range(len(parts) - 1, 0, -1):
        candidate = unicodedata.normalize("NFC", parts[:end])
        if candidate in known:
            return candidate
    raise KeyError(char)


def new_charset(old):
    """Bỏ chữ Hán, giữ thứ tự ký tự còn lại, thêm các chữ tiếng Việt còn thiếu vào cuối."""
    kept = [c for c in old if not (len(c) == 1 and "\u3400" <= c <= "\u9fff")]
    tones = ["", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323"]
    viet = {unicodedata.normalize("NFC", v + t) for v in "aăâeêioôơuưy" for t in tones} | {"đ"}
    viet = sorted(viet | {c.upper() for c in viet})
    return kept + [c for c in viet if c not in set(old)]


def main():
    import paddle

    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", required=True)
    parser.add_argument("--old_dict", required=True)
    parser.add_argument("--new_dict", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    old = open(args.old_dict, encoding="utf-8").read().rstrip("\n").split("\n")
    new = new_charset(old)
    open(args.new_dict, "w", encoding="utf-8", newline="\n").write("\n".join(new) + "\n")

    index = {c: i for i, c in enumerate(old)}
    source = [index[c] if c in index else index[base_letter(c, index)] for c in new] + [len(old)]
    state = paddle.load(args.weights)
    changed = []
    for name, value in state.items():
        if not hasattr(value, "shape"):
            continue
        for special in (1, 4):
            size = len(old) + 1 + special
            for axis, dim in enumerate(value.shape):
                if dim == size:
                    rows = paddle.to_tensor(list(range(special)) + [special + i for i in source])
                    value = paddle.index_select(paddle.to_tensor(value), rows, axis=axis)
                    changed.append((name, special, axis, list(value.shape)))
        state[name] = value
    paddle.save(state, args.out)
    print("bộ cũ", len(old), "bộ mới", len(new), "| đã đổi", changed)


if __name__ == "__main__":
    main()

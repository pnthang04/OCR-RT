# ruff: noqa: E402, E731, E741
# Chạy trên Kaggle: pipeline_run.py <cấu hình,cấu hình>. chạy PP-StructureV3 với model đọc chữ ViLiteOCR, theo từng cấu hình bật/tắt
import json
import os
import re
import sys
import time
import traceback

os.chdir("/content")
sys.path.insert(0, "/content")
names = sys.argv[1].split(",")
W = "/kaggle/working/full/"
os.makedirs(W, exist_ok=True)
import cv2
import numpy as np
import onnxruntime as ort
from common import ctc, prep
from paddleocr import PPStructureV3
import paddlex.inference.models.text_recognition.predictor as M

o = ort.SessionOptions()
o.intra_op_num_threads = 2
s = ort.InferenceSession("b.onnx", o, providers=["CPUExecutionProvider"])
I = s.get_inputs()[0].name
CH = open("vi.txt", encoding="utf-8").read().rstrip("\n").split("\n")
C = next(getattr(M, n) for n in ("TextRecRunnerPredictor", "TextRecPredictor") if hasattr(M, n))
dem = [0]


def process(self, batch_data, return_word_box=False):
    assert not return_word_box
    ims = [x if isinstance(x, np.ndarray) else cv2.imread(x) for x in batch_data.instances]
    T = []
    S = []
    for im in ims:
        t, c = ctc(s.run(None, {I: prep(im)})[0][0], CH)
        T.append(t)
        S.append(float(np.mean(c)) if c else 0.0)
        dem[0] += 1
    return {
        "input_path": batch_data.input_paths,
        "page_index": batch_data.page_indexes,
        "input_img": ims,
        "rec_text": T,
        "rec_score": S,
        "vis_font": [self.vis_font] * len(ims),
    }


C.process = process
chart = any(n == "co_bieu_do" for n in names)
P = PPStructureV3(
    layout_detection_model_name="PP-DocLayout-S",
    text_detection_model_name="PP-OCRv6_tiny_det",
    text_recognition_model_name="PP-OCRv6_tiny_rec",
    doc_orientation_classify_model_name="PP-LCNet_x1_0_doc_ori",
    doc_unwarping_model_name="UVDoc",
    textline_orientation_model_name="PP-LCNet_x0_25_textline_ori",
    table_classification_model_name="PP-LCNet_x1_0_table_cls",
    wired_table_structure_recognition_model_name="SLANet_plus",
    wireless_table_structure_recognition_model_name="SLANet_plus",
    wired_table_cells_detection_model_name="RT-DETR-L_wired_table_cell_det",
    wireless_table_cells_detection_model_name="RT-DETR-L_wireless_table_cell_det",
    seal_text_detection_model_name="PP-OCRv4_mobile_seal_det",
    seal_text_recognition_model_name="PP-OCRv6_tiny_rec",
    formula_recognition_model_name="PP-FormulaNet-S",
    text_det_limit_side_len=1536,
    text_det_limit_type="max",
    text_det_thresh=0.2,
    text_det_box_thresh=0.4,
    text_det_unclip_ratio=1.4,
    text_rec_score_thresh=0.0,
    use_doc_orientation_classify=True,
    use_doc_unwarping=True,
    use_textline_orientation=True,
    use_seal_recognition=True,
    use_table_recognition=True,
    use_formula_recognition=True,
    use_chart_recognition=chart,
    use_region_detection=False,
    **({} if os.environ.get("CO_GPU") == "1" else {"enable_mkldnn": False}),
)
print("nap xong", flush=True)
A = dict(
    use_doc_orientation_classify=True,
    use_doc_unwarping=True,
    use_textline_orientation=True,
    use_seal_recognition=True,
    use_table_recognition=True,
    use_formula_recognition=True,
    use_chart_recognition=False,
    use_region_detection=False,
    use_e2e_wired_table_rec_model=False,
    use_e2e_wireless_table_rec_model=False,
    text_rec_score_thresh=0.0,
)
V = {
    "du": {},
    "co_bieu_do": dict(use_chart_recognition=True),
    "bo_xoay_trang": dict(use_doc_orientation_classify=False),
    "bo_chinh_cong": dict(use_doc_unwarping=False),
    "bo_xoay_dong": dict(use_textline_orientation=False),
    "bo_bang": dict(use_table_recognition=False),
    "bo_tim_o": dict(use_e2e_wired_table_rec_model=True, use_e2e_wireless_table_rec_model=True),
    "bo_cong_thuc": dict(use_formula_recognition=False),
    "bo_con_dau": dict(use_seal_recognition=False),
}
L = json.load(open("full_items.json"))
for n in names:
    out = {}
    t0 = time.time()
    lab = {}
    for i, (k, f) in enumerate(L):
        t = time.time()
        try:
            md = []
            for r in P.predict(f, **{**A, **V[n]}):
                try:
                    m = r._to_markdown(pretty=False)
                except TypeError:
                    m = r.markdown
                x = m["markdown_texts"]
                md.append(x if isinstance(x, str) else "\n\n".join(x))
                for b in r.get("parsing_res_list") or []:
                    z = getattr(b, "label", None) or (b.get("block_label") if isinstance(b, dict) else None)
                    lab[z] = lab.get(z, 0) + 1
            x = re.sub(r"<div[^>]*>\s*<img[^>]*>\s*</div>|<img[^>]*>", "", "\n\n".join(md))
            out[k] = {"md": x, "s": round(time.time() - t, 2)}
        except Exception as e:
            out[k] = {"md": "", "loi": repr(e)[-400:], "s": round(time.time() - t, 2)}
            if sum(1 for v in out.values() if v.get("loi")) < 3:
                traceback.print_exc()
        if i % 40 == 0:
            print(n, i + 1, "/", len(L), "%.0fs" % (time.time() - t0), flush=True)
    json.dump(out, open(W + n + ".json", "w"), ensure_ascii=False)
    print(
        "XONG",
        n,
        len(out),
        "loi",
        sum(1 for v in out.values() if v.get("loi")),
        "giay/trang %.2f" % np.median([v["s"] for v in out.values()]),
        "dong doc",
        dem[0],
        lab,
        flush=True,
    )
    dem[0] = 0

# So sánh các bộ đọc chữ có sẵn

Chấm trên dòng scan thật của `ademax/ocr_scan_vi_01` (tập test), cả ảnh gốc (`clean`) và ảnh giả lập chụp (`photo`).
Kết quả: [`docs/research/ket-qua-giai-doan-1.md`](../docs/research/ket-qua-giai-doan-1.md).

Chạy trên máy Linux, đặt các file của thư mục này vào `/content/p1`:

```bash
bash setup_colab.sh && cd /content/p1 && source env/bin/activate
python run_recognizers.py v5vi clean 1000   # v5vi | tiny | v6m | tess ; clean | photo ; số dòng
python reread_test.py clean                 # đọc 4 lần với ảnh biến đổi nhẹ
python score_reviewed.py                    # chấm 400 dòng đầu bằng nhãn đã soát
```

`score_reviewed.py` cần `out_v5vi_clean.json`, vì 28 nhãn sai được thay bằng kết quả đọc đúng của model đó.

Chấm trên ảnh hoá đơn thật của MC-OCR 2021 (tải và giải nén các mục `text_recognition*` của bộ trên Kaggle):

```bash
python mcocr.py <thư mục ảnh dòng> text_recognition_val_data.txt ten=model.onnx:vi_dict.txt
```

Chấm cả hai bước, tìm dòng rồi đọc chữ, trên ảnh nguyên tấm bằng đúng mã của trang demo (cần Node và `onnxruntime-node`; chép `web/ocr.js` thành `ocr.mjs`):

```bash
node page_read.mjs cau_hinh.json 0 1        # định dạng cấu hình ghi ở đầu file; 0 1 là phần 0 trong 1 phần
python page_score.py ket_qua.0.json
```

Chấm một model mới trên cùng 400 dòng (CER, tốc độ, khả năng tự phát hiện dòng sai):

```bash
python score_finetuned.py model.onnx vi_dict.txt gt400_reviewed.json test.parquet ket_qua.json
```

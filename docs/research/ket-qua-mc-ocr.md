# Kết quả trên MC-OCR 2021

Ngày 29/12/2026. MC-OCR 2021 là cuộc thi đọc hoá đơn Việt Nam chụp bằng điện thoại. Dự án dùng
[bản trên Kaggle](https://www.kaggle.com/datasets/domixi1989/vietnamese-receipts-mc-ocr-2021), có sẵn ảnh từng dòng đã cắt.
Chấm một lần trên toàn bộ phần val (1.300 dòng, 23.739 ký tự), nhãn giữ nguyên. Không dòng nào của bộ này được dùng để train model của dự án.

| Model | CER [khoảng 95%] | CER bỏ dấu | Dòng đúng hết | Dòng có số bị sai số | ms/dòng* |
|---|---:|---:|---:|---:|---:|
| Tiny tiếng Việt, bản chính | 13,71% [12,60–14,91] | 10,41% | 32,0% | 32,4% | 7,3 |
| Tiny tiếng Việt, bản demo và app | 13,05% [11,92–14,31] | 9,89% | 35,4% | 24,9% | 7,3 |
| PP-OCRv5 mobile tiếng Việt | **9,49%** [8,46–10,73] | 7,16% | 43,8% | 15,7% | 45,6 |
| Tiny gốc | 17,91% [16,95–19,10] | 10,52% | 22,2% | 18,5% | 8,7 |

\* Trung vị trên CPU Colab, 1 luồng.

- Đây là CER trên dòng cắt sẵn, **không phải thước đo hay tập chấm chính thức của cuộc thi**, nên không so được với bảng xếp hạng.
- Trên bản scan bản chính sai 0,54%, ở đây 13,71%: model chưa quen chữ in nhiệt, phông máy tính tiền và ảnh mờ.
- Bỏ dấu thì bản tiny tiếng Việt gần như không hơn bản gốc. Phần cải thiện chủ yếu nằm ở dấu, còn khả năng nhìn mặt chữ trong ảnh xấu chưa tăng.
- **Đọc số kém hơn cả bản gốc** (24,9–32,4% so với 18,5% số dòng). Mẫu lỗi hay gặp: `0` thành `o`. Cần thêm số tiền, ngày giờ và phông hoá đơn vào dữ liệu tự tạo.
- Một phần lỗi là do nhãn: có nhãn sai chữ và khác nhau về dấu cách, dấu câu. Chưa soát lại nên mọi model đều bị tính cao hơn thực tế.

Chạy lại: `benchmarks/mcocr.py`.

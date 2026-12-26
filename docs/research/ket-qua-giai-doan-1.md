# Kết quả giai đoạn 1 (26/12/2026)

Dữ liệu: 400 dòng đầu của tập test `ademax/ocr_scan_vi_01` (scan văn bản hành chính, giấy phép không ghi rõ).
Đã soát 130 dòng mà nhãn và PP-OCRv5 tiếng Việt khác nhau; 28 dòng model đúng còn nhãn sai, 16 dòng được viết lại nhãn.
270 dòng khớp nhau được coi là đúng. Người soát là AI và nhìn thấy kết quả của model, nên số liệu hơi có lợi cho PP-OCRv5.

| Model | Ảnh | CER | CER bỏ dấu | Dòng có số bị sai số | ms/dòng (2 nhân CPU Colab) |
|---|---|---|---|---|---|
| PP-OCRv5 mobile tiếng Việt (dekthedev) | scan | 0,73% | 0,41% | 5,2% | 156 |
| PP-OCRv5 mobile tiếng Việt (dekthedev) | giả lập chụp | 0,80% | 0,36% | 2,6% | – |
| PP-OCRv6 tiny gốc | scan | 15,98% | 2,30% | 5,2% | 27 |
| PP-OCRv6 tiny gốc | giả lập chụp | 18,02% | 3,56% | 3,5% | – |
| Tesseract 5.3.4 (vie) | scan | 4,37% | 2,68% | 19,1% | khoảng 240 |
| Tesseract 5.3.4 (vie) | giả lập chụp | 8,63% | 6,93% | 27,8% | – |
| PP-OCRv6 medium tiếng Việt (tieubaoca), 250 dòng đầu | scan | 2,09% | 1,94% | 2,6% | khoảng 1.200 |
| PP-OCRv6 medium tiếng Việt (tieubaoca), 250 dòng đầu | giả lập chụp | 36,90% | 36,43% | 55,8% | – |

## Tín hiệu nghi ngờ (PP-OCRv5, dòng sai không tính dấu câu cuối)

Tỉ lệ dòng sai bắt được khi xem lại 20% số dòng, kèm khoảng tin cậy 95%. Chọn ngẫu nhiên được khoảng 20%.

| Tín hiệu | Scan | Giả lập chụp |
|---|---|---|
| Điểm tin cậy trung bình | 44% [35–58] | 44% [37–53] |
| Bản tiny gốc đọc lại | 27% | 24% |
| **Đọc 4 lần với ảnh biến đổi nhẹ, xem có lệch nhau** | **70% [59–80]** | **53% [46–62]** (tối đa có thể 89%) |

Ngưỡng 60% đạt trên bản scan, **chưa đạt** trên ảnh giả lập chụp. Đã thử nhiều tín hiệu trên cùng 400 dòng này,
nên phải kiểm tra lại trên dữ liệu khác với model đã train. Ảnh giả lập còn quá dễ, chưa đại diện cho ảnh chụp thật.

## Ghi chú cho giai đoạn 3

- PP-OCRv6 tiny thiếu 92 chữ tiếng Việt; 6.174/6.904 ký tự là chữ Hán. Bỏ chữ Hán ước tính giảm phần đọc chữ từ 4,4 MB còn 2,3 MB.
- Config gốc chỉ train dòng tối đa 25 ký tự, ảnh rộng 320; phải tăng cho dòng văn bản khoảng 80 ký tự.
- PaddleOCR gộp mọi dòng về 40 bước đọc khi train (`rec_lcnetv4.py`), nên dòng dài không học được. Phải chạy `training/patch_paddleocr.sh` trước.
- Khi dừng train bằng `kill`, tiến trình con đọc dữ liệu vẫn giữ bộ nhớ GPU; phải tắt cả chúng.

Chạy lại: xem `benchmarks/README.md`.

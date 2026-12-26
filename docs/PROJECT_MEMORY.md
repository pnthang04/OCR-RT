# OCR-RT Project Memory

Last verified: 2026-12-26

## Purpose

OCR tiếng Việt offline trên Android, dựa trên PP-OCRv6 tiny, có gắn cờ dòng nghi đọc sai. Kế hoạch và ngưỡng: `docs/KE_HOACH.md`.
Hướng cũ (Vintern đọc cả trang) đã dừng; số đo ở `legacy/vintern/NOTES.md`.

## Stable decisions

- Model đọc chữ: PP-OCRv6 tiny, bỏ 6.174 chữ Hán, thêm 92 chữ tiếng Việt; bộ ký tự từ 6.904 còn 822. Chữ mới được khởi tạo từ chữ gần nhất đã có. ONNX khoảng 2,5 MB, chưa nén.
- Dự phòng theo thứ tự: PP-OCRv6 small, PP-OCRv5 mobile tiếng Việt (mốc so sánh, CER 0,73%).
- Dữ liệu train: 150.000 dòng tạo từ Wikipedia, 9.033 dòng scan thật kèm bản làm xấu, mỗi bản lặp 3 lần; tổng 204.198 dòng. Loại 1.368 dòng scan gần trùng tập test. Val 1.200 dòng (600 scan, 600 tạo).
- Tập test: 400 dòng đầu của tập test `ademax/ocr_scan_vi_01`, nhãn đã soát (44 dòng được sửa). Giấy phép bộ dữ liệu không ghi rõ.
- Ưu tiên văn bản thường; bảng biểu chỉ đo khả năng đọc chữ và số trong ô, chưa dựng lại hàng cột.

- Demo web (`web/`): chạy ONNX Runtime Web một luồng trong Web Worker, ảnh không rời máy. Bản công khai chỉ dùng model train bằng dữ liệu tự tạo, vì `ocr_scan_vi_01` không ghi giấy phép.
- Markdown (`toMarkdown` trong `web/ocr.js`) suy ra bằng luật từ vị trí dòng và cách đánh số; chưa dựng bảng.

## Verified results

- Các model có sẵn và tín hiệu nghi ngờ: `docs/research/ket-qua-giai-doan-1.md`.
- Trọng số đã đổi bộ ký tự, chưa train: độ giống 0,82 trên val thử. Sau 3.000 bước train: 0,972, dòng đúng hoàn toàn 71,2% (val đầy đủ).
- ONNX khớp Paddle, lệch tối đa 4e-5.
- Train trên T4: khoảng 8 GB bộ nhớ, 24 phút mỗi vòng, batch 64.

## Pitfalls

- PaddleOCR gộp mọi dòng về 40 bước đọc khi train; phải chạy `training/patch_paddleocr.sh`.
- Paddle 3.3 sinh `linear_v2` mà paddle2onnx không hỗ trợ; dùng `export/export_model.py`.
- `make_lines.py` phải tạo tiến trình bằng `spawn`; `fork` sau khi dùng OpenCV bị treo.
- Dừng train bằng `kill` để sót tiến trình đọc dữ liệu vẫn giữ bộ nhớ GPU.
- Colab thu máy sau khoảng 20 phút nếu không có lệnh nào chạy qua notebook, kể cả khi tiến trình nền đang train và máy trả phí. Phải gọi một lệnh `exec` mỗi 3 phút và sao lưu checkpoint trong lúc train.

## Pending

- [ ] Train đủ 6 vòng và chấm một lần trên 400 dòng test.
- [ ] Đo lại cách tìm dòng nghi sai trên model mới; trên ảnh giả lập chụp mới đạt 53%, ngưỡng 60%.
- [ ] Tập test có bảng biểu và ảnh chụp thật.
- [ ] Nén INT8, đo tốc độ trên điện thoại, app Android.

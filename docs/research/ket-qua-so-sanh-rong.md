# So sánh ViLiteOCR với 13 model khác

Ngày 30/12/2026. Mọi model đọc cùng ảnh và được chấm bằng cùng một mã (`benchmarks/compare_pages.py`).

![Dung lượng và độ chính xác](../images/so-sanh-dung-luong.png)

## Kết quả

F1 theo từ, càng cao càng tốt. Trong ngoặc là chênh lệch so với ViLiteOCR. Dấu ≈ nghĩa là chênh lệch nằm trong sai số (khoảng 95% chứa số 0).

| Model | Dung lượng | Tài liệu, 160 trang | Ảnh đời thường, 150 ảnh | Báo xưa, 20 trang | Biển hiệu, 800 ảnh | Sai ký tự, dòng hoá đơn |
|---|---:|---:|---:|---:|---:|---:|
| **ViLiteOCR** | 4,2 MB | **61,0** | **54,0** | **72,1** | **54,5** | 10,06% |
| PP-OCRv6 tiny (gốc) | 6,1 MB | 30,3 (−30,7) | 30,6 (−23,4) | 31,6 (−40,6) | 29,3 (−25,2) | 17,91% |
| Tesseract 5 | 12 MB | 48,3 (−12,7) | 18,9 (−35,0) | 74,2 (+2,1) ≈ | 11,7 (−42,9) | 19,57% |
| PP-OCRv5 mobile | 12,8 MB | 65,6 (+4,5) | 65,1 (+11,2) | 80,6 (+8,5) | 69,9 (+15,4) | 9,49% |
| VieSVTR v7 | 33 MB | 68,5 (+7,5) | 64,4 (+10,5) | 81,5 (+9,4) | 68,6 (+14,1) | 4,29%* |
| AsterNet | 45 MB | 56,8 (−4,2) | 32,8 (−21,2) | 67,9 (−4,2) | 24,9 (−29,7) | 19,87% |
| PP-OCRv6 medium tiếng Việt | 64 MB | 40,4 (−20,6) | 35,3 (−18,7) | 54,3 (−17,8) | 39,6 (−14,9) | 22,82% |
| EasyOCR | 92 MB | 49,6 (−11,4) | 38,2 (−15,8) | 40,6 (−31,6) | 41,3 (−13,3) | 27,13% |
| VietOCR Seq2Seq | 93 MB | 62,4 (+1,4) ≈ | 56,7 (+2,7) | 75,9 (+3,7) | 58,5 (+4,0) | 14,80% |
| PP-OCRv6 medium | 139 MB | 34,1 (−26,9) | 37,3 (−16,7) | 37,6 (−34,5) | 37,7 (−16,8) | 15,78% |
| VietOCR Transformer | 156 MB | 65,7 (+4,7) | 58,1 (+4,1) | 78,8 (+6,6) | 60,8 (+6,2) | 11,34% |
| PaddleOCR-VL 1.8 | 1,9 GB | 87,2 (+26,2) | 66,6 (+12,7) | 86,6 (+14,4) | 57,5 (+3,0) | – |
| SenOCR-Vi | 3,8 GB | 81,4 (+20,4) | 57,0 (+3,1) ≈ | 83,8 (+11,7) | 36,9 (−17,6) | – |
| Qwen3-VL 4B | 8,9 GB | 77,5 (+16,5) | 70,0 (+16,1) | 67,6 (−4,5) ≈ | 73,4 (+18,6)† | – |

<sub>* VieSVTR có học từ phần train của chính bộ hoá đơn này nên được lợi. † Qwen3-VL đọc 750/800 ảnh vì hết giờ; chênh lệch tính trên đúng 750 ảnh đó.</sub>

- **Nhỏ nhất trong các model đã so**, và hơn 6 trong 10 model chạy được trên CPU ở cả tài liệu lẫn ảnh đời thường.
- **PP-OCRv5 vẫn đọc tốt hơn** ở cả bốn bộ ảnh, dù lớn gấp 3 lần. Khoảng cách lớn nhất là biển hiệu.
- **VieSVTR v7** cũng hơn ở cả bốn bộ, nặng gấp 8 lần, mỗi dòng mất khoảng 136 ms so với 12 ms.
- **Model lớn** hơn rõ nhất ở tài liệu. Ở báo xưa Qwen3-VL ngang ViLiteOCR; ở biển hiệu SenOCR-Vi kém hơn vì được làm cho giấy tờ.

## Đọc cùng một ảnh

![Bốn model đọc cùng ba ảnh](../images/so-sanh-doc.jpg)

Mỗi nhóm lấy ảnh có điểm ViLiteOCR gần mức trung vị nhất, sau khi bỏ trang có công thức và trang có số điện thoại hoặc thông tin cá nhân. Ảnh từ MDPBench và CC-OCR.

## Tốc độ trên CPU

24 ảnh, 1 luồng CPU máy chủ, chưa phải điện thoại:

| Model | Giây mỗi ảnh (trung vị) | Bộ nhớ cao nhất |
|---|---:|---:|
| **ViLiteOCR** | **1,1** | 709 MB |
| Tesseract 5 | 2,1 | 116 MB |
| PP-OCRv5 mobile | 2,7 | 820 MB |
| VietOCR Seq2Seq (chỉ phần đọc) | 3,5 | 885 MB |
| VietOCR Transformer (chỉ phần đọc) | 7,9 | 885 MB |
| PP-OCRv6 medium | 10,6 | 1.445 MB |
| EasyOCR | 89,1 | 4.426 MB |

## Cách chấm

- **Bộ ảnh:** phần tiếng Việt của MDPBench (40 tài liệu, mỗi tài liệu 1 bản số và 3 ảnh chụp), phần tiếng Việt của CC-OCR, 20 trang báo xưa, tập test của VinText, 1.300 dòng hoá đơn MC-OCR 2021.
- **F1 theo từ:** không phân biệt hoa thường, không xét thứ tự. Vì vậy điểm này **không phạt** việc trộn cột hay mất bảng.
- **Khoảng 95%:** bốc mẫu lại 2.000 lần, 4 ảnh của cùng một tài liệu luôn đi cùng nhau.
- Không ảnh nào được dùng để train hay chọn model.

## Lưu ý

- Lần chấm đầu, đáp án MDPBench thiếu chữ trong bảng nên model đọc đúng bảng bị tính sai. Đã sửa và chấm lại tất cả; ViLiteOCR từ 56,4 lên 61,0, nhận xét không đổi. Chữ trong công thức vẫn chưa có trong đáp án.
- VietOCR, VieSVTR, AsterNet và PP-OCRv6 medium tiếng Việt chỉ đọc dòng, nên dùng bộ tìm dòng của ViLiteOCR.
- AsterNet không công bố cách xử lý ảnh đầu vào; số trên là cách tốt nhất trong 6 cách đã thử.
- SenOCR-Vi chạy bằng vLLM thay cho cách của tác giả. Trên 9 ảnh thử, hai cách cho 75,3 và 76,2 điểm.
- PaddleOCR-VL không đọc ra chữ nào ở 63 ảnh, chủ yếu là biển hiệu.

## Nguồn dữ liệu

MDPBench (Apache 2.0), CC-OCR (MIT), báo xưa (CC BY-NC 4.0). VinText chỉ dùng cho nghiên cứu: Nguyen và cộng sự, *Dictionary-guided Scene Text Recognition*, CVPR 2021.

# OCR-RT: đọc giấy tờ tiếng Việt ngay trên điện thoại

Dự án xây một app Android **chụp giấy tờ tiếng Việt, đọc ra chữ khi không có mạng, và chỉ ra chỗ có thể đọc sai**.
Phần đọc chữ dựa trên PP-OCRv6 tiny của PaddlePaddle, được dạy thêm tiếng Việt và thu còn khoảng 2,5 MB.

> **Trạng thái (12/2026): đang làm.** Model tiếng Việt đang được train, chưa có điểm trên tập test. App chưa bắt đầu.

## Vì sao làm

- Giấy tờ thường có thông tin riêng tư, nên xử lý ngay trên máy tốt hơn là gửi ảnh lên mạng.
- PP-OCRv6 bản gốc thiếu khoảng 90 chữ tiếng Việt có dấu (`ạ ế ộ ư`…), nên không thể viết đúng tiếng Việt.
- OCR nào cũng có lúc sai. Biết **chỗ nào đáng ngờ** giúp người dùng chỉ phải xem lại vài dòng.

## Cách hoạt động

```text
Ảnh trang giấy → tìm dòng chữ (1,7 MB) → đọc từng dòng (2,5 MB) → tô vàng dòng nghi sai → văn bản
```

## Kết quả đến nay

Các model có sẵn, chấm trên 400 dòng scan văn bản hành chính có nhãn đã soát lại (CER: tỉ lệ sai ký tự):

| Model | Bản scan | Giả lập ảnh chụp | ms/dòng, 2 nhân CPU |
|---|---|---|---|
| PP-OCRv5 mobile tiếng Việt | **0,73%** | **0,80%** | 156 |
| PP-OCRv6 medium tiếng Việt (250 dòng) | 2,09% | 36,90% | khoảng 1.200 |
| Tesseract 5 | 4,37% | 8,63% | khoảng 240 |
| PP-OCRv6 tiny gốc, chưa học tiếng Việt | 15,98% | 18,02% | **27** |

**Tìm dòng nghi sai:** đọc mỗi dòng 4 lần với ảnh biến đổi nhẹ rồi xem có lệch nhau không. Xem lại 20% số dòng bắt được
70% dòng sai trên bản scan và 53% trên ảnh giả lập chụp (thử với PP-OCRv5; chọn ngẫu nhiên được khoảng 20%).

**Hạn chế:** chưa thử trên bảng biểu, hoá đơn, chữ viết tay hay ảnh chụp thật bằng điện thoại. Nhãn test do AI soát
bằng mắt trên ảnh, chưa có người kiểm tra lại. Chi tiết: [kết quả giai đoạn 1](docs/research/ket-qua-giai-doan-1.md).

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| [`benchmarks/`](benchmarks) | Chấm và so sánh các bộ đọc chữ, thử cách tìm dòng nghi sai |
| [`training/`](training) | Tạo ảnh dòng chữ, đổi bộ ký tự, cấu hình train |
| [`export/`](export) | Xuất model sang ONNX và kiểm tra khớp bản gốc |
| [`tests/`](tests) | Kiểm thử phần tạo dữ liệu và bộ ký tự |
| [`docs/`](docs) | [Kế hoạch](docs/KE_HOACH.md), kết quả và tài liệu đã đọc |
| [`legacy/`](legacy) | Hướng cũ: Vintern đọc cả trang và API Tesseract, chỉ để tham khảo |

## Train lại

Cần Linux và GPU NVIDIA khoảng 8 GB trống. Đã chạy trên Colab Tesla T4; đặt các file của `training/` và `export/` vào `/content`:

```bash
cd /content
bash setup_colab.sh                                             # môi trường, trọng số gốc, 150.000 ảnh dòng chữ
env/bin/python PaddleOCR/tools/train.py -c tiny_vi.yml          # train
bash export_onnx.sh output/tiny_vi/best_accuracy export_tiny    # xuất ONNX
```

`patch_paddleocr.sh` (được gọi sẵn) sửa một điểm của PaddleOCR: khi train, mọi dòng bị gộp về 40 bước đọc nên dòng dài
khoảng 80 ký tự không học được.

## Kiểm thử

```bash
pip install -r requirements-dev.txt
ruff check . && pytest tests
```

## Nguồn

- [PaddleOCR và PP-OCRv6](https://github.com/PaddlePaddle/PaddleOCR) (Apache 2.0): kiến trúc, trọng số gốc, công cụ train.
- [ocr_scan_vi_01](https://huggingface.co/datasets/ademax/ocr_scan_vi_01): dòng scan thật; trang dữ liệu **không ghi giấy phép**.
- [Wikipedia tiếng Việt](https://huggingface.co/datasets/wikimedia/wikipedia) (CC BY-SA): văn bản để tạo ảnh chữ.
- Bộ đọc dùng để so sánh: [PP-OCRv5 tiếng Việt](https://huggingface.co/dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588),
  [PP-OCRv6 medium tiếng Việt](https://huggingface.co/tieubaoca/pp-ocrv6-medium-rec-vietnamese), Tesseract.

Repo không chứa dữ liệu hay trọng số model.

# OCR-RT

**Chụp giấy tờ tiếng Việt, đọc ra chữ ngay trên điện thoại, không cần mạng, và biết chỗ nào có thể đọc sai.**

Phần đọc chữ là một model khoảng **2,5 MB**, fine-tune từ PP-OCRv6 tiny của PaddlePaddle.

> 🚧 **Đang làm (12/2026).** Model tiếng Việt đang được train nên chưa có điểm trên tập test. App Android chưa bắt đầu.

## Vấn đề

PP-OCRv6 tiny rất nhỏ và nhanh, nhưng bộ ký tự của nó thiếu 92 trong 134 chữ có dấu của tiếng Việt:

| | |
|---|---|
| Trên giấy | quận, huyện, thành phố Thủ Đức căn cứ chức năng, nhiệm vụ được giao |
| Bản gốc đọc ra | quân, huyên, thành phó Thū Dúéc cān cú chúc nāng, nhiêm vu dugc giao |

Nếu bỏ qua dấu, nó chỉ sai 2,3% ký tự. Nghĩa là model nhìn được mặt chữ, chỉ chưa biết viết tiếng Việt.

## Cách làm

```mermaid
flowchart LR
    A[Ảnh giấy tờ] --> B[Tìm dòng chữ<br/>1,7 MB]
    B --> C[Đọc từng dòng<br/>2,5 MB]
    C --> D{Đọc lại vài lần,<br/>kết quả có khớp?}
    D -- Khớp --> E[Văn bản]
    D -- Lệch --> F[Tô vàng để<br/>người dùng xem lại]
    F --> E
```

1. **Dạy tiếng Việt:** bỏ 6.174 chữ Hán, thêm 92 chữ còn thiếu. Model đọc chữ giảm từ 4,4 MB còn 2,5 MB.
2. **Tạo dữ liệu:** 150.000 ảnh dòng chữ giả lập bản scan và ảnh chụp, cộng khoảng 9.000 dòng scan thật. Dòng gần giống tập test đều bị loại.
3. **Phát hiện chỗ nghi sai:** đọc mỗi dòng 4 lần trên ảnh biến đổi nhẹ. Các lần đọc lệch nhau là dấu hiệu nên xem lại.

## Kết quả

### Các model có sẵn

Tỉ lệ sai ký tự (CER) trên 400 dòng scan văn bản hành chính, càng thấp càng tốt:

| Model | Bản scan | Giả lập ảnh chụp | Tốc độ mỗi dòng* |
|---|---:|---:|---:|
| PP-OCRv5 mobile tiếng Việt | **0,73%** | **0,80%** | 156 ms |
| PP-OCRv6 medium tiếng Việt** | 2,09% | 36,90% | ~1.200 ms |
| Tesseract 5 | 4,37% | 8,63% | ~240 ms |
| PP-OCRv6 tiny, bản gốc | 15,98% | 18,02% | **27 ms** |
| **PP-OCRv6 tiny, tiếng Việt (dự án này)** | đang train | đang train | chưa đo |

<sub>* Trên 2 nhân CPU của Google Colab, chưa phải điện thoại. ** Chỉ chấm 250 dòng đầu.</sub>

Mục tiêu: CER không quá 2,7%, tức kém PP-OCRv5 không quá 2 điểm.

### Phát hiện dòng đọc sai

Khi người dùng chỉ xem lại 20% số dòng đáng ngờ nhất (thử với PP-OCRv5):

| Cách chọn dòng | Bản scan | Giả lập ảnh chụp |
|---|---:|---:|
| Chọn ngẫu nhiên | ~20% | ~20% |
| Dựa vào điểm tin cậy của model | 44% | 44% |
| **Đọc lại 4 lần** | **70%** | **53%** |

<sub>Con số là tỉ lệ dòng sai tìm được, không tính lỗi dấu câu cuối dòng.</sub>

Cách đo và khoảng tin cậy: [kết quả giai đoạn 1](docs/research/ket-qua-giai-doan-1.md).

## Lộ trình

- [x] So sánh các model có sẵn, thử cách phát hiện dòng sai
- [x] Tạo dữ liệu, mở rộng bộ ký tự
- [ ] Train model tiếng Việt và chấm trên tập test ← *đang ở đây*
- [ ] Trang demo trên GitHub Pages (đã chạy được trên máy, chưa công khai)
- [ ] Nén model, đo tốc độ trên điện thoại
- [ ] Hoàn thiện phần cảnh báo chỗ nghi sai
- [ ] App Android chạy offline

Kế hoạch đầy đủ và điều kiện qua từng bước: [docs/KE_HOACH.md](docs/KE_HOACH.md).

## Chạy thử

**Kiểm thử** (không cần GPU):

```bash
pip install -r requirements-dev.txt
ruff check . && pytest tests
node --test web/ocr.test.mjs
```

**Trang demo:** đặt `det.onnx` (PP-OCRv6 tiny det) và `rec.onnx` (model đọc chữ đã xuất) vào `web/models/`, rồi:

```bash
python -m http.server 8765 --directory web
```

Trang xuất được chữ thường và Markdown. Tiêu đề, gạch đầu dòng và đoạn văn được suy ra từ vị trí dòng, chưa dựng lại bảng.

**Train và xuất model** (Linux, GPU NVIDIA còn trống khoảng 8 GB; đã chạy trên Colab T4). Chép các file trong `training/` và `export/` vào `/content`, rồi:

```bash
cd /content
bash setup_colab.sh                                          # cài đặt, tải trọng số gốc, tạo dữ liệu
env/bin/python PaddleOCR/tools/train.py -c tiny_vi.yml       # khoảng 2,5 giờ
bash export_onnx.sh output/tiny_vi/best_accuracy export_tiny # xuất ONNX và so với bản gốc
```

## Cấu trúc

```text
benchmarks/   so sánh các model có sẵn, thử cách phát hiện dòng sai
training/     tạo ảnh dòng chữ, đổi bộ ký tự, cấu hình train
export/       xuất sang ONNX
web/          trang demo chạy model ngay trong trình duyệt
tests/        kiểm thử phần dữ liệu và bộ ký tự
docs/         kế hoạch, kết quả, tài liệu đã đọc
legacy/       hướng cũ: Vintern đọc cả trang và API Tesseract
```

## Hạn chế

- Chưa thử trên bảng biểu, hoá đơn, chữ viết tay hay ảnh chụp thật bằng điện thoại.
- Tập test chỉ có văn bản hành chính. Nhãn do AI soát bằng mắt, chưa có người kiểm tra lại.
- Cách "đọc lại 4 lần" được chọn trên chính 400 dòng này nên cần kiểm tra lại với model mới.

## Nguồn sử dụng

- **Model gốc và công cụ train:** [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), Apache 2.0.
- **Dòng scan thật:** [ocr_scan_vi_01](https://huggingface.co/datasets/ademax/ocr_scan_vi_01). Bộ này không ghi giấy phép, cần làm rõ trước khi phát hành model.
- **Văn bản để tạo ảnh:** [Wikipedia tiếng Việt](https://huggingface.co/datasets/wikimedia/wikipedia), CC BY-SA.
- **Model so sánh:** [PP-OCRv5 tiếng Việt](https://huggingface.co/dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588), [PP-OCRv6 medium tiếng Việt](https://huggingface.co/tieubaoca/pp-ocrv6-medium-rec-vietnamese), [Tesseract](https://github.com/tesseract-ocr/tesseract).

Repo không chứa dữ liệu và trọng số model.

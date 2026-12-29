# OCR-RT

**Chụp giấy tờ tiếng Việt, đọc ra chữ ngay trên điện thoại, không cần mạng, và biết chỗ nào có thể đọc sai.**

Phần đọc chữ là một model khoảng **2,5 MB**, fine-tune từ PP-OCRv6 tiny của PaddlePaddle.

**[Dùng thử trong trình duyệt](https://pnthang04.github.io/OCR-RT/)** (ảnh không rời khỏi máy bạn) · **[Tải model trên Hugging Face](https://huggingface.co/thangkt/ocr-rt-checkpoints)**

> 🚧 **Đang làm (12/2026).** Model tiếng Việt đã train xong, có trang demo và app Android bản đầu (`android/`). App mới chạy thử trên máy ảo, chưa thử trên điện thoại thật. [Tải APK bản thử 0.2](https://github.com/pnthang04/OCR-RT/releases/tag/v0.2) (Android 9 trở lên, arm64).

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
3. **Sửa phông chữ:** Times và Arial đặt dấu thanh chồng thẳng trên dấu mũ, còn phông miễn phí đặt lệch sang bên. Chỉ khác biệt này đã khiến model sai 3,57% thay vì 0% trên chữ in rõ. Dự án tự tạo phông có dấu chồng để train.
4. **Phát hiện chỗ nghi sai:** đọc mỗi dòng 4 lần trên ảnh biến đổi nhẹ. Các lần đọc lệch nhau là dấu hiệu nên xem lại.

## Kết quả

### Độ chính xác

Tỉ lệ sai ký tự (CER) trên 400 dòng scan văn bản hành chính, càng thấp càng tốt:

| Model | Phần đọc chữ | Bản scan | Giả lập ảnh chụp | Tốc độ mỗi dòng* |
|---|---:|---:|---:|---:|
| **PP-OCRv6 tiny, tiếng Việt (dự án này)** | **2,5 MB** | **0,54%** | 1,78% | **8 ms** |
| PP-OCRv5 mobile tiếng Việt | 8 MB | 0,73% | **0,80%** | 64 ms |
| PP-OCRv6 medium tiếng Việt** | 62 MB | 2,09% | 36,90% | – |
| Tesseract 5 | – | 4,37% | 8,63% | – |
| PP-OCRv6 tiny, bản gốc | 4,4 MB | 15,98% | 18,02% | 10 ms |

<sub>* 2 luồng CPU trên máy Kaggle, chưa phải điện thoại. ** Chỉ chấm 250 dòng đầu.</sub>

- **Bản scan:** sai ít hơn PP-OCRv5 và nhanh hơn khoảng 7 lần. Lưu ý: một phần dữ liệu train cùng nguồn với tập test (đã loại dòng gần trùng), nên chưa chắc giữ được lợi thế trên loại giấy tờ khác.
- **Ảnh chụp giả lập:** vẫn kém PP-OCRv5.
- **Trang demo dùng bản khác:** chỉ học từ dữ liệu tự tạo, vì bộ scan không ghi giấy phép. Bản đó sai 1,24% trên bản scan và 4,62% trên ảnh chụp giả lập.

Chi tiết: [kết quả giai đoạn 3](docs/research/ket-qua-giai-doan-3.md).

### Phát hiện dòng đọc sai

Tỉ lệ dòng sai tìm được khi người dùng chỉ xem lại 20% số dòng đáng ngờ nhất:

| Cách chọn dòng | Bản scan | Giả lập ảnh chụp |
|---|---:|---:|
| Chọn ngẫu nhiên | ~20% | ~20% |
| Đọc lại 4 lần, model của dự án | 55% | 37% |
| Đọc lại 4 lần, PP-OCRv5 | 71% | 54% |

Với model của dự án, cách này chưa đạt mục tiêu 60%. Ghép thêm điểm tin cậy và luật âm tiết tiếng Việt cũng không cải thiện rõ ([chi tiết](docs/research/ket-qua-tin-hieu-nghi-ngo.md)).

<sub>Không tính lỗi dấu câu cuối dòng.</sub>

Cách đo và khoảng tin cậy: [kết quả giai đoạn 1](docs/research/ket-qua-giai-doan-1.md).

## Lộ trình

- [x] So sánh các model có sẵn, thử cách phát hiện dòng sai
- [x] Tạo dữ liệu, mở rộng bộ ký tự
- [x] Train model tiếng Việt và chấm trên tập test
- [x] Trang demo trên GitHub Pages
- [x] Sửa lỗi nhầm dấu chồng (`ề/ễ`, `ố/ỗ`)
- [ ] Đọc ảnh chụp tốt hơn ← *đang ở đây*
- [x] Thử nén INT8: loại vì sai nhiều hơn gấp đôi trên ảnh chụp mà không nhanh hơn ([chi tiết](docs/research/ket-qua-nen-int8.md))
- [ ] Hoàn thiện phần cảnh báo chỗ nghi sai
- [x] App Android bản đầu, chạy offline trên máy ảo
- [ ] Thử và đo tốc độ trên điện thoại thật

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

Trang xuất được chữ thường và Markdown. Tiêu đề hiện ngay trên màn hình, được đoán bằng luật từ vị trí, cỡ chữ, nét in đậm và cách đánh số. Luật mới thử trên trang tự dựng, chưa đo trên giấy tờ thật. Chưa dựng lại bảng.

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
export/       xuất sang ONNX, thử nén INT8
web/          trang demo chạy model ngay trong trình duyệt
android/      app Android (Kotlin), không có quyền Internet
tests/        kiểm thử phần dữ liệu và bộ ký tự
docs/         kế hoạch, kết quả, tài liệu đã đọc
legacy/       hướng cũ: Vintern đọc cả trang và API Tesseract
```

## Hạn chế

- Chưa thử trên bảng biểu, hoá đơn, chữ viết tay hay ảnh chụp thật bằng điện thoại.
- Tập test chỉ có văn bản hành chính. Nhãn do AI soát bằng mắt, chưa có người kiểm tra lại.
- Mỗi bản mới train một lần, và chỉ đo trên một nguồn giấy tờ.

## Nguồn sử dụng

- **Model gốc và công cụ train:** [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), Apache 2.0.
- **Dòng scan thật:** [ocr_scan_vi_01](https://huggingface.co/datasets/ademax/ocr_scan_vi_01). Bộ này không ghi giấy phép; model chính có học từ đó, nên cần làm rõ trước khi dùng thương mại. Bản `tiny_vi_syn` không học từ bộ này.
- **Văn bản để tạo ảnh:** [Wikipedia tiếng Việt](https://huggingface.co/datasets/wikimedia/wikipedia), CC BY-SA.
- **Model so sánh:** [PP-OCRv5 tiếng Việt](https://huggingface.co/dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588), [PP-OCRv6 medium tiếng Việt](https://huggingface.co/tieubaoca/pp-ocrv6-medium-rec-vietnamese), [Tesseract](https://github.com/tesseract-ocr/tesseract).

Repo không chứa dữ liệu train; trọng số model nằm trên [Hugging Face](https://huggingface.co/thangkt/ocr-rt-checkpoints).

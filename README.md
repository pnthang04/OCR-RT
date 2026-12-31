<div align="center">
<img src="docs/images/icon.svg" width="72" alt="">

# ViLiteOCR

**Chụp giấy tờ tiếng Việt, đọc ra chữ ngay trên máy, không cần mạng.**<br>
Model đọc chữ chỉ 2,5 MB, khoảng 8 ms mỗi dòng, tô vàng chỗ có thể đọc sai để bạn xem lại.

[![CI](https://github.com/pnthang04/ViLiteOCR/actions/workflows/android.yml/badge.svg?branch=main)](https://github.com/pnthang04/ViLiteOCR/actions/workflows/android.yml)
![PaddlePaddle](https://img.shields.io/badge/PaddlePaddle-0062b0?logo=paddlepaddle&logoColor=white)
![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-005ced?logo=onnx&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776ab?logo=python&logoColor=white)
![Kotlin](https://img.shields.io/badge/Kotlin-7f52ff?logo=kotlin&logoColor=white)
![Android](https://img.shields.io/badge/Android-9%2B-34a853?logo=android&logoColor=white)
![WebAssembly](https://img.shields.io/badge/WebAssembly-654ff0?logo=webassembly&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-e8a800?logo=javascript&logoColor=white)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-model-ff9d00?logo=huggingface&logoColor=white)](https://huggingface.co/thangkt/ocr-rt-checkpoints)

![Model: 2,5 MB](https://img.shields.io/badge/Model-2%2C5%20MB-2563eb)
![CER bản scan: 0,54%](https://img.shields.io/badge/CER%20b%E1%BA%A3n%20scan-0%2C54%25-2ea44f)
![CER ảnh hoá đơn thật: 10%](https://img.shields.io/badge/CER%20ho%C3%A1%20%C4%91%C6%A1n%20ch%E1%BB%A5p%20th%E1%BA%ADt-10%25-d97706)
![Quyền Internet: không](https://img.shields.io/badge/Quy%E1%BB%81n%20Internet-kh%C3%B4ng-0f5c4d)

[**Xem demo**](https://pnthang04.github.io/ViLiteOCR/) · [Demo trên Hugging Face](https://huggingface.co/spaces/thangkt/ViLiteOCR) · [Tải app Android](https://github.com/pnthang04/ViLiteOCR/releases/tag/v0.3) · [Model trên Hugging Face](https://huggingface.co/thangkt/ocr-rt-checkpoints) · [Kế hoạch](docs/KE_HOACH.md)

<a href="https://pnthang04.github.io/ViLiteOCR/"><img src="docs/images/demo.jpg" width="860" alt="Bên trái là ảnh giấy tờ với khung từng dòng, bên phải là chữ đọc được, dòng nghi sai được tô vàng"></a>
</div>

> [!NOTE]
> Dự án đang làm (12/2026). Đọc tốt bản scan rõ, còn yếu trên ảnh chụp thật. App Android mới chạy trên máy ảo, chưa thử trên điện thoại thật.

## Kết quả

### Độ chính xác

Tỉ lệ sai ký tự (CER), càng thấp càng tốt:

| Model | Phần đọc chữ | Scan hành chính | Giả lập ảnh chụp | **MC-OCR 2021**, ảnh hoá đơn thật | Tốc độ mỗi dòng* |
|---|---:|---:|---:|---:|---:|
| **Dự án này, bản chính** | **2,5 MB** | **0,54%** | 1,78% | 13,71% | **8 ms** |
| **Dự án này, bản demo và app** | **2,5 MB** | 0,93% | 2,61% | 10,06% | **8 ms** |
| PP-OCRv5 mobile tiếng Việt | 8 MB | 0,73% | **0,80%** | **9,49%** | 64 ms |
| PP-OCRv6 tiny, bản gốc | 4,4 MB | 15,98% | 18,02% | 17,91% | 10 ms |
| PP-OCRv6 medium tiếng Việt** | 62 MB | 2,09% | 36,90% | – | – |
| Tesseract 5 | – | 4,37% | 8,63% | – | – |

<sub>* 2 luồng CPU trên máy Kaggle, chưa phải điện thoại. ** Chỉ chấm 250 dòng đầu.</sub>

**Các bộ test**

| Bộ | Gồm gì | Nhãn |
|---|---|---|
| Scan hành chính | 400 dòng đầu phần test của [ocr_scan_vi_01](https://huggingface.co/datasets/ademax/ocr_scan_vi_01) | AI soát lại, sửa 44 dòng |
| Giả lập ảnh chụp | Cùng 400 dòng, làm nghiêng và mờ bằng máy | Như trên |
| MC-OCR 2021 | Cả 1.300 dòng val cắt từ ảnh hoá đơn chụp bằng điện thoại ([bản trên Kaggle](https://www.kaggle.com/datasets/domixi1989/vietnamese-receipts-mc-ocr-2021)) | Giữ nguyên, có một số nhãn sai |

- **Bản scan:** bản chính sai ít hơn PP-OCRv5 và nhanh hơn khoảng 7 lần. Bản này có học khoảng 9.000 dòng cùng nguồn với tập test (đã loại dòng gần trùng), nên lợi thế này chưa chắc giữ được ở giấy tờ khác.
- **Ảnh hoá đơn thật:** bản demo và app còn kém PP-OCRv5 khoảng 0,6 điểm, dù nhỏ hơn 3 lần. Vẫn sai khoảng 1 trong 10 ký tự nên đây là điểm cần cải thiện nhất. Số này tính trên dòng cắt sẵn, không phải thước đo chính thức của cuộc thi.
- **Bản demo và app** chỉ học từ dữ liệu tự tạo, vì bộ scan không ghi giấy phép. Từ bản 0.3, nó học thêm dòng kiểu hoá đơn và học theo PP-OCRv5; bản chính chưa được train lại theo cách này.

**Cả tấm ảnh, từ đầu đến cuối**

Bảng trên chấm từng dòng cắt sẵn. Khi đưa nguyên 231 ảnh hoá đơn thật của MC-OCR 2021 vào đúng mã của app, để máy tự tìm dòng rồi đọc:

| Hệ thống | Dung lượng | Recall tìm dòng, IoU 0,5 | CER chuẩn | Recall nới lỏng | CER nới lỏng |
|---|---:|---:|---:|---:|---:|
| **ViLiteOCR (app và demo)** | **4,2 MB** | 90,8% | 17,54% | 99,5% | 8,27% |
| PP-OCRv5 mobile, cả hai bước | 12,8 MB | **92,0%** | **16,93%** | **99,8%** | **7,67%** |
| PP-OCRv6 tiny, bản gốc | 6,1 MB | 90,8% | 24,77% | 99,5% | 15,89% |

Chỉ chấm được 1.300 dòng có nhãn (tên cửa hàng, địa chỉ, thời gian, tổng tiền). "Chuẩn" phạt cả khi khung máy ngắn hoặc dài hơn vùng người khoanh; "nới lỏng" là cách so của dự án, chỉ cần khung phủ nửa dòng và không phạt chữ in cùng hàng mà nhãn không khoanh. Đừng so hai cột này với bảng trên ([cách chấm](docs/research/ket-qua-ca-tam-anh.md)).

Chi tiết: [kết quả giai đoạn 3](docs/research/ket-qua-giai-doan-3.md) · [MC-OCR 2021](docs/research/ket-qua-mc-ocr.md) · [hoá đơn và học từ PP-OCRv5](docs/research/ket-qua-hoa-don-va-thay.md).

### So với 13 model khác

![ViLiteOCR nhỏ nhất và hơn 6 trong 10 model chạy trên CPU](docs/images/so-sanh-dung-luong.png)

Chấm trên ảnh nguyên trang từ các bộ công khai, mọi model dùng chung một cách chấm. PP-OCRv5 và VieSVTR vẫn đọc tốt hơn nhưng lớn gấp 3 và 8 lần. [Bảng đầy đủ, tốc độ và ảnh so sánh](docs/research/ket-qua-so-sanh-rong.md).

### Phát hiện dòng đọc sai

Tỉ lệ dòng sai tìm được khi người dùng chỉ xem lại 20% số dòng đáng ngờ nhất:

| Cách chọn dòng | Bản scan | Giả lập ảnh chụp |
|---|---:|---:|
| Chọn ngẫu nhiên | ~20% | ~20% |
| Đọc lại 4 lần, bản chính | 55% | 37% |
| Đọc lại 4 lần, bản demo và app | 52% | 28% |
| Đọc lại 4 lần, PP-OCRv5 | 71% | 54% |

Với model của dự án, cách này chưa đạt mục tiêu 60%. Trên ảnh giả lập chụp, bản demo và app có lỗi ở 64% số dòng, nên xem 20% số dòng thì tối đa cũng chỉ bắt được 31%. Ghép thêm điểm tin cậy và luật âm tiết tiếng Việt cũng không cải thiện rõ ([chi tiết](docs/research/ket-qua-tin-hieu-nghi-ngo.md)).

<sub>Không tính lỗi dấu câu cuối dòng.</sub>

Cách đo và khoảng tin cậy: [kết quả giai đoạn 1](docs/research/ket-qua-giai-doan-1.md).

## Điều đáng kể nhất

**79% số dòng đọc sai, và thủ phạm chính là vị trí của dấu.** Bản đầu chỉ học từ dữ liệu tự tạo nhìn mặt chữ rất tốt: bỏ dấu đi thì chỉ sai 0,61% ký tự. Nhưng nó hay nhầm dấu chồng, như `ề` thành `ễ`, `ố` thành `ó`. Lý do nằm ở phông chữ: Times New Roman và Arial đặt dấu thanh **chồng thẳng** trên dấu mũ, còn phông miễn phí dùng để tạo dữ liệu đặt **lệch sang bên**.

| 60 câu in rõ, không làm mờ | Sai ký tự |
|---|---:|
| Liberation Serif, dấu lệch bên | 0,00% |
| Liberation Serif, **chỉ đổi** sang dấu chồng | 3,57% |
| Times New Roman | 3,57% |

Dự án tự dựng phông có dấu chồng rồi train tiếp. Lỗi trên chữ Times về **0%**, còn trên 400 dòng scan thật giảm **từ 3,95% xuống 1,24%**, số dòng có lỗi từ 79% còn 29%, mà không train thêm trên ảnh thật nào.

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
3. **Sửa phông chữ:** tự tạo phông có dấu chồng như Times và Arial để train ([vì sao](#điều-đáng-kể-nhất)).
4. **Dòng hoá đơn và model thầy** (bản demo và app): 260.000 dòng tự tạo, gần nửa là kiểu hoá đơn, học theo cách đọc của PP-OCRv5. Lỗi trên hoá đơn thật giảm từ 13,05% xuống 10,06% ([chi tiết](docs/research/ket-qua-hoa-don-va-thay.md)).
5. **Phát hiện chỗ nghi sai:** đọc mỗi dòng 4 lần trên ảnh biến đổi nhẹ. Các lần đọc lệch nhau là dấu hiệu nên xem lại.

### Model đang dùng

App và trang demo chỉ có **2 model**, tổng cộng 4,2 MB:

| Bước | Model | Dung lượng | Nguồn |
|---|---|---:|---|
| Tìm dòng chữ | PP-OCRv6 tiny det | 1,7 MB | của Baidu, giữ nguyên |
| Đọc từng dòng | PP-OCRv6 tiny rec | 2,5 MB | **train lại cho tiếng Việt** trong dự án này |

Bước đọc lại để tìm chỗ nghi sai dùng chính model đọc chữ, không thêm model nào. Giải thích từng bước: [docs/QUY_TRINH.md](docs/QUY_TRINH.md).

### Đang thử: ViLiteDoc, đọc cả bố cục và bảng

> **Chưa có trong app**, mới chạy thử trên máy chủ. ViLiteDoc nhận ảnh cả trang và trả về Markdown có tiêu đề nhiều cấp, bảng và đúng thứ tự cột.

```mermaid
flowchart TD
    A[Ảnh giấy tờ] --> B[Xoay thẳng trang]
    B --> C[Làm phẳng giấy cong]
    C --> D[Chia vùng]
    C --> E[Tìm dòng]
    E --> F[Đọc chữ<br/>model của dự án]
    D -- Chữ, tiêu đề --> K[Ghép theo thứ tự đọc]
    D -- Bảng --> G[Dựng hàng cột]
    D -. Công thức, tùy chọn .-> I[Đọc công thức ra LaTeX]
    F --> K
    F --> G
    G --> K
    I -.-> K
    K --> R[Cứu dòng<br/>chèn lại dòng bị bỏ sót]
    R --> M[Markdown có tiêu đề và bảng]
```

Điểm trên SEA-Vision, phần tiếng Việt: 1.678 trang có bảng, công thức và hình, thang 100, chấm bằng mã của MDPBench.

| Bộ | Model chia vùng | Dung lượng | Tổng | Chữ | Bảng | Thứ tự đọc |
|---|---|---:|---:|---:|---:|---:|
| ViLiteOCR (app hiện tại) | không có | 4,2 MB | 62,6 | 65,6 | 0 | 64,7 |
| **ViLiteDoc-S** | PP-DocLayout-S | **56 MB** | **87,6** | 89,4 | 72,8 | 85,1 |
| ViLiteDoc-M | PP-DocLayout-M | 74 MB | 83,9 | 85,5 | 81,8 | 83,0 |
| ViLiteDoc-L | PP-DocLayout_plus-L | 180 MB | 88,8 | 90,6 | 85,9 | 85,2 |

Hai model chia vùng nhỏ còn được dạy thêm bằng 32.000 trang tự tạo rồi trộn với trọng số gốc của Baidu, dung lượng không đổi:

| Bộ | Tổng, trước → sau | Bảng, trước → sau |
|---|---:|---:|
| ViLiteDoc-S | 87,6 → 87,6 | 72,8 → **82,9** |
| ViLiteDoc-M | 83,9 → **88,1** | 81,8 → 84,6 |

Train tiếp mà không trộn thì bản S lại tụt 2,7 điểm tổng. Hai bản trộn chưa phát hành ([chi tiết, kể cả phần không đạt](docs/research/ket-qua-vilitedoc.md)).

Các bộ trên chưa bật đọc công thức. Thêm PP-FormulaNet-S (224 MB) vào ViLiteDoc-L thì tổng lên 89,2, riêng công thức được 53,3.

| Việc | Model của Baidu | Dung lượng |
|---|---|---:|
| Xoay thẳng trang | PP-LCNet_x1_0_doc_ori | 7 MB |
| Làm phẳng giấy cong | UVDoc | 30,3 MB |
| Chia vùng | PP-DocLayout-S, M hoặc plus-L | 4,8, 23 hoặc 129 MB |
| Dựng hàng, cột | SLANet_plus | 6,9 MB |
| Đọc công thức (tùy chọn) | PP-FormulaNet-S | 224 MB |

Tìm dòng và đọc chữ dùng lại hai model của app. Cấp tiêu đề suy từ loại vùng và cách đánh số (1., 1.1., 1.1.1.), độ đúng của từng cấp chưa được chấm. Vì sao bỏ các model khác: [thử 12 model](docs/research/ket-qua-quy-trinh-12-model.md).

## Trên màn hình điện thoại

<div align="center">
<img src="docs/images/phone.jpg" width="620" alt="Trang demo ở cỡ màn hình điện thoại: ảnh giấy tờ và phần chữ đã đọc, có tiêu đề">
</div>

<sub>Trang demo ở cỡ màn hình điện thoại, với trang mẫu. App Android có cùng chức năng: chụp hoặc chọn ảnh, sửa chữ, sao chép chữ thường hoặc Markdown.</sub>

## Lộ trình

- [x] So sánh các model có sẵn, thử cách phát hiện dòng sai
- [x] Tạo dữ liệu, mở rộng bộ ký tự
- [x] Train model tiếng Việt và chấm trên tập test
- [x] Trang demo trên GitHub Pages
- [x] Sửa lỗi nhầm dấu chồng (`ề/ễ`, `ố/ỗ`)
- [x] Chấm trên bộ công khai MC-OCR 2021
- [x] Thêm dữ liệu kiểu hoá đơn, học từ PP-OCRv5
- [x] Chấm từ đầu đến cuối trên ảnh hoá đơn nguyên tấm
- [x] Chấm cả trang trên giấy tờ khác hoá đơn (SEA-Vision, MDPBench)
- [ ] Đọc ảnh chụp tốt hơn
- [x] Thử nén INT8: loại vì sai nhiều hơn gấp đôi trên ảnh chụp mà không nhanh hơn ([chi tiết](docs/research/ket-qua-nen-int8.md))
- [ ] Hoàn thiện phần cảnh báo chỗ nghi sai
- [ ] Đưa ViLiteDoc (bố cục, bảng, ảnh bị xoay) vào app ← *đang thử*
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
training/     tạo ảnh dòng chữ và trang tự tạo, đổi bộ ký tự, cấu hình train
export/       xuất sang ONNX, thử nén INT8
web/          trang demo chạy model ngay trong trình duyệt
android/      app Android (Kotlin), không có quyền Internet
tests/        kiểm thử phần dữ liệu và bộ ký tự
docs/         kế hoạch, kết quả, tài liệu đã đọc
legacy/       hướng cũ: Vintern đọc cả trang và API Tesseract
```

## Hạn chế

- Còn sai nhiều trên ảnh hoá đơn chụp thật (khoảng 10% ký tự). Chưa dựng lại bảng, chưa hỗ trợ chữ viết tay.
- Nhãn của tập scan do AI soát bằng mắt, chưa có người kiểm tra lại.
- Mỗi bản mới train một lần.

## Nguồn sử dụng

- **Model gốc và công cụ train:** [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), Apache 2.0.
- **Dòng scan thật:** [ocr_scan_vi_01](https://huggingface.co/datasets/ademax/ocr_scan_vi_01). Bộ này không ghi giấy phép; model chính có học từ đó, nên cần làm rõ trước khi dùng thương mại. Bản demo và app không học từ bộ này.
- **Văn bản để tạo ảnh:** [Wikipedia tiếng Việt](https://huggingface.co/datasets/wikimedia/wikipedia), CC BY-SA.
- **Model thầy và so sánh:** [PP-OCRv5 tiếng Việt](https://huggingface.co/dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588), Apache 2.0, [PP-OCRv6 medium tiếng Việt](https://huggingface.co/tieubaoca/pp-ocrv6-medium-rec-vietnamese), [Tesseract](https://github.com/tesseract-ocr/tesseract).

Repo không chứa dữ liệu train; trọng số model nằm trên [Hugging Face](https://huggingface.co/thangkt/ocr-rt-checkpoints).

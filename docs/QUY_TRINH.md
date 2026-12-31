# Quy trình từ đầu đến cuối

Cập nhật 31/12/2026. File này có 3 phần: app **đang chạy** (ViLiteOCR) thế nào, quy trình đọc cả trang **đang thử** (ViLiteDoc) gồm gì, và model tiếng Việt được **làm ra** ra sao.

| | ViLiteOCR, đang chạy trong app | ViLiteDoc, đang thử |
|---|---|---|
| Đầu vào | một ảnh | một ảnh |
| Đầu ra | chữ, tiêu đề đoán bằng luật, dòng nghi sai tô vàng | Markdown có tiêu đề nhiều cấp, bảng, đúng thứ tự cột; công thức LaTeX là tùy chọn |
| Số model | 2 | 6, thêm 1 nếu đọc công thức |
| Dung lượng | 4,2 MB | S 56 MB, M 74 MB, L 180 MB |
| Điểm SEA-Vision, 1.678 trang tiếng Việt | 62,6 | S 87,6; M 83,9; L 88,8 |
| Tình trạng | đã phát hành (0.3) | chưa vào app |

## 1. App đang chạy

```mermaid
flowchart TD
    A[Ảnh chụp hoặc ảnh có sẵn] --> B[Thu nhỏ, cạnh dài tối đa 1536 điểm ảnh]
    B --> C[Tìm dòng chữ<br/>PP-OCRv6 tiny det, 1,7 MB]
    C --> D[Cắt và xoay từng dòng cho nằm ngang]
    D --> E[Đọc chữ<br/>PP-OCRv6 tiny rec tiếng Việt, 2,5 MB]
    E --> F[Đọc lại 3 lần trên ảnh biến đổi nhẹ]
    F -- Khớp --> G[Giữ nguyên]
    F -- Lệch --> H[Tô vàng để người dùng xem lại]
    G --> I[Đoán tiêu đề bằng luật]
    H --> I
    I --> J[Chữ thường hoặc Markdown]
```

1. **Tìm dòng.** Model cho biết chỗ nào trên ảnh có chữ. Mỗi dòng được bao bằng một khung, khung có thể hơi nghiêng.
2. **Xếp thứ tự.** Gom các khung cùng hàng, đọc từ trên xuống, trái sang phải.
3. **Cắt dòng.** Mỗi khung được cắt ra và xoay cho nằm ngang, cao 48 điểm ảnh.
4. **Đọc chữ.** Model đọc cả dòng một lượt và cho ra chữ có dấu.
5. **Đọc lại.** Cùng model đó đọc thêm 3 lần, trên ảnh co ngang, nới viền và làm mờ nhẹ, tức là tổng cộng 4 lần. Có lần nào lệch thì tô vàng dòng đó.
6. **Đoán tiêu đề.** Dựa vào vị trí, cỡ chữ, nét đậm và cách đánh số (Chương, Điều, 1., 1.1.). Bước này là luật, không phải model.

**Chỗ còn hỏng:** ảnh lộn ngược hoặc xoay phải gần như không đọc được; trang nhiều cột bị trộn cột; chưa dựng được bảng.

## 2. ViLiteDoc, đang thử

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

ViLiteDoc rút gọn từ bộ 12 model bên dưới. Model nào bị bỏ đều có lý do đo được, trừ con dấu và biểu đồ: hai việc này **chưa đo được** nên mới tạm tắt.

### Bộ 12 model ban đầu

```mermaid
flowchart TD
    A[Ảnh giấy tờ] --> B[1. Xoay thẳng trang]
    B --> C[2. Làm phẳng giấy cong]
    C --> D[3. Chia vùng]
    D -- Chữ, tiêu đề --> E[4. Tìm dòng, xoay dòng]
    E --> F[5. Đọc chữ<br/>model của dự án]
    D -- Bảng --> G[6. Tìm ô, dựng hàng cột]
    G --> F
    D -- Con dấu --> H[7. Tìm chữ trên dấu]
    H --> F
    D -- Công thức --> I[8. Đọc công thức]
    D -- Biểu đồ --> J[9. Đọc biểu đồ]
    F --> K[10. Ghép theo thứ tự đọc]
    I --> K
    J --> K
    K --> L[Markdown có tiêu đề và bảng]
```

| Bước | Việc | Model | Dung lượng | Khi nào chạy |
|---:|---|---|---:|---|
| 1 | Nhận ra trang xoay 0, 90, 180 hay 270 độ | PP-LCNet_x1_0_doc_ori | 7 MB | mọi ảnh |
| 2 | Làm phẳng giấy cong, nhăn | UVDoc | 30,3 MB | mọi ảnh |
| 3 | Chia vùng: tiêu đề, chữ, bảng, công thức, con dấu, biểu đồ | PP-DocLayout-S | 4,8 MB | mọi ảnh |
| 4 | Tìm dòng chữ | PP-OCRv6_tiny_det | 1,7 MB | mọi ảnh |
| 4 | Xoay dòng bị ngược | PP-LCNet_x0_25_textline_ori | 1 MB | mọi ảnh |
| 5 | **Đọc chữ** | **PP-OCRv6_tiny_rec, train lại cho tiếng Việt** | **2,5 MB** | mọi ảnh |
| 6 | Bảng có kẻ hay không kẻ | PP-LCNet_x1_0_table_cls | 6,6 MB | có bảng |
| 6 | Tìm từng ô | RT-DETR-L table_cell_det, 2 bản | 124 MB mỗi bản | có bảng |
| 6 | Dựng hàng, cột | SLANet_plus | 6,9 MB | có bảng |
| 7 | Tìm chữ trên con dấu | PP-OCRv4_mobile_seal_det | 4,7 MB | có con dấu |
| 8 | Đọc công thức | PP-FormulaNet-S | 224 MB | có công thức |
| 9 | Đọc biểu đồ | PP-Chart2Table | 1.400 MB | có biểu đồ |

Trừ model đọc chữ, tất cả là model có sẵn của Baidu (PaddleOCR), chưa train gì thêm. Bước đọc lại và tô vàng chưa nằm trong bài thử, nhưng sẽ giữ khi đưa vào app.

**Cách quyết định model nào ở lại:**

1. Chạy đủ quy trình trên 160 trang tài liệu tiếng Việt của MDPBench.
2. Tắt lần lượt từng phần, xem điểm tụt bao nhiêu. Chia vùng và đọc chữ là bắt buộc nên không tắt.
3. Model giúp nhiều mà nặng thì thay bằng model nhỏ, train riêng cho giấy tờ tiếng Việt.
4. Đo lại điểm, dung lượng và tốc độ rồi mới đưa vào app.

**Kết quả lần chạy đầu** (30/12/2026, [chi tiết](research/ket-qua-quy-trinh-12-model.md)):

| Nên làm gì | Model | Vì sao |
|---|---|---|
| Giữ | UVDoc, Doc Ori, SLANet_plus | tắt UVDoc tụt 16,5 điểm; Doc Ori giúp ảnh bị xoay; SLANet_plus dựng bảng |
| Bỏ | Cell Det, Textline Ori, Table Cls | tắt hai model đầu điểm không giảm; Table Cls thừa vì mọi bảng dùng chung SLANet_plus |
| Tùy chọn | FormulaNet-S | nặng 224 MB. Khi chấm cả công thức thì bật lên có lợi: bản L từ 73,0 lên 75,5 trên MDPBench, từ 88,8 lên 89,2 trên SEA-Vision |
| Chưa kết luận | Seal Det, Chart2Table | bộ ảnh không có con dấu tìm được, không chấm biểu đồ |
| Có 3 cỡ | DocLayout-S, M, plus-L | trên MDPBench tìm ra 32, 43 và 57 trong 80 bảng; nặng 4,8, 23 và 129 MB |

ViLiteDoc bỏ các model ở hàng "Bỏ" và "Chưa kết luận", rồi thêm bước **cứu dòng**: dòng đã đọc được mà bước chia vùng làm rơi thì chèn lại đúng chỗ, không tốn thêm model.

| Bộ | Model chia vùng | Dung lượng | SEA-Vision, 1.678 trang | MDPBench, 160 trang |
|---|---|---:|---:|---:|
| **ViLiteDoc-S** | PP-DocLayout-S | **56 MB** | **87,6** | 64,1 |
| ViLiteDoc-M | PP-DocLayout-M | 74 MB | 83,9 | 66,3 |
| ViLiteDoc-L | PP-DocLayout_plus-L | 180 MB | 88,8 | 73,0 |

Điểm trong bảng là khi chưa bật đọc công thức. Hai model chia vùng nhỏ cũng đã được dạy thêm bằng trang tự tạo rồi trộn với trọng số gốc: bản S giữ tổng 87,6 mà điểm bảng tăng từ 72,8 lên 82,9, bản M tăng tổng từ 83,9 lên 88,1. Hai bản này chưa phát hành. Chi tiết: [ViLiteDoc trên SEA-Vision](research/ket-qua-vilitedoc.md).

## 3. Model đọc chữ được làm ra thế nào

```mermaid
flowchart LR
    A[PP-OCRv6 tiny rec<br/>của Baidu] --> B[Đổi bộ chữ:<br/>bỏ chữ Hán, thêm chữ có dấu]
    C[Văn bản tiếng Việt] --> D[Tự tạo ảnh dòng chữ:<br/>bản scan, ảnh chụp, hoá đơn]
    B --> E[Train]
    D --> E
    F[PP-OCRv5 tiếng Việt<br/>làm model thầy] --> E
    E --> G[Xuất ONNX, 2,5 MB]
    G --> H[App Android và trang demo]
```

- **Bộ chữ:** bỏ 6.174 chữ Hán, thêm 92 chữ tiếng Việt còn thiếu. Model giảm từ 4,4 MB còn 2,5 MB.
- **Dữ liệu:** bản trong app chỉ học ảnh tự tạo, 260.000 dòng, gần nửa là kiểu hoá đơn.
- **Model thầy:** chỉ dùng lúc train, không nằm trong app.

## Từ dùng trong file

| Từ | Nghĩa |
|---|---|
| det (detection) | tìm vị trí chữ trên ảnh |
| rec (recognition) | đọc chữ trong khung đã tìm được |
| layout | bố cục: đâu là tiêu đề, đoạn văn, bảng |
| ONNX | định dạng model chạy được trên điện thoại và trình duyệt |
| MDPBench, SEA-Vision | hai bộ ảnh tài liệu công khai dùng để chấm điểm |

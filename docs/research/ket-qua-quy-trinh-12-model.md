# Chạy thử quy trình 12 model

Ngày 30/12/2026. Ghép model đọc chữ của dự án vào PP-StructureV3 với các model nhỏ của Baidu, chạy trên 160 trang tiếng Việt của MDPBench, rồi tắt từng phần để biết phần nào có ích. Chưa train gì thêm. Cả 9 cấu hình chạy hết 160 trang, không lỗi trang nào.

Bộ gọn rút ra từ đây nay có tên **ViLiteDoc**. Kiểm lại trên 1.678 trang khác và kết quả train model chia vùng: [ViLiteDoc trên SEA-Vision](ket-qua-vilitedoc.md).

## Điểm khi chấm cả công thức

Ngày 31/12/2026 đã chạy được thước đo công thức CDM, nên đây là điểm đầy đủ theo cách chấm của MDPBench. **Các bảng ở những mục sau vẫn tính công thức bằng 0**, đừng so hai loại số với nhau.

| Hệ thống | Tổng | Chữ | Bảng | Công thức | Thứ tự đọc |
|---|---:|---:|---:|---:|---:|
| Đủ 12 model | 53,1 | 59,4 | 22,8 | 63,2 | 60,5 |
| Đủ 12 model, tắt Cell Det | 53,7 | 59,4 | 27,9 | 63,2 | 60,5 |
| ViLiteDoc-S, có đọc công thức | 65,4 | 73,2 | 27,9 | 63,0 | 76,7 |
| ViLiteDoc-M, có đọc công thức | 67,5 | 73,6 | 37,7 | 59,1 | 78,5 |
| **ViLiteDoc-L, có đọc công thức** | **75,5** | **81,0** | **46,6** | **70,2** | **82,9** |
| ViLiteDoc-L, tắt đọc công thức | 73,0 | 81,0 | 45,7 | 0 | 82,4 |

- Ba bộ ViLiteDoc đều có bước cứu dòng. Đọc công thức cần thêm PP-FormulaNet-S, 224 MB.
- Khi tắt đọc công thức, bộ chấm bỏ qua những công thức đã khớp với chữ thường, nên cột tổng hơi có lợi. Tính công thức bị bỏ sót là 0 thì ViLiteDoc-L tắt công thức được 72,2.
- **Bẫy khi chạy CDM:** mặc định mỗi công thức chỉ được 30 giây và chạy 32 tiến trình cùng lúc. Trên máy yếu, công thức bị hết giờ và nhận điểm 0 dù đọc đúng. Phải nâng lên 300 giây và giảm còn 3 tiến trình.

## Kết quả lần đầu, công thức tính 0

Điểm theo cách chấm của MDPBench, thang 100. **Công thức tính 0 cho mọi hệ thống** vì lúc đó chưa chạy được CDM, nên không so trực tiếp với bảng xếp hạng chính thức.

| Hệ thống | Tổng | Bản số | Ảnh chụp | Riêng chữ | Riêng bảng |
|---|---:|---:|---:|---:|---:|
| ViLiteOCR hiện tại, 4,2 MB | 44,3 | 60,0 | 39,0 | 54,6 | 0 |
| Đủ quy trình | 49,9 | 59,8 | 46,6 | 59,4 | 22,8 |
| Đủ quy trình, tắt đọc công thức | **52,2** | **62,8** | **48,7** | **62,3** | 22,8 |

- Đủ quy trình hơn app hiện tại 5,6 điểm, nhưng khoảng 95% là −2,1 đến +13,9, tức là **chưa chắc chắn hơn**.
- Tắt đọc công thức thì hơn 7,9 điểm (+0,5 đến +15,9).
- Theo F1 từng từ, không xét thứ tự, quy trình được 56,3 còn app được 61,0. Quy trình xếp chữ đúng chỗ hơn nhưng bỏ sót chữ nhiều hơn.

## Tắt từng model

| Tắt | Dung lượng | Tổng thay đổi [khoảng 95%] | Nhận xét |
|---|---:|---:|---|
| UVDoc, làm phẳng | 30,3 MB | **−16,5** [−21,4; −12,3] | cần nhất, nhưng chiếm khoảng 3 trong 3,7 giây mỗi trang |
| Ba model bảng | 262 MB | **−3,2** [−6,0; −1,0] | mất hết bảng |
| Doc Ori, xoay trang | 7 MB | −1,3 [−4,8; +1,6] | riêng ảnh bị xoay tụt 10,9 điểm chữ, nhưng khoảng còn rộng |
| Seal Det, con dấu | 4,7 MB | 0 | bước chia vùng không thấy con dấu nào, nên **chưa thử được** |
| Chart2Table, biểu đồ | 1.400 MB | +0,3 [0,0; +1,1] | bộ này không chấm nội dung biểu đồ |
| Textline Ori, xoay dòng | 1 MB | +0,5 [+0,1; +0,9] | tắt đi tốt hơn một chút |
| Cell Det, tìm ô | 248 MB | +0,7 [−0,1; +1,7] | **điểm bảng tăng 5,1** [+0,2; +11,2] |
| FormulaNet-S, công thức | 224 MB | **+2,3** [+0,6; +4,8] | chữ thường hay bị nhận nhầm thành công thức |

Dấu cộng nghĩa là tắt đi thì điểm tăng.

## Chỗ yếu nhất: chia vùng

- Đáp án có 80 bảng, PP-DocLayout-S chỉ tìm ra 32.
- Tỉ lệ từ đọc được trên bản số, app so với quy trình: đoạn văn 92% và 84%, tiêu đề 96% và 87%, chữ trong bảng 85% và 33%.
- App đọc mọi dòng tìm được nên không bị mất chữ kiểu này.

## Bộ gọn và năm cách chia vùng

Bộ gọn gồm Doc Ori, UVDoc, model chia vùng, Tiny Det, model đọc chữ của dự án và SLANet_plus. Tắt công thức, con dấu, biểu đồ, xoay dòng và Cell Det. Chạy hết 160 trang, không lỗi trang nào.

**Cứu dòng** (`benchmarks/rescue_lines.py`) là bước thêm vào, chỉ dùng luật nên không tăng dung lượng: dòng đã đọc được mà nằm ngoài mọi vùng, hoặc nằm trong một "ảnh" ôm từ nửa số chữ của trang, được gom thành đoạn và chèn lại đúng thứ tự.

| Chia vùng | Cả bộ | Tổng, chưa cứu dòng | Tổng, có cứu dòng | Hơn app [khoảng 95%] | Chữ | Bảng | Bảng tìm được |
|---|---:|---:|---:|---:|---:|---:|---:|
| ViLiteOCR hiện tại | 4,2 MB | 44,3 | | | 54,6 | 0 | 0/80 |
| PP-DocLayout-S | 56 MB | 53,0 | 64,0 | +19,8 [13,8; 26,5] | 75,2 | 28,2 | 32/80 |
| PP-DocLayout-S, ngưỡng 0,3 | 56 MB | 53,2 | 62,4 | +18,1 [11,6; 25,1] | 71,6 | 31,1 | 44/80 |
| PP-DocLayout-M | 74 MB | 56,6 | 66,0 | +21,8 [16,0; 28,4] | 75,5 | 37,9 | 43/80 |
| PP-DocLayout-L | 180 MB | 56,5 | 65,9 | +21,6 [15,3; 28,9] | 74,8 | 38,7 | 47/80 |
| **PP-DocLayout_plus-L** | 180 MB | 69,9 | **72,2** | +27,9 [22,2; 33,6] | 81,0 | 45,7 | 57/80 |

Cột chữ và bảng là điểm sau khi cứu dòng. Cứu dòng chỉ lấy lại chữ, không dựng lại bảng, nên điểm bảng không đổi.

## Lần vết 12 ảnh khó

- Doc Ori xoay đúng cả 12 ảnh. UVDoc làm phẳng tốt, đôi khi cắt mất mép giấy.
- Hỏng nặng nhất là chia vùng: chữ đọc đúng nhưng nằm ngoài vùng thì bị bỏ. Một báo cáo tài chính đọc đúng 92% số từ, sau khi ghép còn 1%.
- PaddleX 3.8 chỉ chèn dấu cách cuối dòng khi dòng kết thúc bằng chữ a–z, nên `Cụ thể` và `màu sắc` ở hai dòng thành `Cụ thểmàu sắc`. `benchmarks/pipeline_run.py` đã vá. F1 theo từ tăng 1,4 đến 1,7 điểm; điểm MDPBench không đổi vì bộ chấm bỏ dấu cách.
- Thời gian CPU trung vị mỗi ảnh: UVDoc 3,0 giây, tìm dòng 2,3, SLANet_plus 0,5, chia vùng bản S 0,4, đọc chữ 0,4, Doc Ori 0,05.

## Lưu ý

- 160 trang chỉ đến từ 40 tài liệu, nên khoảng sai số rộng.
- Các lựa chọn trên rút ra từ chính 160 trang này; đã kiểm lại trên [SEA-Vision](ket-qua-vilitedoc.md). Bỏ 11 tài liệu đã xem khi viết luật cứu dòng (còn 116 trang), mức hơn app gần như giữ nguyên: bản S +18,1 [10,8; 25,9], bản M +20,2 [13,5; 27,5], plus-L +26,3 [19,5; 33,1].
- Không dùng PP-DocBlockLayout (bước gom khối) của PP-StructureV3 gốc.
- Thời gian đo trên GPU T4, riêng model đọc chữ chạy CPU. Trên CPU, bản thử 4 trang mất khoảng 17 giây mỗi trang.

Chạy lại: `benchmarks/pipeline_run.py`, `benchmarks/rescue_lines.py`, `benchmarks/pipeline_score.py`.

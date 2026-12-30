# Chạy thử quy trình 12 model

Ngày 30/12/2026. Ghép model đọc chữ của dự án vào PP-StructureV3 với các model nhỏ của Baidu, chạy trên 160 trang tiếng Việt của MDPBench, rồi tắt từng phần để biết phần nào có ích. Chưa train gì thêm. Cả 9 cấu hình chạy hết 160 trang, không lỗi trang nào.

## Kết quả chính

Điểm theo cách chấm của MDPBench, thang 100. **Công thức tính 0 cho mọi hệ thống** vì chưa chạy được thước đo CDM, nên không so trực tiếp với bảng xếp hạng chính thức.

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

## Bộ gọn đề xuất

Doc Ori, UVDoc, DocLayout-S, Tiny Det, model đọc chữ của dự án và SLANet_plus: khoảng **53 MB** thay cho 1,9 GB. Table Cls cũng bỏ được vì bảng có kẻ hay không kẻ đều dùng chung SLANet_plus. **Bộ gọn này chưa được chạy**; mới tắt từng phần một, chưa tắt cùng lúc.

## Lưu ý

- 160 trang chỉ đến từ 40 tài liệu, nên khoảng sai số rộng.
- Các lựa chọn trên rút ra từ chính 160 trang này. Trước khi công bố điểm của bộ gọn cần kiểm lại trên dữ liệu khác.
- Không dùng PP-DocBlockLayout (bước gom khối) của PP-StructureV3 gốc.
- Thời gian đo trên GPU T4, riêng model đọc chữ chạy CPU. Trên CPU, bản thử 4 trang mất khoảng 17 giây mỗi trang.

Chạy lại: `benchmarks/pipeline_run.py`, `benchmarks/pipeline_score.py`.

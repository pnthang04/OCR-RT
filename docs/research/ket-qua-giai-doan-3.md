# Kết quả giai đoạn 3: PP-OCRv6 tiny đọc tiếng Việt

Ngày 27/12/2026. Chấm một lần trên 400 dòng scan đã soát nhãn (cùng tập với giai đoạn 1), bằng `benchmarks/score_finetuned.py`.
Mỗi cấu hình chỉ train một lần. Checkpoint được chọn trên tập val, không chọn trên tập test.

| Model | CER bản scan | CER giả lập ảnh chụp | Dòng sai (scan) | ms/dòng* |
|---|---:|---:|---:|---:|
| **Tiny tiếng Việt, dữ liệu tạo + scan** | **0,54%** [0,42–0,66] | 1,78% [1,53–2,08] | 11,0% | 8 |
| Như trên, train thêm với phông dấu chồng | 0,49% [0,38–0,60] | 2,05% [1,81–2,34] | 10,8% | 8 |
| Tiny tiếng Việt, chỉ dữ liệu tạo | 3,95% [3,67–4,21] | 5,65% [5,25–6,05] | 79,0% | 8 |
| **Như trên, train thêm với phông dấu chồng (bản demo)** | **1,24%** [1,04–1,46] | 4,62% [4,17–5,13] | 29,2% | 8 |
| PP-OCRv5 mobile tiếng Việt | 0,73% [0,59–0,88] | **0,80%** [0,65–0,97] | 15,8% | 64 |
| Tiny gốc | 15,98% | 18,02% | 97,5% | 10 |

Dòng "train thêm" học tiếp 6 vòng từ bản ngay phía trên. Tập val dùng để chọn checkpoint có 600 dòng scan, kể cả với bản demo.
Hai bản có dữ liệu scan không khác nhau rõ rệt trên bản scan; bản đầu tốt hơn trên ảnh giả lập chụp và vẫn là bản chính. Làm xấu mỗi dòng scan theo 3 kiểu khác nhau không giúp ảnh chụp tốt hơn.

Trong ngoặc là khoảng 95% (bootstrap theo dòng). "Dòng sai" không tính dấu câu cuối dòng.
\* Trung vị trên CPU máy Kaggle, 2 luồng. Chưa phải tốc độ trên điện thoại.

## So với PP-OCRv5

- Bản scan: bản tiny sai ít hơn 0,09–0,31 điểm (khoảng 95%, so theo cặp). Bỏ 28 dòng có nhãn lấy từ PP-OCRv5 thì kết luận không đổi.
- Giả lập ảnh chụp: bản tiny sai nhiều hơn 0,75–1,24 điểm.
- **Lợi thế cần nói rõ:** khoảng 9.000 dòng scan dùng để train cùng nguồn với tập test (đã loại dòng gần trùng), còn PP-OCRv5 thì không được train theo cách của dự án này. Chưa có bằng chứng bản tiny tốt hơn trên nguồn giấy tờ khác.

Ngưỡng của giai đoạn 3 (kém bản tốt nhất không quá 2 điểm CER): đạt ở cả hai loại ảnh.

## Tự phát hiện dòng sai (đọc 4 lần)

| Model | Xem 20% số dòng, bản scan | Giả lập ảnh chụp |
|---|---:|---:|
| Tiny tiếng Việt | 55% [43–69] | 37% [33–42] |
| PP-OCRv5 | 71% [60–81] | 54% [47–63] |

Với bản tiny, tín hiệu này **chưa đạt ngưỡng 60%**. Trên bản scan, 16% số dòng có các lần đọc lệch nhau và chứa 52% số dòng sai.

## Vì sao bản đầu chỉ dùng dữ liệu tạo kém

Bỏ qua dấu thì nó chỉ sai 0,61%. Lỗi tập trung ở dấu chồng: `ề→ễ`, `ố→ó`, `ế→ễ`, `ể→ễ`.

Nguyên nhân là **vị trí dấu trong phông chữ**. Times New Roman và Arial đặt dấu thanh chồng thẳng trên dấu mũ; gần như mọi phông
miễn phí dùng để tạo dữ liệu lại đặt dấu thanh lệch sang bên. Kiểm chứng bằng 60 câu in rõ, không làm mờ:

| Phông | CER |
|---|---:|
| Liberation Serif gốc (dấu lệch bên) | 0,00% |
| Liberation Serif, chỉ đổi sang dấu chồng | 3,57% |
| Times New Roman | 3,57% |

Cắt sát mép trên không phải nguyên nhân: trên Times, CER gần như không đổi khi cắt (3,5–3,6%).
Cách sửa: `training/stacked_fonts.py` tạo biến thể dấu chồng từ phông miễn phí. Sau khi train thêm bằng dữ liệu này, CER của 60 câu này trên
Times New Roman, Arial và Liberation Serif gốc đều là 0,00%, còn trên 400 dòng scan giảm từ 3,95% xuống 1,24%. Lỗi còn lại chủ yếu là `ế→ể`, `ố→ổ`.

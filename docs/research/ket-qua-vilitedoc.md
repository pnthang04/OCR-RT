# ViLiteDoc trên SEA-Vision, train model chia vùng và model dựng bảng

Ngày 31/12/2026. Ba việc: kiểm lại ViLiteDoc trên một bộ ảnh chưa từng dùng để chỉnh, thử dạy lại hai model chia vùng nhỏ bằng trang tự tạo, và thử dạy lại model dựng bảng.

## Kết quả chính

SEA-Vision, phần tiếng Việt: 1.678 trang của 1.642 tài liệu, có 283 bảng, 281 công thức và 1.904 hình. Thang 100, chấm bằng mã của MDPBench. Mọi bộ ViLiteDoc đều có cứu dòng.

| Hệ thống | Tổng | Chữ | Bảng | Công thức | Thứ tự đọc |
|---|---:|---:|---:|---:|---:|
| ViLiteOCR, app hiện tại, 4,2 MB | 62,6 | 65,6 | 0 | 0 | 64,7 |
| PP-OCRv5, tìm dòng và đọc chữ, 12,8 MB | 62,8 | 65,9 | 0 | 0 | 64,5 |
| **ViLiteDoc-S, 56 MB** | **87,6** | 89,4 | 72,8 | tắt | 85,1 |
| ViLiteDoc-M, 74 MB | 83,9 | 85,5 | 81,8 | tắt | 83,0 |
| ViLiteDoc-L, 180 MB | 88,8 | 90,6 | 85,9 | tắt | 85,2 |
| ViLiteDoc-L, bật đọc công thức, 404 MB | **89,2** | 90,4 | 85,4 | 53,3 | 85,1 |

- ViLiteDoc-S hơn app 25,0 điểm (khoảng 95%: 23,5 đến 26,5). Mức hơn này lặp lại được trên bộ thứ hai, không chỉ do chỉnh trên MDPBench.
- Bản L chỉ hơn bản S 1,1 điểm tổng [0,3; 2,0] dù nặng gấp ba, nhưng hơn 13,1 điểm bảng.
- Bản M thua bản S 3,7 điểm, chủ yếu ở trang báo nhiều cột: 50,8 so với 77,9.
- Cứu dòng tăng 5,2 điểm cho bản S, 4,0 cho bản M và 0,2 cho bản L. Model chia vùng càng yếu thì bước này càng có ích.
- Khi tắt đọc công thức, bộ chấm bỏ qua công thức đã khớp với chữ thường. Tính mọi công thức bị bỏ sót là 0 thì S, M, L được 86,3, 82,8 và 88,0.

## Dạy lại model chia vùng

**Vì sao thử:** PP-DocLayout-S và M bỏ sót nhiều bảng, còn bản plus-L tốt hơn thì nặng 129 MB.

**Cách làm:**

- Tự dựng khoảng 32.000 trang tiếng Việt bằng HTML với chữ từ Wikipedia: báo cáo, bài hai cột, tạp chí, đề thi, slide, báo cáo tài chính, sách, trang nhiều hình. Khung vùng lấy thẳng từ trình duyệt, 7 trong 10 trang được giả lập ảnh chụp. Không dùng ảnh của benchmark nào.
- Train tiếp từ trọng số của Baidu trên 2 GPU T4, khoảng 4 giờ cho cả hai bản.
- Mỗi cỡ có hai bản: **train tiếp**, và **trộn** (lấy trung bình cộng trọng số gốc và trọng số sau khi train).
- Bản train tiếp được chọn làm bản chính theo tập theo dõi tự tạo, ghi lại **trước khi** xem điểm benchmark. Bản trộn chỉ báo cáo thêm.

| F1 trên 799 trang tự tạo, mọi vùng / riêng bảng | Gốc | Train tiếp | Trộn |
|---|---:|---:|---:|
| Bản S | 0,443 / 0,454 | **0,926 / 0,982** | 0,795 / 0,943 |
| Bản M | 0,477 / 0,578 | **0,951 / 0,987** | 0,880 / 0,964 |

Để so sánh, plus-L được 0,789 / 0,854.

### Trên MDPBench, 160 trang, bật đọc công thức

| Bộ | Tổng | Hơn bản gốc [khoảng 95%] | Chữ | Bảng | Công thức | Thứ tự đọc |
|---|---:|---:|---:|---:|---:|---:|
| S gốc | 65,4 | | 73,2 | 27,9 | 63,0 | 76,7 |
| S train tiếp | 66,7 | +1,2 [−4,8; 7,8] | 70,4 | 51,8 | 45,1 | 67,1 |
| S trộn | 70,8 | +5,4 [0,7; 10,3] | 74,0 | 53,9 | 58,1 | 76,3 |
| M gốc | 67,5 | | 73,6 | 37,7 | 59,1 | 78,5 |
| M train tiếp | 70,4 | +2,9 [−1,7; 8,1] | 73,5 | 53,8 | 51,9 | 72,7 |
| M trộn | 71,6 | +4,1 [0,5; 8,5] | 74,5 | 54,8 | 61,0 | 78,1 |

### Trên SEA-Vision, 1.678 trang

Tắt đọc công thức, có cứu dòng.

| Bộ | Tổng | So với bản gốc cùng cỡ [khoảng 95%] | Chữ | Bảng | So bảng với bản gốc | Thứ tự đọc |
|---|---:|---:|---:|---:|---:|---:|
| S gốc | 87,6 | | 89,4 | 72,8 | | 85,1 |
| S train tiếp | 84,9 | **−2,7** [−3,6; −1,9] | 86,1 | 82,1 | +9,3 [5,1; 13,9] | 80,8 |
| **S trộn** | **87,6** | 0,0 [−0,6; 0,6] | 88,9 | **82,9** | **+10,1** [6,3; 14,0] | 84,7 |
| M gốc | 83,9 | | 85,5 | 81,8 | | 83,0 |
| M train tiếp | 86,7 | +2,7 [1,7; 3,7] | 88,0 | 85,7 | +3,9 [1,1; 7,0] | 82,4 |
| **M trộn** | **88,1** | **+4,1** [3,2; 5,1] | 89,5 | 84,6 | +2,8 [0,5; 5,4] | 84,1 |
| plus-L gốc | 88,8 | | 90,6 | 85,9 | | 85,2 |

Bật đọc công thức cho hai bản train tiếp thì tổng gần như không đổi: S 84,9, M 86,8, riêng công thức được 43,0 và 50,7. Chưa chạy bản trộn có đọc công thức trên bộ này.

### Khung bảng và hình trên SEA-Vision

F1, thang 100, khung khớp khi IoU từ 0,5. "Đúng" là tỉ lệ khung máy khoanh là đúng, "đủ" là tỉ lệ khung trong đáp án được tìm ra.

| Model chia vùng | Bảng, F1 | Bảng, đúng | Bảng, đủ | Hình, F1 |
|---|---:|---:|---:|---:|
| S gốc | **72,0** | 79,5 | 65,7 | 69,3 |
| S train tiếp | 51,0 | 37,7 | 78,8 | 64,2 |
| S trộn | 68,7 | 61,9 | 77,0 | 69,2 |
| M gốc | **74,5** | 73,7 | 75,3 | 64,0 |
| M train tiếp | 55,1 | 42,7 | 77,7 | 62,3 |
| M trộn | 67,6 | 58,7 | 79,5 | 69,8 |
| plus-L | 77,3 | 75,3 | 79,5 | 69,5 |

### Rút ra

- **Bản đã chọn trước, train tiếp, không đạt với cỡ S:** thua bản gốc 2,7 điểm tổng. Nó học quá sát trang tự tạo nên hay nhận nhầm thứ khác thành bảng, cứ 10 khung bảng thì chỉ khoảng 4 khung đúng.
- **Bản trộn tốt nhất ở cả hai cỡ.** Cỡ S giữ nguyên điểm tổng mà bảng tăng 10,1 điểm. Cỡ M tăng 4,1 điểm tổng và gần bằng plus-L dù nhẹ hơn 106 MB.
- **Nên dùng bản trộn, nhưng đây là lựa chọn đổi sau khi đã thấy điểm.** MDPBench cho thấy bản trộn hơn trước, SEA-Vision chạy sau và cho cùng kết quả ở cả hai cỡ, nên khó là do may mắn. Con số chính xác vẫn có thể hơi lạc quan.
- Lần sau nên chọn model trên trang thật có đáp án nằm ngoài benchmark, vì tập theo dõi tự tạo đã chọn sai.

## Bảng còn hỏng ở đâu: 500 trang Viet-Table-Markdown

Bộ [Viet-Table-Markdown](https://huggingface.co/datasets/5CD-AI/Viet-Table-Markdown) của 5CD-AI có 64.902 ảnh trang kèm Markdown. Lấy ngẫu nhiên 500 trang ở 5 phần khác nhau, bỏ trang có khối mã. Trong 976 bảng, 143 bảng bị loại vì quá nửa số chữ không thấy trên ảnh, còn 833 bảng. Bộ này không ghi giấy phép nên chỉ dùng để chấm.

Điểm bảng ở đây so từng ô theo đúng hàng, đúng cột, thang 100, khác cách chấm của SEA-Vision. Không có cứu dòng.

| Model chia vùng | Điểm bảng | Sót cả bảng | Sai số cột | Sai số hàng | Đúng khung |
|---|---:|---:|---:|---:|---:|
| S gốc | 21,2 | 75,6% | 2,2% | 2,9% | 19,3% |
| **S trộn** | **80,5** | **7,3%** | 8,3% | 10,2% | 74,2% |
| M trộn | 79,5 | 9,6% | 6,5% | 8,2% | 75,8% |
| plus-L gốc | 67,9 | 21,2% | 8,3% | 6,7% | 63,7% |

- **Model chia vùng gốc bản S bỏ sót 3 trong 4 bảng**, bản trộn chỉ còn sót 7%, tốt hơn cả plus-L.
- Mức hơn này có thể cao hơn thực tế: trang của bộ này trông như dựng bằng máy, giống kiểu trang tự tạo dùng để dạy bản trộn. Trên SEA-Vision bản trộn hơn 10,1 điểm.
- Bản S trộn còn mất 19,5 điểm: **sai số hàng, số cột 7,9**, sót bảng 7,3, sai chữ trong ô 4,2.
- Trong 61 bảng bị sót, 32 bảng bị nhập vào bảng khác trên cùng trang.
- Trong bảng đúng khung, 88,6% số ô đúng hoàn toàn. Trong các ô sai, khoảng 37% là do xếp chữ nhầm ô (ô trống, dính chữ ô bên, thiếu một phần), chỉ 14% là do sai dấu hoặc hoa thường.

Chạy lại: `benchmarks/table_errors.py`. Phần sai số hàng, số cột đã được thử sửa ở mục dưới.

## Dạy lại model dựng bảng: không hơn bản gốc, giữ bản gốc

SLANet_plus (6,9 MB) nhận ảnh một bảng đã cắt, trả về hàng, cột, ô gộp và khung từng ô; nó không đọc chữ. Mình train tiếp từ trọng số của Baidu rồi so ba bản: gốc, train tiếp, và trộn (trung bình cộng hai bộ trọng số). **Chốt trước khi xem điểm:** lấy bản trộn nếu nó hơn bản gốc, không thì giữ bản gốc.

| Dữ liệu train | Số ảnh | Nguồn |
|---|---:|---|
| FinTabNet.c | 36.000 | Bảng tài chính thật, tiếng Anh |
| VietnameseTableVQA, vẽ lại nhiều kiểu | 30.000 | Nội dung thật từ 1.054 bảng Wikipedia tiếng Việt |
| VietnameseTableVQA, ảnh gốc | 3.610 | Chỉ có nhãn hàng, cột |
| Bảng tự tạo | 14.000 | `training/table/tables.py` |

Không dùng ảnh của SEA-Vision, MDPBench hay Viet-Table-Markdown để train hoặc chọn model.

| Đo trên | Gốc | Trộn | Train tiếp |
|---|---:|---:|---:|
| 852 bảng để riêng, cùng nguồn với dữ liệu train: đúng hết cấu trúc | 40,6% | 62,1% | **74,6%** |
| Viet-Table-Markdown, 833 bảng, layout S trộn: điểm bảng | 80,5 | 80,8 | 76,7 |
| – sai số hàng | 10,2% | 6,1% | 4,2% |
| – sai số cột | 8,3% | 10,3% | 17,6% |
| SEA-Vision, 283 bảng, layout S trộn: điểm bảng | 82,9 | 83,2 | 81,5 |
| SEA-Vision, layout S trộn: tổng | 87,6 | 87,6 | 87,5 |

- **Bản trộn ngang bản gốc.** Trên SEA-Vision điểm bảng +0,3 [khoảng 95%: −0,5; 1,2] với layout S, +0,8 [−0,4; 2,3] với layout M (84,6 lên 85,4). Trên Viet-Table-Markdown +0,3 và +0,2. Chênh lệch nào cũng nhỏ, nên **giữ bản gốc**.
- **Bản train tiếp kém hơn:** −1,5 điểm bảng trên SEA-Vision [−3,0; 0,0], −3,8 trên Viet-Table-Markdown. Nó đếm hàng tốt hơn nhưng hay tách thừa cột.
- Điểm trên bảng cùng nguồn tăng gần gấp đôi mà bài thi thật không tăng: model học quen kiểu bảng trong dữ liệu train. Có thể do bảng tiếng Anh chiếm phần lớn và phần tiếng Việt chỉ xoay quanh 1.054 bảng, nhưng chưa thử tách từng nguồn để kiểm chứng.
- Mới train một lần, với một cách pha dữ liệu.

Cách train: PaddleOCR, `configs/table/SLANet_plus.yml`, batch 128, tốc độ học 5e-4 giảm theo cosine, 1 vòng khởi động, 13 vòng, một GPU. Khung ô trong nhãn phải chia theo **cạnh dài** của ảnh, không chia rộng và cao riêng, nếu không khung ô sẽ hỏng. Máy không có mạng cần thêm `Architecture.Backbone.pretrained=False Architecture.Backbone.use_ssld=False`, cả lúc train lẫn lúc xuất model. Tạo dữ liệu: `training/table/prepare_real.py`, `training/table/make_tables.py`.

Nguồn dữ liệu: [VietnameseTableVQA](https://huggingface.co/datasets/YuukiAsuna/VietnameseTableVQA) (CC-BY-4.0), [FinTabNet.c](https://huggingface.co/datasets/bsmock/FinTabNet.c) (CDLA-Permissive-2.0).

Phần mất điểm lớn nhất còn lại là bảng bị bỏ sót (7,3 điểm), thuộc model chia vùng; hơn nửa số đó là bảng bị nhập vào bảng nằm sát bên.

## Lưu ý

- Điểm F1 cao trên trang tự tạo không có nghĩa là tốt trên trang thật: bản train tiếp tăng gấp đôi F1 nhưng nhận nhầm nhiều thứ khác thành bảng.
- Cấp tiêu đề (`#`, `##`…) chưa được chấm. Đáp án SEA-Vision chỉ ghi chỗ nào là tiêu đề, không ghi cấp.
- 965 vùng của SEA-Vision không có nhãn chữ bị bỏ khỏi đáp án, như nhau với mọi hệ thống.
- Mới train một lần cho mỗi model. Trọng số chưa phát hành, app chưa thay đổi.

Chạy lại: `benchmarks/pipeline_run.py` (biến `BO_DIR` trỏ tới model tự train), `benchmarks/rescue_lines.py`, `benchmarks/pipeline_table.py`, `benchmarks/layout_boxes.py`. Tạo trang và cấu hình train: `training/layout/`. Bản trộn là trung bình cộng từng tham số của hai file trọng số, tỉ lệ 0,5.

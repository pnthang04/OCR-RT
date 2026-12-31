# ViLiteOCR Project Memory

Tên cũ là OCR-RT; repo GitHub nay là `pnthang04/ViLiteOCR`. Mã gói Android `io.github.pnthang04.ocrrt` và repo Hugging Face `ocr-rt-checkpoints` giữ tên cũ.

Last verified: 2026-12-31

## Purpose

OCR tiếng Việt offline trên Android, dựa trên PP-OCRv6 tiny, có gắn cờ dòng nghi đọc sai. Kế hoạch và ngưỡng: `docs/KE_HOACH.md`.
Hướng cũ (Vintern đọc cả trang) đã dừng; số đo ở `legacy/vintern/NOTES.md`.

## Stable decisions

- Model đọc chữ: PP-OCRv6 tiny, bỏ 6.174 chữ Hán, thêm 92 chữ tiếng Việt; bộ ký tự từ 6.904 còn 822. Chữ mới được khởi tạo từ chữ gần nhất đã có. ONNX khoảng 2,5 MB, chưa nén.
- Dự phòng theo thứ tự: PP-OCRv6 small, PP-OCRv5 mobile tiếng Việt (mốc so sánh, CER 0,73%).
- Dữ liệu train: 150.000 dòng tạo từ Wikipedia, 9.033 dòng scan thật kèm bản làm xấu, mỗi bản lặp 3 lần; tổng 204.198 dòng. Loại 1.368 dòng scan gần trùng tập test. Val 1.200 dòng (600 scan, 600 tạo).
- Tập test: 400 dòng đầu của tập test `ademax/ocr_scan_vi_01`, nhãn đã soát (44 dòng được sửa). Giấy phép bộ dữ liệu không ghi rõ.
- Benchmark ngoài: 1.300 dòng val của MC-OCR 2021 (ảnh hoá đơn chụp thật), CER bản chính 13,71%, bản demo 10,06% (trước 0.3: 13,05%), PP-OCRv5 9,49%, tiny gốc 17,91%. Bản chính và bản demo trước 0.3 đọc số kém cả bản gốc (`docs/research/ket-qua-mc-ocr.md`). Không dùng phần val này để train hay chọn model.
- Ưu tiên văn bản thường; bảng biểu chỉ đo khả năng đọc chữ và số trong ô, chưa dựng lại hàng cột.

- Demo web (`web/`): chạy ONNX Runtime Web một luồng trong Web Worker, ảnh không rời máy. Bản công khai chỉ dùng model train bằng dữ liệu tự tạo, vì `ocr_scan_vi_01` không ghi giấy phép.
- Markdown (`toMarkdown` trong `web/ocr.js`) suy ra bằng luật từ vị trí dòng, cỡ chữ, cách đánh số và nét đậm (`inkDensity`: lượng mực mỗi điểm ảnh chiều dài, đậm khi hơn 1,18 lần trung vị trang; đo bề dày nét thì hỏng trên ảnh mờ). Cùng luật đó hiện tiêu đề trên màn hình (`headingLevels`). Trên 18 trang tự dựng, mỗi trang một bản nét và một bản giả lập chụp, nhận đúng 60/60 tiêu đề ở cả hai, nhưng luật đã được chỉnh khi nhìn các trang này; chưa đo trên giấy tờ thật. Chưa dựng bảng.
- App Android (`android/`): Kotlin, phần tính toán chép đúng `web/ocr.js`, sửa một bên phải sửa cả hai và test của chúng. Hiện chữ sau một lượt đọc, rồi mới đọc lại để gắn cờ. GitHub Actions build APK và chạy app trên máy ảo ở chế độ máy bay; model lấy từ `gh-pages`. Đẩy tag `v*` thì CI đăng APK lên GitHub Releases (mới nhất `v0.3`, bản thử); nhớ tăng `versionCode`/`versionName` và sửa `android/RELEASE_NOTES.md` trước.
- Trang demo nằm ở nhánh `gh-pages` (kèm hai file ONNX, được người dùng duyệt); `main` không chứa trọng số.
- `thangkt/ocr-rt-checkpoints` trên Hugging Face công khai, chỉ giữ ONNX và bộ chữ. Checkpoint train (`.pdparams`, `.pdopt`, `.states`) nằm ở một repo Hugging Face riêng tư, giữ nguyên đường dẫn cũ. Space tĩnh `thangkt/ViLiteOCR` là bản chép của nhánh `gh-pages`; đổi trang demo thì cập nhật cả hai nơi. App và trang demo dùng bản B (`phase4/vi_lite_ocr.onnx`), chỉ học dữ liệu tự tạo.
- Chủ dự án muốn đầu ra giữ định dạng gốc, có tiêu đề, do mô hình nhận ra. Thử ngày 29/12/2026 trên 18 trang tự dựng (bản nét / giả lập chụp, 60 tiêu đề mỗi loại): PP-DocLayout-S (4,9 MB) nhận 43 / 41, PP-DocLayout-M (22,7 MB) nhận 54 / 50, mỗi loại nhầm 6 và đều là quốc hiệu, tiêu ngữ. Luật hiện tại 60 / 60 nhưng đã được chỉnh trên chính các trang này. Bản S tìm thấy bảng trong cả 4 ảnh có bảng. Chưa đưa vào app; đề xuất là kết hợp bản S với luật, cần khoảng 20 ảnh giấy tờ thật để chấm.

## Verified results

- Các model có sẵn và tín hiệu nghi ngờ: `docs/research/ket-qua-giai-doan-1.md`.
- 400 dòng test, CER scan / giả lập chụp: tiny tiếng Việt 0,54% / 1,78%; bản chỉ dữ liệu tạo 3,95% / 5,65%, sau khi thêm phông dấu chồng 1,24% / 4,62% (bản demo trước 0.3); PP-OCRv5 0,73% / 0,80%. Chi tiết và lưu ý: `docs/research/ket-qua-giai-doan-3.md`.
- Thêm dòng kiểu hoá đơn tự tạo và học từ PP-OCRv5 (bản B, dùng trong demo và app từ 0.3): MC-OCR val 13,05% còn 10,06%, dòng sai số 24,9% còn 16,7%, scan 1,24% còn 0,93%, giả lập chụp 4,62% còn 2,61%. Chi tiết: `docs/research/ket-qua-hoa-don-va-thay.md`. Trọng số ở `data/phase4/kaggle/b.latest.pdparams`, ONNX ở `data/phase4/kaggle/res/b.latest.onnx`.
- Đầu-cuối trên 231 ảnh hoá đơn gốc (chỉ 1.300 dòng có nhãn; so với đoạn khớp nhất nên không so được với CER dòng cắt sẵn): app 0.3 tìm thấy 99,5% dòng, CER 8,27%; trọn bộ PP-OCRv5 99,8%, 7,67%. Theo thước đo chuẩn (IoU 0,5, sót tính sai hết): 90,8% và 17,54%, PP-OCRv5 92,0% và 16,93%; khi công bố phải ghi cả hai cách. Bước tìm dòng không phải chỗ yếu trên hoá đơn. Chi tiết: `docs/research/ket-qua-ca-tam-anh.md`. Kết quả từng ảnh ở `data/phase5/`; `val.*` chỉ để chấm, muốn chỉnh thì dùng `dev.*` (200 ảnh phần train).
- So với 13 model trên ảnh nguyên trang (F1 theo từ, MDPBench / CC-OCR): ViLiteOCR 61,0 / 54,0; PP-OCRv5 65,6 / 65,1; VieSVTR 68,5 / 64,4; PaddleOCR-VL 1.8 87,2 / 66,6; Tesseract 48,3 / 18,9. Các số MDPBench cũ (56,4) thiếu chữ trong bảng ở đáp án, không dùng nữa. Chi tiết: `docs/research/ket-qua-so-sanh-rong.md`.
- **ViLiteDoc** (bộ gọn đọc cả trang, S 56 / M 74 / L 180 MB, có cứu dòng ở `benchmarks/rescue_lines.py`, chưa vào app). SEA-Vision 1.678 trang tiếng Việt, tắt công thức, tổng / bảng: app 62,6 / 0; S 87,6 / 72,8; M 83,9 / 81,8; L 88,8 / 85,9. MDPBench 160 trang có CDM và đọc công thức: đủ 12 model 53,1; S 65,4; M 67,5; L 75,5. Chi tiết: `docs/research/ket-qua-vilitedoc.md`, `docs/research/ket-qua-quy-trinh-12-model.md`.
- Dạy lại model chia vùng S và M bằng 32.000 trang tự tạo (`training/layout/`): bản train tiếp chọn trước theo val tự tạo không đạt ở cỡ S (−2,7); bản trộn 0,5 với trọng số gốc tốt nhất trên cả hai benchmark (S 87,6 / 82,9; M 88,1 / 84,6). Đề xuất dùng bản trộn, phải ghi rõ là đổi sau khi thấy điểm. Trọng số chưa phát hành. Trên 833 bảng của Viet-Table-Markdown (chỉ chấm, không ghi giấy phép), điểm bảng S gốc 21,2, S trộn 80,5, plus-L 67,9; phần mất lớn nhất là sai số hàng, số cột (7,9 điểm) và bảng bị sót (7,3) (`benchmarks/table_errors.py`).
- Dạy lại model dựng bảng SLANet_plus (`training/table/`, chủ yếu FinTabNet.c và VietnameseTableVQA) **không hơn bản gốc nên giữ bản gốc**: bản trộn ngang (điểm bảng SEA-Vision +0,3 [−0,5; 1,2], Viet-Table-Markdown +0,3), bản train tiếp kém (−1,5 và −3,8, hay tách thừa cột) dù tăng mạnh trên bảng cùng nguồn (40,6% lên 74,6%). Hướng còn lại: model chia vùng nhập nhầm các bảng nằm sát nhau.
- INT8 đã thử và loại (CER ảnh chụp tăng hơn gấp đôi, không nhanh hơn): `docs/research/ket-qua-nen-int8.md`.
- Tín hiệu đọc 4 lần với bản tiny: xem 20% dòng bắt 55% (scan) và 37% (giả lập chụp), chưa đạt 60%. Bản B bắt 52% / 28% (bản demo cũ 44% / 22%), tô vàng 38,5% / 72,5% số dòng. Ghép điểm tin cậy, âm tiết, đọc chéo không cải thiện rõ: `docs/research/ket-qua-tin-hieu-nghi-ngo.md`.
- ONNX khớp Paddle, lệch tối đa 4e-5.
- Train trên T4: khoảng 8 GB bộ nhớ, 24 phút mỗi vòng, batch 64.

## Pitfalls

- CDM chấm công thức: mặc định 30 giây và 32 tiến trình làm công thức đúng bị 0 điểm trên máy yếu; dùng 300 giây, 3 tiến trình.
- F1 trên trang tự tạo không đoán được điểm trên trang thật (model chia vùng); cần tập theo dõi thật ngoài benchmark.
- PaddleX 3.8 nối dòng làm mất dấu cách sau chữ có dấu; dùng bản vá trong `benchmarks/pipeline_run.py`. Điểm MDPBench không thấy lỗi này vì bộ chấm bỏ dấu cách, nên phải xem thêm F1 theo từ.
- Phông miễn phí đặt dấu thanh lệch bên dấu mũ, khác Times/Arial (chồng thẳng). Dữ liệu tạo phải có phông từ `training/stacked_fonts.py`, nếu không model nhầm `ề/ễ`, `ố/ỗ`.
- PaddleOCR gộp mọi dòng về 40 bước đọc khi train; phải chạy `training/patch_paddleocr.sh`.
- Paddle 3.3 sinh `linear_v2` mà paddle2onnx không hỗ trợ; dùng `export/export_model.py`.
- `make_lines.py` phải tạo tiến trình bằng `spawn`; `fork` sau khi dùng OpenCV bị treo.
- Dừng train bằng `kill` để sót tiến trình đọc dữ liệu vẫn giữ bộ nhớ GPU.
- Colab thu máy khoảng 13–23 phút sau lần gọi lệnh cuối từ máy nhà, kể cả khi trả phí và notebook đang bận. Lượt train dài nên nộp thành job Kaggle (tự chạy đến hết, không cần giữ kết nối).
- Tải file lớn từ Hugging Face trên máy Kaggle hay đứt; `training/setup_colab.sh` tải nối tiếp, và nên dựng dữ liệu trên máy CPU trước rồi truyền cho job GPU (`DATA=<file tar>`), vì GPU có thể phải xếp hàng lâu.
- Checkpoint `best_accuracy` có thể kém `latest`; so cả hai trên tập theo dõi.

## Pending

- [ ] ViLiteDoc: người dùng chốt dùng bản trộn hay không và có phát hành trọng số không; đo con dấu, biểu đồ và cấp tiêu đề; đưa vào app.
- [ ] Train lại bản chính theo cách của bản B (chưa được duyệt).
- [ ] Giảm lỗi trên ảnh chụp (cũng là cách chính để cờ nghi ngờ có ích trên ảnh chụp).
- [ ] Tập test giấy tờ chụp thật ngoài hoá đơn, có bảng biểu, có nhãn cho mọi dòng.
- [ ] Thử app và đo tốc độ trên điện thoại thật; app chưa có cắt/làm phẳng trang, lưu file, đọc thành tiếng.

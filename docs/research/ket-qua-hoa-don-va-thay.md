# Kết quả: thêm dữ liệu kiểu hoá đơn và học từ PP-OCRv5

Ngày 30/12/2026. Mục tiêu là giảm lỗi trên ảnh hoá đơn chụp thật và lỗi đọc số, không làm kém bản scan. Model vẫn là PP-OCRv6 tiny, 2,5 MB.

## Cách làm

- **Dữ liệu:** 259.978 dòng tự tạo, khoảng 45% là dòng kiểu hoá đơn (`training/receipt_lines.py`): số tiền, mã, ngày giờ, phông máy tính tiền, mực phai, giấy nhàu, ảnh mờ. Không có dòng scan hay hoá đơn thật nào trong dữ liệu train.
- **Bản A:** học tiếp 6 vòng từ bản demo bằng dữ liệu này.
- **Bản B:** như bản A, thêm KL từng bước đọc so với PP-OCRv5 mobile tiếng Việt, trọng số 0,3, chỉ ở dòng thầy đọc đúng hết, khoảng 75% (`training/train_distill.py`).
- **Theo dõi và chọn:** 1.500 dòng MC-OCR phần train, 600 dòng scan của tập val (bản gốc và bản giả lập chụp). Checkpoint "tốt nhất" được chọn trên 1.200 dòng val cũ và 600 dòng MC-OCR phần train khác. Không hoá đơn nào trùng với phần val dùng để chấm cuối.
- Chốt bản B, trọng số cuối, trước khi xem điểm test. Mỗi bản chỉ train một lần.

## Chấm cuối

Tỉ lệ sai ký tự (CER), càng thấp càng tốt. Bản A chỉ để biết thầy giúp được gì.

| Model | MC-OCR val, 1.300 dòng | Dòng có số bị sai số | 400 dòng scan | 400 dòng giả lập chụp |
|---|---:|---:|---:|---:|
| Bản demo cũ | 13,05% | 24,9% | 1,24% | 4,62% |
| Bản A, không thầy | 10,02% | 15,6% | 1,10% | 2,99% |
| **Bản B, có thầy (đã chọn)** | **10,06%** [8,95–11,31] | **16,7%** | **0,93%** [0,74–1,12] | **2,61%** [2,30–2,95] |
| PP-OCRv5 mobile tiếng Việt, 8 MB | 9,49% | 15,7% | 0,73% | 0,80% |
| Tiny gốc | 17,91% | 18,5% | 15,98% | 18,02% |

Chênh lệch theo cặp, khoảng 95% (bootstrap theo dòng, đơn vị điểm phần trăm):

| So sánh | MC-OCR val | Scan | Giả lập chụp |
|---|---:|---:|---:|
| B so với bản demo cũ | −3,37 đến −2,62 | −0,45 đến −0,17 | −2,31 đến −1,72 |
| B so với A (tác dụng của thầy) | −0,17 đến +0,25 | −0,28 đến −0,05 | −0,61 đến −0,15 |
| B so với PP-OCRv5 | +0,19 đến +0,99 | +0,05 đến +0,36 | +1,52 đến +2,09 |

## Nhận xét

- **Dữ liệu hoá đơn là phần giúp nhiều nhất.** Trên hoá đơn thật, bản có thầy và không thầy ngang nhau.
- **Thầy giúp trên văn bản:** ít lỗi hơn ở cả bản scan và ảnh giả lập chụp, mức giảm nhỏ nhưng rõ.
- Mục tiêu CER dưới 10% trên MC-OCR **chưa đạt** (10,06%). Lỗi đọc số giảm từ 24,9% xuống 16,7%; so với bản gốc (18,5%) thì chưa đủ chắc là tốt hơn (khoảng 95%: −4,1 đến +0,5).
- So với PP-OCRv5 vẫn kém ở cả ba bộ, nhưng trên hoá đơn khoảng cách còn khoảng 0,6 điểm thay vì 3,6.
- Bản chính (có dòng scan thật trong dữ liệu train) vẫn tốt nhất trên bản scan (0,54%) nhưng chưa được train lại theo cách này.
- Checkpoint có điểm cao nhất trong lúc train lại kém trọng số cuối ở cả ba bộ theo dõi, nên nên so cả hai.

## Cảnh báo chỗ nghi sai

Đọc lại 4 lần, trên cùng 400 dòng, xem lại 20% số dòng đáng ngờ nhất:

| Model | Scan: bắt được dòng sai | Giả lập chụp | Số dòng bị tô vàng (scan / giả lập chụp) |
|---|---:|---:|---:|
| Bản demo cũ | 44% [38–50] | 22% [21–24] | 53,8% / 76,8% |
| Bản B | 52% [45–59] | 28% [25–30] | 38,5% / 72,5% |

Bản B được dùng trong trang demo và app từ bản 0.3. Vẫn chưa đạt mục tiêu 60%, và trên ảnh chụp còn tô vàng quá nhiều dòng.

Chấm lại: `benchmarks/mcocr.py`, `benchmarks/score_finetuned.py`.

# Kết quả đầu-cuối: tìm dòng rồi đọc chữ trên ảnh nguyên tấm

Ngày 30/12/2026. Các điểm trước đây chấm trên dòng đã cắt sẵn. Ở đây máy nhận ảnh hoá đơn gốc, tự tìm dòng rồi đọc,
bằng đúng mã của trang demo (`web/ocr.js`).

## Cách chấm

- **Ảnh:** 231 ảnh gốc của MC-OCR 2021, ứng với đủ 1.300 dòng val đã dùng trước đây. 13 ảnh bị xoay ngang.
- **Nhãn:** bộ này chỉ khoanh tên cửa hàng, địa chỉ, thời gian và tổng tiền. Các dòng khác trên hoá đơn không có nhãn nên không chấm được.
- **Tìm thấy dòng:** khung máy tìm phủ ít nhất nửa diện tích dòng được khoanh.
- **Sai ký tự (CER):** ghép chữ của các khung nằm trên dòng đó, rồi so nhãn với đoạn khớp nhất. Cách này không phạt chữ thừa ở hai đầu,
  vì khung máy thường lấy cả chữ in cùng hàng mà nhãn không khoanh ("Số GD: … Ngày: …"). Phạt cả phần đó thì mọi hệ thống đều sai khoảng 19–28%.
- Vì cách so này nhẹ hơn, **không so trực tiếp với 10,06%** trên dòng cắt sẵn. Mốc cùng cách so là hàng "khung người khoanh".
- Chạy một lần, không chỉnh gì trên 231 ảnh này.

## Kết quả

| Tìm dòng | Đọc chữ | Tổng dung lượng | Tìm thấy dòng | CER [khoảng 95%] | Dòng có số bị sai số |
|---|---|---:|---:|---:|---:|
| **PP-OCRv6 tiny** | **ViLiteOCR 0.3 (app, demo)** | **4,2 MB** | **99,5%** | **8,27%** [7,31–9,41] | **13,8%** |
| PP-OCRv6 tiny | bản 0.2 | 4,2 MB | 99,5% | 11,53% [10,34–12,92] | 20,9% |
| PP-OCRv6 tiny | tiny gốc | 6,1 MB | 99,5% | 15,89% [14,91–16,93] | 15,9% |
| PP-OCRv5 mobile | PP-OCRv5 tiếng Việt | 12,8 MB | 99,8% | 7,67% [6,90–8,56] | 15,0% |
| Khung người khoanh | ViLiteOCR 0.3 | – | – | 8,96% [7,82–10,43] | 13,1% |
| Khung người khoanh | PP-OCRv5 tiếng Việt | – | – | 8,53% [7,43–9,94] | 14,2% |

Khoảng 95% lấy mẫu lại theo tấm ảnh.

## Theo thước đo quen dùng

Bảng trên dùng cách so tự đặt, nhẹ hơn thông lệ. Bảng này ghép một khung với một dòng khi IoU từ 0,5; dòng không ghép được tính là sai hết,
chữ thừa bị phạt.

| Hệ thống | Recall tìm dòng (IoU 0,5) | Tìm và đọc đúng cả dòng | CER | WER |
|---|---:|---:|---:|---:|
| **ViLiteOCR 0.3** | 90,8% | 40,2% | 17,54% | 37,8% |
| Trọn bộ PP-OCRv5 | 92,0% | 41,2% | 16,93% | 36,5% |
| PP-OCRv6 tiny, bản gốc | 90,8% | 21,6% | 24,77% | 67,4% |

- Cách này lại quá nặng tay ở đây: 114 trong 120 dòng bị ViLiteOCR "trượt" vẫn được khung máy phủ, nhưng khung ngắn hoặc dài hơn vùng người khoanh.
- Sự thật nằm giữa hai bảng. Thứ hạng và khoảng cách giữa các hệ thống giống nhau ở cả hai.
- Không tính được precision và Hmean, vì phần lớn chữ trên hoá đơn không có nhãn.
- Đây không phải điểm chính thức của cuộc thi MC-OCR.

## Nhận xét

- **Bước tìm dòng không phải chỗ yếu** trên các dòng có nhãn: chỉ sót 6 trong 1.300 dòng, và dùng khung máy tìm không kém khung người khoanh
  (chênh −1,92 đến +0,40 điểm). Lỗi còn lại nằm ở bước đọc chữ.
- **So với trọn bộ PP-OCRv5:** sai nhiều hơn 0,6 điểm (khoảng 95%: 0,00 đến 1,24) với dung lượng bằng một phần ba.
- Tìm dòng mất khoảng 0,5 giây mỗi ảnh bằng 1 luồng CPU máy chủ, bộ của PP-OCRv5 mất 1,1 giây.
- 13 ảnh xoay ngang vẫn đọc được (CER 10,21%), nhưng ít ảnh nên khoảng rất rộng (6,91–16,35).

## Chưa biết

- Dòng không có nhãn: tên hàng, đơn giá, chữ nhỏ. Đó thường là phần khó hơn.
- Máy có bịa ra dòng không tồn tại hay xếp sai thứ tự đọc không.
- Giấy tờ khác hoá đơn: công văn, sách, biểu mẫu, bảng.

Chạy lại: `benchmarks/page_read.mjs`, `benchmarks/page_score.py`.

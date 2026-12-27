# Kế hoạch: OCR tiếng Việt trên điện thoại

> **Mục tiêu:** chụp giấy tờ tiếng Việt, đọc ngay trên điện thoại không cần mạng, và chỉ ra chỗ có thể đọc sai.
> Phần model nhắm tới khoảng 6 MB.

Trạng thái: đã duyệt ngày 26/12/2026, giai đoạn 3 đã đạt ngưỡng ngày 27/12/2026 (`docs/research/ket-qua-giai-doan-3.md`). Giai đoạn 1: tín hiệu nghi ngờ đạt ngưỡng trên bản scan (70%), chưa đạt trên ảnh giả lập chụp (53%); chi tiết ở `docs/research/ket-qua-giai-doan-1.md`. Các ngưỡng bên dưới là **mục tiêu đề xuất**, chưa phải kết quả đo.
Sau giai đoạn 1 sẽ chỉnh lại theo số thật.

## Phạm vi

- **Làm:** chữ in tiếng Việt trên giấy tờ, văn bản, thông báo; ảnh chụp bằng điện thoại và bản scan; Android.
- **Chưa làm:** chữ viết tay, dựng lại bảng biểu, chữ Nôm, iPhone.

## Tổng quan

| GĐ | Việc | Kết quả cầm được | Điều kiện đi tiếp |
|---|---|---|---|
| 1 | Tập test và đo mốc | 100 trang nhãn chuẩn, bảng so sánh | Điểm tin cậy báo trước được lỗi |
| 2 | Dữ liệu dòng chữ | Bộ train/val, công cụ tạo ảnh chữ | Đủ mọi chữ có dấu, không trùng tập test |
| 3 | Dạy tiếng Việt cho model tiny | Model đọc đủ dấu | CER kém bản tốt nhất có sẵn không quá 2 điểm |
| 4 | Nén và tăng tốc | Model INT8, bảng đo tốc độ | Nén làm CER tăng không quá 0,5 điểm |
| 5 | Biết tự nghi ngờ | Bộ gắn cờ và biểu đồ | Xem lại 20% số dòng, bắt được ít nhất 80% dòng sai |
| 6 | App Android | File APK chạy offline | Chạy được ở chế độ máy bay |
| 7 | Công bố và CV | GitHub, model, video demo | Người lạ làm theo README chạy được |

**Bản tối thiểu cho CV:** giai đoạn 1–4 và một app đơn giản ở giai đoạn 6. Giai đoạn 5 là phần làm dự án khác biệt.

---

## Giai đoạn 1: Tập test và đo mốc

1. Lấy 50 trang từ tập test `meddiesOCR` không bị lệch nhãn, và ảnh scan thật có nhãn sẵn; giả lập ảnh chụp từ các ảnh này. Chủ dự án không phải chụp ảnh.
2. Chỉ giữ trang có nhãn khớp ảnh; ghi rõ cách lọc vì nhãn chưa được người soát.
3. Chạy các bản có sẵn: Tesseract, PP-OCRv5 mobile tiếng Việt, PP-OCRv6 medium tiếng Việt.
4. Đo CER, lỗi dấu, lỗi chữ số, giây mỗi trang, RAM.
5. Thử điểm tin cậy: xếp dòng từ nghi ngờ nhất đến chắc chắn nhất, xem lỗi có dồn lên đầu không.

**Điều kiện:** xem lại 20% số dòng nghi ngờ nhất phải bắt được ít nhất 60% dòng sai (chọn ngẫu nhiên chỉ được khoảng 20%).
Không đạt thì thử đọc lại nhiều lần với ảnh biến đổi nhẹ; vẫn không đạt thì bỏ giai đoạn 5 và làm OCR nhỏ gọn thuần tuý.

## Giai đoạn 2: Dữ liệu dòng chữ

1. Dùng `ocr_scan_vi_01` (12.003 ảnh). Phải kiểm tra giấy phép vì trang dữ liệu không ghi rõ.
2. Tạo ảnh chữ từ văn bản tiếng Việt: nhiều font, cỡ chữ, số tiền, ngày tháng, chữ in hoa có dấu.
3. Giả lập ảnh chụp: nghiêng, mờ, bóng đổ, giấy cong, nén JPEG.
4. Kiểm tra mỗi chữ có dấu xuất hiện đủ nhiều; loại mọi mẫu trùng tập test.

## Giai đoạn 3: Dạy tiếng Việt cho model tiny

1. Thêm các chữ còn thiếu vào bộ ký tự của PP-OCRv6 tiny, giữ trọng số cũ cho chữ đã có.
2. Chạy thử nhỏ, sau đó train đủ trên GPU.
3. Train bản small làm phương án dự phòng.
4. Thử riêng: chỉ dữ liệu tạo, chỉ dữ liệu thật, và trộn cả hai, để biết cái gì thật sự giúp.

**Điều kiện:** nếu tiny không đạt ngưỡng thì dùng small (khoảng 31 MB), sau đó mới đến PP-OCRv5.

## Giai đoạn 4: Nén và tăng tốc

1. Xuất sang ONNX và kiểm tra kết quả khớp bản gốc.
2. Nén INT8; so từng bước dung lượng, tốc độ, RAM và CER.
3. Đo trên điện thoại thật, không chỉ trên laptop: lần chạy đầu, chạy liên tục, độ nóng máy.

## Giai đoạn 5: Biết tự nghi ngờ

1. Kết hợp điểm tin cậy với luật: âm tiết tiếng Việt hợp lệ, định dạng ngày, số tiền.
2. Chọn ngưỡng trên tập val, chấm **một lần** trên tập test.
3. Vẽ biểu đồ "xem lại bao nhiêu dòng – bắt được bao nhiêu lỗi", so với chọn ngẫu nhiên.

## Giai đoạn 6: App Android

1. Chụp ảnh, tự cắt và làm phẳng trang giấy.
2. Hiện chữ, tô vàng dòng nghi ngờ; chạm vào để xem ảnh gốc và sửa.
3. Sao chép, lưu file, đọc thành tiếng.
4. Kiểm tra app không xin quyền Internet.

## Giai đoạn 7: Công bố và CV

1. README, bảng kết quả, hạn chế, hướng dẫn chạy lại.
2. Đưa model lên Hugging Face, code và APK lên GitHub, **chỉ khi chủ dự án đồng ý**.
3. Quay video demo ngắn và viết dòng CV bằng số đã đo.

---

## Cần chủ dự án làm

- Cho biết đời điện thoại Android dùng để đo.
- Duyệt trước khi công bố bất cứ thứ gì.

## Máy móc

Train trên một GPU Tesla T4 16 GB (Colab): dùng khoảng 8 GB, mỗi vòng khoảng 24 phút.

## Rủi ro chính

| Rủi ro | Cách xử lý |
|---|---|
| Model tiny quá nhỏ cho dấu tiếng Việt | Lùi về bản small |
| Điểm tin cậy không báo được lỗi | Biết ngay ở giai đoạn 1, đổi hướng sớm |
| Tốt trên ảnh tạo, kém trên ảnh thật | Chưa có ảnh chụp thật trong tập test; phải kiểm tra lại ở giai đoạn 6 |
| Có người ra sản phẩm giống vậy | Khác biệt ở số đo công khai và bản siêu nhỏ |

**Mới trong bản 0.3:** app đổi tên thành **ViLiteOCR**; model đọc chữ mới, vẫn 2,5 MB, đọc hoá đơn và số tốt hơn. Trên 1.300 dòng hoá đơn chụp thật, ký tự sai giảm từ 13,05% xuống 10,06%, dòng bị sai số giảm từ 24,9% xuống 16,7%.

App thử nghiệm: chụp hoặc chọn ảnh giấy tờ in tiếng Việt, đọc chữ ngay trên máy, tô vàng dòng có thể đọc sai, sửa rồi sao chép (chữ thường hoặc Markdown).

**Cài:** tải file `.apk` bên dưới bằng điện thoại rồi mở. Android sẽ hỏi cho phép cài từ nguồn này. Cần Android 9 trở lên, chip arm64.

**Riêng tư:** app không có quyền Internet, ảnh được xử lý trên máy.

**Giới hạn**
- Mới chạy thử trên máy ảo, chưa thử trên điện thoại thật.
- Ảnh chụp vẫn đọc kém hơn bản scan: trên hoá đơn chụp thật còn sai khoảng 1 trong 10 ký tự. Không phải dòng sai nào cũng được tô vàng, nên cần xem lại thông tin quan trọng.
- Tiêu đề được đoán bằng luật nên có thể sai.
- Chưa tự cắt trang, chưa lưu file, chưa dựng lại bảng.
- Ký bằng khoá thử nghiệm: nếu máy báo không cài được, hãy gỡ bản cũ rồi cài lại.

Model dựa trên PP-OCRv6 tiny của PaddlePaddle (Apache 2.0).

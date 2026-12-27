**Mới trong bản 0.2:** tiêu đề hiện to, đậm ngay trên màn hình; nhận được cả tiêu đề in đậm cùng cỡ chữ; phần đầu công văn hai cột không còn bị dính thành một đoạn.

App thử nghiệm: chụp hoặc chọn ảnh giấy tờ in tiếng Việt, đọc chữ ngay trên máy, tô vàng dòng có thể đọc sai, sửa rồi sao chép (chữ thường hoặc Markdown).

**Cài:** tải file `.apk` bên dưới bằng điện thoại rồi mở. Android sẽ hỏi cho phép cài từ nguồn này. Cần Android 9 trở lên, chip arm64.

**Riêng tư:** app không có quyền Internet, ảnh được xử lý trên máy.

**Giới hạn**
- Mới chạy thử trên máy ảo, chưa thử trên điện thoại thật.
- Ảnh chụp nghiêng, mờ vẫn đọc kém hơn bản scan. Không phải dòng sai nào cũng được tô vàng, nên cần xem lại thông tin quan trọng.
- Tiêu đề được đoán bằng luật nên có thể sai.
- Chưa tự cắt trang, chưa lưu file, chưa dựng lại bảng.
- Ký bằng khoá thử nghiệm: nếu máy báo không cài được, hãy gỡ bản cũ rồi cài lại.

Model dựa trên PP-OCRv6 tiny của PaddlePaddle (Apache 2.0).

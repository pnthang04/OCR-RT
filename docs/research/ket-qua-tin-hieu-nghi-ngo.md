# Tín hiệu nghi ngờ: ghép nhiều dấu hiệu có tốt hơn không?

Ngày 27/12/2026. Câu hỏi: ghép "đọc 4 lần" với điểm tin cậy và luật âm tiết tiếng Việt có bắt được nhiều dòng sai hơn không?
Trả lời ngắn: **không rõ rệt**. Giữ cách đơn giản là đọc 4 lần.

Cách làm: hồi quy logistic, chọn bộ dấu hiệu bằng kiểm tra chéo trên 600 dòng scan của tập val, rồi chấm trên 400 dòng test.
Nhãn val chưa được soát, nên bỏ 50 dòng (bản chính) mà hai model đọc giống nhau nhưng khác nhãn.

Tỉ lệ dòng sai bắt được khi xem lại 20% số dòng, model chính:

| Dấu hiệu | Val, scan | Val, giả lập chụp | Test, scan | Test, giả lập chụp |
|---|---:|---:|---:|---:|
| Đọc 4 lần | 61% | 37% | 55% [41–67] | 37% [32–41] |
| Điểm tin cậy | 39% | 31% | – | – |
| Đọc 4 lần + điểm tin cậy (được chọn) | 63% | 37% | 55% [40–68] | 38% [34–43] |
| Thêm âm tiết lạ, số lẫn chữ, độ dài | 62% | 35% | – | – |
| Đọc 4 lần + đọc chéo bằng model thứ hai | 64% | 37% | – | – |

- Mục tiêu 60% trên bản scan **chưa đạt** (55%, khoảng 95% là 41–67).
- Trên ảnh giả lập chụp, 44% số dòng có lỗi nên xem 20% số dòng chỉ bắt được tối đa 45%. Muốn tốt hơn phải giảm lỗi đọc.
- Đọc chéo thêm khoảng 3 điểm trên val, nằm trong mức dao động, mà app phải mang thêm 2,5 MB. Không dùng, không chấm trên test.
- Không lọc nhãn val thì mọi con số thấp hơn (đọc 4 lần: 46%), nhưng thứ hạng các cách gần như giữ nguyên.

Chạy lại: `benchmarks/doubt_features.py`, `benchmarks/doubt_fit.py`.

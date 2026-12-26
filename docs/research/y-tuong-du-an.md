# Ý tưởng dự án OCR tiếng Việt có ý nghĩa

Tìm ngày 26/12/2026 trên arXiv (176 bài lấy về), Hugging Face, GitHub và web. Đây là lần quét nhanh:
phần lớn bài chỉ đọc tóm tắt, và điểm số trong các model card là do tác giả tự báo.

## Chọn gì?

**Đề xuất: OCR biết tự nghi ngờ.** Một công cụ OCR tiếng Việt chạy trên laptop không GPU, và chỉ ra
chính xác chỗ nào nó có thể đọc sai.

| # | Ý tưởng | Ý nghĩa | Tận dụng được việc đã làm | Độ khó | Đã có người làm? |
|---|---|---|---|---|---|
| **1** | **OCR biết tự nghi ngờ** | Tránh sai số tiền, ngày, tên mà không ai hay | Nhiều | Vừa | Từng mảnh, chưa thấy ai đo cho tiếng Việt |
| 2 | Bảng xếp hạng OCR tiếng Việt trên CPU | Giúp người khác chọn đúng công cụ | Vừa | Dễ | Có cho ảnh ngoài phố, chưa thấy cho trang tài liệu |
| 3 | Máy đọc giấy tờ offline cho người khiếm thị | Rất rõ | Vừa | Vừa | Có nghiên cứu tiếng Anh |
| 4 | Tìm kiếm báo Việt xưa (1929–1936) | Giữ gìn di sản | Ít | Khó | Mới có 50 trang mẫu |
| 5 | Đổi địa chỉ cũ sang đơn vị hành chính mới | Rất thời sự sau 1/7/2025 | Ít | Dễ–vừa | Có dữ liệu để dựa vào |
| 6 | Sửa và công bố lại dữ liệu bị lệch | Giúp cộng đồng train tốt hơn | Rất nhiều | Vừa | Chưa thấy |

Ý 2 và 6 là hai phần tự nhiên của ý 1, nên chọn ý 1 thì có luôn cả ba.

---

## 1. OCR biết tự nghi ngờ (đề xuất)

### Vấn đề

OCR sai kiểu cũ thì ra chữ vô nghĩa, nhìn là biết. OCR dùng AI sinh chữ thì sai rất **trơn tru**:
`1.500.000` thành `1.800.000`, tên người thành một tên khác nghe vẫn hợp lý. Với hợp đồng, bệnh án hay
hồ sơ hành chính, lỗi không ai phát hiện nguy hiểm hơn lỗi rõ ràng.

### Cách hoạt động

```text
Ảnh trang giấy
   │
   ▼
Bước 1: OCR nhỏ, nhanh, chạy CPU        → đọc mọi dòng, kèm điểm tin cậy
   │
   ▼
Bước 2: Bộ kiểm tra                     → điểm tin cậy + luật tiếng Việt + luật số, ngày
   ├── chắc chắn  → nhận luôn
   └── nghi ngờ   → Bước 3: Vintern đã fine-tune đọc lại đúng dòng đó
                       ├── hai bên khớp → nhận
                       └── vẫn khác nhau → tô vàng, mời người xem
```

Model fine-tune đang train trở thành "người đọc thứ hai" ở bước 3, nên công sức hiện tại vẫn được dùng.
Vintern hiện chỉ học đọc cả trang, nên cần kiểm tra hoặc train thêm khả năng đọc từng dòng.

### Câu hỏi đo được

- Trong các dòng máy bảo "chắc chắn", bao nhiêu phần trăm thực sự đúng?
- Người dùng phải xem lại bao nhiêu phần trăm số dòng để bắt được 95% lỗi?
- So với cho Vintern đọc cả trang, cách này nhanh hơn bao nhiêu và tốn bao nhiêu RAM trên cùng một laptop?
- Điểm nghi ngờ có thật sự tốt hơn việc chọn dòng ngẫu nhiên để xem lại không?

### Vì sao hợp để đưa vào CV

Nó cho thấy cả bốn kỹ năng: fine-tune model, tối ưu chạy CPU, thiết kế đánh giá, làm sản phẩm có demo.
Mẫu câu CV, điền số **sau khi đo**:

> Xây dựng hệ thống OCR tiếng Việt chạy offline trên laptop không GPU: tự phát hiện __% lỗi đọc trong khi
> người dùng chỉ phải xem lại __% số dòng; __ giây/trang; công bố mã nguồn, bộ đánh giá và demo.

### Ai đã làm gần giống

- [HiepOCR](https://huggingface.co/Hiep3215/HiepOCR-models) (lên Hugging Face 25/12/2026): **gần nhất**. OCR tiếng Việt
  offline, có cờ `needs_review` cho dấu đỏ và chữ viết tay, có model đọc lại. Phần card đã đọc không thấy số liệu
  cho biết cờ này bắt được bao nhiêu lỗi. Đó là chỗ để khác biệt.
- [screen2tex](https://arxiv.org/abs/2612.32425): cùng kiến trúc "nhỏ trước, lớn khi cần", nhưng cho công thức toán.
- [Geometric Risk Control](https://arxiv.org/abs/2603.19790): đọc ảnh nhiều lần với biến đổi nhẹ, chỉ nhận kết quả nhất quán.
- [ConfBench](https://arxiv.org/abs/2608.01792): đo xem điểm tin cậy của VLM có đáng tin không; chất lượng chênh nhau nhiều giữa các model.
- [Latent Representation Probes](https://arxiv.org/abs/2511.19806): xác suất đầu ra của VLM thường không phản ánh đúng độ chắc chắn.

### Rủi ro

- Điểm tin cậy có thể không đoán được lỗi. [Một nghiên cứu](https://arxiv.org/abs/2612.14284) thử dùng độ phức tạp bố cục để
  chọn trang cần xử lý kỹ và tín hiệu đó không hiệu quả. Vì vậy phải thử bước 2 trước khi xây phần còn lại.
- Hai model có thể sai giống nhau, khi đó hệ thống sẽ tự tin một cách sai lầm.
- Nhãn của `meddiesOCR` có lỗi, nên cần tự gõ tay một tập test nhỏ để có số đáng tin.
- Vintern dùng giấy phép CC BY-NC: ổn cho CV và nghiên cứu, không bán được.

### Các bước

1. Tự kiểm tra và gõ lại nhãn cho khoảng 100 trang test.
2. Chạy OCR nhỏ trên CPU, xem điểm tin cậy có báo trước được lỗi không. **Nếu không, đổi hướng tại đây.**
3. Thêm luật kiểm tra âm tiết tiếng Việt, số tiền, ngày tháng.
4. Ghép Vintern đã nén làm người đọc thứ hai.
5. Vẽ đường cong "xem lại bao nhiêu dòng – bắt được bao nhiêu lỗi" và làm demo web.

---

## 2. Bảng xếp hạng OCR tiếng Việt trên CPU

Chạy các công cụ phổ biến trên cùng một laptop: CER, lỗi dấu, lỗi số, giây/trang, RAM.

Phát hiện đáng chú ý từ [ViOCR-RK3588-Bench](https://huggingface.co/datasets/dekthedev/ViOCR-RK3588-Bench): bản PP-OCRv5 latin gốc
**thiếu 90/134 chữ có dấu tiếng Việt** trong bộ ký tự và PP-OCRv6 thiếu 88, nên không thể đọc đúng dù chạy nhanh đến đâu.
Phải dùng bản đã train lại cho tiếng Việt. Bảng đó đo trên ảnh ngoài phố và ảnh chụp, chưa phải trang tài liệu.

## 3. Máy đọc giấy tờ offline cho người khiếm thị

Chụp tờ giấy, máy đọc thành tiếng theo đúng thứ tự, nói rõ chỗ nào không chắc, và không gửi ảnh lên mạng.
Ghép được với ý 1. Cần người dùng thật thử thì mới có giá trị. Tham khảo:
[Smol-VL-BLV](https://arxiv.org/abs/2609.28757), một model nhỏ mô tả cảnh vật cho người khiếm thị.

## 4. Tìm kiếm trong báo Việt xưa

Có [50 trang Phong Hóa và Phụ Nữ Tân Văn](https://huggingface.co/datasets/GiangLuu/historical-vietnamese-newspaper-ocr) (1929–1936)
đã được sửa nhãn bằng tay. Khó ở bố cục nhiều cột, chính tả cũ và thiếu dữ liệu train. Hay nhất khi demo:
gõ một từ khoá, hiện ra đúng mẩu báo cũ. Giấy phép CC BY-NC.

## 5. Đổi địa chỉ cũ sang đơn vị hành chính mới

Từ 1/7/2025, cả nước từ 63 còn 34 tỉnh thành và bỏ cấp huyện. Ý tưởng: chụp giấy tờ cũ, đọc địa chỉ, trả về địa chỉ mới.
[ViAdminShift](https://arxiv.org/abs/2611.03171) có bảng chuyển đổi và cho thấy nhiều model ngôn ngữ vẫn trả lời theo tỉnh cũ.
Dễ hiểu, dễ demo, nhưng phần AI mỏng hơn ý 1.

## 6. Sửa và công bố lại dữ liệu bị lệch

16,4% số trang của `meddiesOCR` nằm trong diện nhãn bị lệch trang vì email trong văn bản đã bị thay (chi tiết ở `legacy/vintern/NOTES.md`).
Có thể viết công cụ dò, căn lại nhãn và công bố bản sạch. Câu hỏi đi kèm: lọc nhãn lệch có giúp model tốt hơn không?
[PP-OCRv5](https://arxiv.org/abs/2603.24373) thấy model nhỏ chịu được 20% nhãn sai ngẫu nhiên (chỉ giảm 1,33 điểm),
nhưng nhãn lệch cả đoạn là kiểu sai khác, chưa rõ kết quả có giống không.

---

## Những hướng không nên chọn làm chính

- **Chỉ fine-tune VLM cho OCR tiếng Việt:** đã có [SenOCR-Vi](https://huggingface.co/VietAlphaLabs/SenOCR-Vi) và nhiều bản cộng đồng.
- **Chỉ chuyển Vintern sang CPU:** đã có [demo](https://github.com/ngxson/vintern-realtime-demo) và [bản GGUF](https://huggingface.co/dekthedev/Vintern-1B-v3_5-GGUF).
- **OCR căn cước, biển số, hoá đơn đơn thuần:** quá nhiều dự án sẵn có.
- **OCR chữ Nôm:** đã có [NomNaOCR](https://github.com/ds4v/NomNaOCR), [QVăn-30B](https://arxiv.org/abs/2612.20962) và cần chuyên gia kiểm tra.

## Tài liệu theo chủ đề

**OCR nhỏ, chạy CPU**

- [OCRia-nano-1](https://arxiv.org/abs/2611.38018): 8,1 triệu tham số, chạy CPU, học từ một model 4B.
- [PP-OCRv6](https://arxiv.org/abs/2606.13108): ba cỡ từ 1,5 đến 34,5 triệu tham số.
- [AsterNet](https://huggingface.co/asterxlabs/asternet-vietnamese-ocr): đọc dòng chữ tiếng Việt, 10,65 triệu tham số, tự báo khoảng 60 ms/dòng trên CPU.
- [PP-OCRv6 tiếng Việt](https://huggingface.co/tieubaoca/pp-ocrv6-medium-rec-vietnamese): bản đã train lại với đủ chữ có dấu.

**VLM chuyên OCR**

- [PaddleOCR-VL-1.6](https://arxiv.org/abs/2606.03264), [Typhoon OCR 2](https://arxiv.org/abs/2611.27494) (tiếng Thái, có bản 0,8B), [HunyuanOCR-1.5](https://arxiv.org/abs/2607.04884).

**Tăng tốc VLM**

- [PixelPrune](https://arxiv.org/abs/2604.00886): bỏ vùng ảnh trùng lặp trước khi đưa vào model; chỉ 22–71% số mảnh ảnh là không trùng.
- [FastOCR](https://arxiv.org/abs/2605.17447): mỗi bước chỉ nhìn vào vùng đang đọc.
- [Carry the Fine Print](https://arxiv.org/abs/2611.25506): giảm nửa số token ảnh mà điểm chỉ giảm nhẹ.
- [SPEED-Q](https://arxiv.org/abs/2511.08914): nén InternVL 1B xuống 2–4 bit.

**Đánh giá**

- [MDPBench](https://arxiv.org/abs/2603.28130): 17 ngôn ngữ, có tiếng Việt, có ảnh chụp thật; model mở giảm trung bình 17,8% trên ảnh chụp.
- [semCER](https://arxiv.org/abs/2610.20461): tính lỗi nặng nhẹ khác nhau, có thử tiếng Việt.
- [ClinOCR-Bench](https://arxiv.org/abs/2607.03650): 384 ảnh giấy tờ y tế.

**Dữ liệu tiếng Việt**

- [ocr_scan_vi_01](https://huggingface.co/datasets/ademax/ocr_scan_vi_01): 12.003 ảnh scan kèm chữ.
- [vietnamese-legal-documents](https://huggingface.co/datasets/th1nhng0/vietnamese-legal-documents): văn bản pháp luật, dùng để tạo ảnh giả hoặc làm từ điển.
- [vietnamese-legal-ocr](https://huggingface.co/datasets/niits/vietnamese-legal-ocr): 9.579 ảnh chữ pháp luật tạo tự động.

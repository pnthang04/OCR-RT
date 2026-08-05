# OCR-RT

Khung dịch vụ OCR thời gian thực sử dụng **FastAPI**, **OpenCV** và **Tesseract OCR**.

## Tính năng nền

- API kiểm tra sức khỏe tại `GET /health`.
- OCR một ảnh tại `POST /api/v1/ocr`.
- Tiền xử lý ảnh tách riêng để dễ thay đổi thuật toán.
- Cấu hình qua biến môi trường.
- Test API cơ bản bằng Pytest.
- Dockerfile và Docker Compose để chạy đồng nhất.

## Cấu trúc

```text
app/
├── api/           # HTTP routes
├── core/          # cấu hình ứng dụng
├── schemas/       # request/response models
├── services/      # xử lý ảnh và OCR
└── main.py        # FastAPI entrypoint
tests/             # automated tests
```

## Chạy local

Yêu cầu Python 3.11+ và Tesseract đã được cài trên máy.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Mở tài liệu API tại `http://localhost:8000/docs`.

## Gửi ảnh để OCR

```bash
curl -X POST http://localhost:8000/api/v1/ocr \
  -F "file=@sample.png" \
  -F "language=eng"
```

## Chạy bằng Docker

```bash
docker compose up --build
```

## Kiểm thử

```bash
pytest
```

## Hướng phát triển tiếp theo

- WebSocket/video stream cho OCR thời gian thực.
- Phát hiện vùng chữ trước khi nhận dạng.
- Hỗ trợ EasyOCR/PaddleOCR qua adapter chung.
- Theo dõi độ trễ, confidence và batch processing.

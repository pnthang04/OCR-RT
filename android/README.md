# App Android

Chụp hoặc chọn ảnh giấy tờ, đọc chữ ngay trên máy, tô vàng dòng nên xem lại, sửa và sao chép (chữ thường hoặc Markdown).
App **không có quyền Internet**; ảnh chụp được xoá khỏi bộ nhớ tạm sau khi đọc.

- `Raster.kt`, `Layout.kt`: xử lý ảnh, tìm khung dòng, dựng Markdown. Không phụ thuộc Android, cùng cách tính với `web/ocr.js`.
- `Reader.kt`: chạy model bằng ONNX Runtime.
- `MainActivity.kt`, `PageView.kt`: giao diện.

## Build

GitHub Actions (`.github/workflows/android.yml`) chạy test, build APK arm64 và chạy app trên máy ảo ở chế độ máy bay.
APK nằm trong mục Artifacts của mỗi lần chạy.

Tự build cần JDK 17, Android SDK 35 và Gradle 8.9. Hai file model không nằm trong nhánh `main`, lấy từ nhánh của trang demo:

```bash
git fetch origin gh-pages
for f in det.onnx rec.onnx; do git show origin/gh-pages:models/$f > web/models/$f; done
cd android && gradle testReleaseUnitTest assembleRelease
```

Bản build ký bằng khoá debug, chỉ để tự cài thử.

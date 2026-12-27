# Nén INT8: có đáng dùng không?

Ngày 27/12/2026. Trả lời ngắn: **không**. Model nhỏ đi khoảng 3 lần nhưng sai nhiều hơn rõ rệt trên ảnh chụp và không nhanh hơn.

Đo trên 600 dòng val (nhãn chưa soát nên CER cao hơn tập test), CPU Colab 2 luồng. Hiệu chỉnh bằng 150 dòng scan khác.
Ngưỡng đặt trước: CER tăng không quá 0,5 điểm.

| Model | Cách nén | Dung lượng | CER scan | CER giả lập chụp | ms/dòng (scan) |
|---|---|---:|---:|---:|---:|
| Chính | Không nén | 2,49 MB | 1,02% | 2,20% | 24 |
| | Chỉ MatMul, động | 2,24 MB | 1,03% | 2,23% | 25 |
| | Conv, tĩnh | 1,00 MB | 1,51% | 4,71% | 29 |
| | Conv + MatMul, tĩnh | 0,77 MB | 1,52% | 4,78% | 28 |
| Demo | Không nén | 2,49 MB | 1,63% | 4,82% | 24 |
| | Chỉ MatMul, động | 2,24 MB | 1,66% | 4,86% | 25 |
| | Conv + MatMul, tĩnh | 0,77 MB | 2,96% | 7,70% | 29 |

- Không cách nào nhỏ đi đáng kể mà còn đạt ngưỡng, nên không chấm trên tập test.
- File APK nặng 22,3 MB (khi chưa nén thư viện ONNX Runtime là 43,7 MB); hai model chỉ chiếm 4,3 MB. Nén model chỉ bớt được dưới 2 MB.
- Chưa đo trên chip điện thoại; ARM có thể cho tốc độ khác, nhưng phần CER vẫn không đạt.
- Chưa thử train có mô phỏng nén (QAT).

Cách tăng tốc đang dùng: đọc một lượt cho hiện hết chữ, sau đó mới đọc lại để tìm dòng đáng ngờ. Trên trang mẫu 18 dòng, chữ hiện đủ
sau khoảng 3,3 giây thay vì 7 giây (trình duyệt trên máy tính, một luồng, đo một lần). Tổng thời gian không đổi.

Trên máy ảo Android của GitHub Actions (x86_64, một lần chạy): tìm dòng 1,5 giây, đọc 18 dòng 0,2 giây, đọc lại 0,7 giây. Bước chậm nhất
là tìm dòng, nên đó là chỗ đáng tối ưu tiếp, sau khi có số đo trên điện thoại thật.

Chạy lại: `export/quantize.py`.

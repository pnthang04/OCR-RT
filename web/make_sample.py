"""Tạo trang giấy mẫu (nội dung hư cấu) cho trang demo, giả lập ảnh chụp hơi nghiêng và có bóng."""

import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = "/usr/share/fonts/truetype/liberation/LiberationSerif-"
LINES = [
    ("Bold", 34, "c", "THƯ VIỆN PHƯỜNG HOA SỮA"),
    ("Bold", 40, "c", "THÔNG BÁO"),
    ("Italic", 30, "c", "Về việc tổ chức ngày hội đọc sách năm 2027"),
    ("Regular", 30, "l", ""),
    ("Regular", 30, "l", "Kính gửi: Quý phụ huynh và các em học sinh"),
    ("Regular", 30, "l", "Nhằm khuyến khích thói quen đọc sách, thư viện tổ chức ngày hội"),
    ("Regular", 30, "l", "với chủ đề “Mỗi trang sách, một chân trời mới”."),
    ("Bold", 30, "l", "1. Thời gian và địa điểm"),
    ("Regular", 30, "l", "- Từ 8 giờ 30 đến 16 giờ 45, thứ Bảy, ngày 13 tháng 3 năm 2027;"),
    ("Regular", 30, "l", "- Tại sân thư viện, số 27 đường Hoa Sữa."),
    ("Bold", 30, "l", "2. Kinh phí"),
    ("Regular", 30, "l", "- Mua sách mới: 12.500.000 đồng;"),
    ("Regular", 30, "l", "- Quà tặng cho 150 em nhỏ: 3.750.000 đồng;"),
    ("Regular", 30, "l", "- Tổng cộng: 16.250.000 đồng."),
    ("Bold", 30, "l", "3. Đăng ký tham gia"),
    ("Regular", 30, "l", "Phụ huynh đăng ký tại quầy trước ngày 05/3/2027. Mỗi gia đình"),
    ("Regular", 30, "l", "được mượn tối đa 6 quyển trong vòng 21 ngày."),
    ("Italic", 28, "r", "Ngày 20 tháng 02 năm 2027"),
    ("Bold", 30, "r", "BAN TỔ CHỨC"),
]


def main():
    width, height = 1100, 1400
    page = Image.new("RGB", (width, height), (250, 248, 243))
    draw = ImageDraw.Draw(page)
    y = 90
    for style, size, align, text in LINES:
        font = ImageFont.truetype(f"{FONTS}{style}.ttf", size)
        length = draw.textlength(text, font=font)
        x = {"l": 100, "c": (width - length) / 2, "r": width - 120 - length}[align]
        draw.text((x, y), text, font=font, fill=(35, 35, 40))
        y += int(size * 1.95)
    img = np.array(page)[:, :, ::-1].copy()
    src = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
    dst = np.float32([[70, 60], [1150, 30], [1190, 1450], [30, 1480]])
    desk = np.full((1520, 1230, 3), (74, 92, 112), np.uint8)
    matrix = cv2.getPerspectiveTransform(src, dst)
    mask = cv2.warpPerspective(np.full((height, width), 255, np.uint8), matrix, (1230, 1520))
    photo = np.where(mask[..., None] > 127, cv2.warpPerspective(img, matrix, (1230, 1520)), desk).astype(np.float32)
    light = np.linspace(1.0, 0.72, 1230)[None, :, None] * np.linspace(1.0, 0.88, 1520)[:, None, None]
    photo = cv2.GaussianBlur(photo * light, (0, 0), 0.7) + np.random.default_rng(0).normal(0, 4, photo.shape)
    cv2.imwrite(sys.argv[1], np.clip(photo, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 82])


if __name__ == "__main__":
    main()

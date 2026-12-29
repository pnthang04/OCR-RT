"""Tạo dòng chữ kiểu hoá đơn: nhiều số tiền, mã, ngày giờ, phông máy in nhiệt, mực phai và ảnh chụp mờ.

Toàn bộ mẫu câu do dự án tự viết, không lấy từ bộ dữ liệu hoá đơn nào. Khoảng cách cột được vẽ rộng, nhãn chỉ giữ một dấu cách.
"""

import unicodedata

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SHOPS = """Siêu thị|Cửa hàng tiện lợi|Nhà hàng|Quán cà phê|Tiệm bánh|Nhà thuốc|Cửa hàng|Hiệu sách|Tạp hoá|Quán ăn|Trà sữa
Cửa hàng xăng dầu|Công ty TNHH|Công ty cổ phần|Chi nhánh|Đại lý""".replace("\n", "|").split("|")
NAMES = """Hoa Sữa|Bình Minh|Phương Nam|Thành Đạt|An Khang|Hồng Phúc|Đại Phát|Minh Châu|Quê Hương|Sông Xanh|Hải Đăng|Tân Lộc
Ngọc Ánh|Phú Quý|Bảo Ngọc|Thuỷ Tiên|Trường Thịnh|Gia Bảo|Mỹ Hạnh|Đức Trí|Nhật Lệ|Kỳ Lân|Vĩnh Hưng|Cẩm Tú""".replace(
    "\n", "|"
).split("|")
GOODS = """Sữa tươi không đường|Sữa chua có đường|Bánh mì thịt|Cà phê sữa đá|Trà đào cam sả|Nước suối|Nước ngọt lon|Mì gói tôm chua cay
Dầu ăn|Nước mắm|Đường trắng|Bột giặt|Nước rửa chén|Kem đánh răng|Khăn giấy|Gạo thơm|Trứng gà|Thịt heo xay|Ức gà phi lê|Cá hồi cắt lát
Rau muống|Cải thảo|Cà chua|Khoai tây|Hành lá|Chuối già|Cam sành|Dưa hấu|Xoài cát|Bưởi da xanh|Phở bò tái|Bún chả|Cơm tấm sườn|Gỏi cuốn
Lẩu thái hải sản|Bia lon|Dầu gội|Sữa tắm|Bàn chải|Vở kẻ ngang|Bút bi xanh|Pin tiểu|Túi ni lông|Bánh quy bơ|Kẹo dẻo trái cây|Xúc xích
Đậu hũ non|Tương ớt|Hạt nêm|Giấy vệ sinh|Bột ngọt|Phô mai|Bơ lạt|Thuốc ho|Khẩu trang|Trà sữa trân châu|Sinh tố bơ|Nước ép ổi""".replace(
    "\n", "|"
).split("|")
STREETS = """Nguyễn Trãi|Lê Lợi|Trần Hưng Đạo|Hai Bà Trưng|Lý Thường Kiệt|Điện Biên Phủ|Quang Trung|Phan Chu Trinh|Võ Thị Sáu|Hùng Vương
Nguyễn Huệ|Bà Triệu|Đinh Tiên Hoàng|Ngô Quyền|Tôn Đức Thắng|Cách Mạng Tháng Tám|Phạm Văn Đồng|Xô Viết Nghệ Tĩnh""".replace(
    "\n", "|"
).split("|")
PLACES = """TP. Hồ Chí Minh|TP.HCM|Hà Nội|Đà Nẵng|Cần Thơ|Hải Phòng|TP. Huế|Đồng Nai|Bình Dương|Quảng Ninh|Nghệ An|Khánh Hoà|Lâm Đồng
Bắc Ninh|Thanh Hoá|An Giang""".replace("\n", "|").split("|")
UNITS = "|kg|g|ml|l|lon|chai|gói|hộp|cái|ly|phần|tô|túi|bịch|quyển|EA|PCS".split("|")
TOTALS = """Tổng cộng|Tổng tiền|Tổng tiền hàng|Thành tiền|Tiền mặt|Tiền thừa|Tiền thối lại|Tiền khách đưa|Khách trả|Phải thanh toán
Tổng thanh toán|Giảm giá|Chiết khấu|Tiền thuế|Phí dịch vụ|Tạm tính|Tổng số tiền thanh toán|Tổng tiền đã giảm|Còn lại|T.Tiền|T.Cộng""".replace(
    "\n", "|"
).split("|")
TITLES = """HOÁ ĐƠN BÁN HÀNG|HÓA ĐƠN BÁN LẺ|PHIẾU THANH TOÁN|HÓA ĐƠN THANH TOÁN|PHIẾU TÍNH TIỀN|PHIẾU TẠM TÍNH|HOÁ ĐƠN GTGT|BIÊN LAI THU TIỀN
Cảm ơn quý khách|Xin cảm ơn, hẹn gặp lại quý khách!|Cảm ơn Quý khách và hẹn gặp lại|Giá đã bao gồm thuế GTGT|Hàng mua rồi miễn đổi trả
Quý khách vui lòng kiểm tra lại hoá đơn|Hoá đơn chỉ xuất trong ngày|Mặt hàng|Tên hàng|Đơn giá|Số lượng|Thành tiền|Liên 2: Giao khách hàng
Đổi hàng trong vòng 7 ngày kèm hoá đơn|Khách lẻ|Bản in lại""".replace("\n", "|").split("|")


def digits_of(rng, count, zero=0.3):
    """Dãy số có nhiều số 0, vì số 0 dễ bị đọc thành chữ o."""
    return "".join("0" if rng.random() < zero else str(rng.randint(0, 9)) for _ in range(count))


def money(rng, sep=None):
    sep = sep or rng.choice([",", ",", ".", "."])
    value = rng.choice([rng.randint(1, 999), rng.randint(10, 9999), rng.randint(100, 99999)])
    value = value * 1000 if rng.random() < 0.7 else value * 1000 + rng.choice([500, 200, 900, rng.randint(1, 999)])
    text = f"{value:,}".replace(",", sep)
    if rng.random() < 0.08:
        text = text.replace(sep, "")
    if rng.random() < 0.06:
        text += rng.choice([".00", ",00"]) if sep == "," else ",00"
    return text


def amount(rng):
    return (
        ("-" if rng.random() < 0.07 else "")
        + money(rng)
        + rng.choice([""] * 6 + ["đ", " đ", " VNĐ", " VND", "Đ", " d"])
    )


def moment(rng):
    day, month, year = rng.randint(1, 31), rng.randint(1, 12), rng.randint(2015, 2030)
    sep = rng.choice(["/", "/", "/", "-", "."])
    date = rng.choice([f"{day:02d}{sep}{month:02d}{sep}{year}", f"{day:02d}{sep}{month:02d}{sep}{year % 100:02d}"])
    if rng.random() < 0.12:
        date = f"{year}-{month:02d}-{day:02d}"
    hour, minute, second = rng.randint(0, 23), rng.randint(0, 59), rng.randint(0, 59)
    time = rng.choice([f"{hour:02d}:{minute:02d}", f"{hour:02d}:{minute:02d}:{second:02d}", f"{hour}h{minute:02d}"])
    if rng.random() < 0.15:
        time = f"{hour % 12 or 12:02d}:{minute:02d} {'PM' if hour > 11 else 'AM'}"
    return date, time


def code(rng):
    letters = "".join(rng.choice("ABCDEFGHIKLMNOPQRSTUVX") for _ in range(rng.randint(1, 4)))
    number = digits_of(rng, rng.randint(3, 13), rng.choice([0.1, 0.4, 0.6]))
    return rng.choice(
        [number, number, f"{letters}{number}", f"{letters}-{number}", f"{number[:4]}-{number}", f"#{number}"]
    )


def quantity(rng):
    return rng.choice(
        [
            str(rng.randint(1, 20)),
            str(rng.randint(1, 9)),
            f"{rng.randint(0, 9)}.{rng.randint(0, 999):03d}",
            f"{rng.randint(1, 9)}.00",
        ]
    )


def goods(rng):
    name = rng.choice(GOODS)
    if rng.random() < 0.35:
        name += f" {rng.randint(1, 990)}{rng.choice(['g', 'ml', 'kg', 'G', 'ML', 'L', ' gói'])}"
    if rng.random() < 0.1:
        name += f" ({rng.choice(['size L', 'size M', 'ít đá', 'nóng', 'x2', 'khuyến mãi', 'KM'])})"
    return name


def receipt_line(rng):
    """Trả về chữ để vẽ (có khoảng cách cột) và nhãn."""
    kind = rng.random()
    gap = " " * rng.choice([1, 1, 2, 3, 4, 6, 9])
    date, time = moment(rng)
    if kind < 0.2:
        text = f"{rng.choice(TOTALS)}{rng.choice([':', ':', ' :', ''])}{gap}{amount(rng)}"
    elif kind < 0.42:
        qty, price, total = quantity(rng), money(rng), amount(rng)
        unit = rng.choice(UNITS)
        text = rng.choice(
            [
                f"{goods(rng)}{gap}{total}",
                f"{qty}{gap}{price}{gap}{total}",
                f"{qty} x {price}{gap}{total}",
                f"{rng.randint(1, 30)}. {goods(rng)}",
                f"{goods(rng)}{gap}{qty} {unit}",
                f"{price}{gap}{qty}{gap}{total}",
                f"{goods(rng)}{gap}{qty}{gap}{price}{gap}{total}",
                goods(rng),
            ]
        )
    elif kind < 0.54:
        text = rng.choice(
            [
                amount(rng),
                money(rng),
                quantity(rng),
                code(rng),
                f"{rng.randint(1, 100)}%",
                f"{date}{gap}{time}",
                date,
                time,
            ]
        )
    elif kind < 0.66:
        text = rng.choice(
            [
                f"Ngày: {date}{gap}{time}",
                f"Ngày {date}",
                f"Giờ vào: {time}{gap}Giờ ra: {moment(rng)[1]}",
                f"Thời gian: {time} {date}",
                f"Ngày bán: {date} {time}",
                f"In lúc: {time} {date}",
                f"{date} {time}",
                f"Ngày in: {date}{gap}Giờ: {time}",
            ]
        )
    elif kind < 0.78:
        label = rng.choice(
            [
                "Số HĐ",
                "Số hoá đơn",
                "Mã HĐ",
                "HĐ số",
                "Số phiếu",
                "Mã số thuế",
                "MST",
                "Quầy",
                "Số GD",
                "Mã KH",
                "Bill",
                "Số CT",
                "Mã thẻ",
                "STT",
            ]
        )
        text = f"{label}{rng.choice([':', ': ', ' : ', ' '])}{code(rng)}"
        if rng.random() < 0.25:
            text += f"{gap}{rng.choice(['Bàn', 'Quầy', 'Ca', 'POS'])}: {rng.randint(0, 99):02d}"
    elif kind < 0.86:
        phone = rng.choice(
            [
                f"0{digits_of(rng, 9, 0.15)}",
                f"1900 {digits_of(rng, 4)}",
                f"1800{digits_of(rng, 4)}",
                f"(028) {digits_of(rng, 4)} {digits_of(rng, 4)}",
                f"0{digits_of(rng, 3)}.{digits_of(rng, 3)}.{digits_of(rng, 3)}",
            ]
        )
        text = f"{rng.choice(['ĐT', 'Điện thoại', 'Tel', 'Hotline', 'SĐT', 'Đường dây nóng', 'Phone'])}: {phone}"
    elif kind < 0.93:
        text = rng.choice(
            [
                f"{rng.randint(1, 999)}{rng.choice(['', 'A', 'B', '/' + str(rng.randint(1, 99))])} {rng.choice(['', 'Đường ', 'đường '])}{rng.choice(STREETS)}, {rng.choice(['P.', 'Phường ', 'Q.', 'Quận '])}{rng.randint(1, 25)}, {rng.choice(PLACES)}",
                f"ĐC: {rng.randint(1, 999)} {rng.choice(STREETS)}, {rng.choice(PLACES)}",
                f"{rng.choice(SHOPS)} {rng.choice(NAMES)}",
                f"{rng.choice(SHOPS)} {rng.choice(NAMES)} {rng.choice(PLACES)}",
                f"{rng.choice(['Thu ngân', 'Nhân viên', 'NVBH', 'Khách hàng', 'Phục vụ'])}: {rng.choice(NAMES)}",
            ]
        )
    else:
        text = rng.choice(TITLES)
    if rng.random() < 0.18:
        text = text.upper()
    if rng.random() < 0.15:
        text = (
            "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
            .replace("đ", "d")
            .replace("Đ", "D")
        )
    if rng.random() < 0.05:
        text = f"{'*' * rng.randint(1, 3)}{text}{'*' * rng.randint(0, 3)}"
    text = unicodedata.normalize("NFC", text).strip()
    return text, " ".join(text.split())


def contrast(img):
    """Độ chênh sáng giữa nét chữ và nền ngay cạnh nó, sau khi làm mịn nhiễu."""
    gray = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), max(0.6, img.shape[0] / 40)).astype(
        np.float32
    )
    local = np.abs(gray - cv2.blur(gray, (img.shape[0] | 1, img.shape[0] | 1)))
    return float(np.percentile(local, 95))


def thermal(mask, rng, np_rng):
    """Làm mặt nạ mực (0–1) giống máy in nhiệt hoặc máy in kim: chấm rời, sọc mất mực, chỗ đậm chỗ nhạt."""
    h, w = mask.shape
    if rng.random() < 0.3:
        kernel = np.ones((2, rng.choice([1, 2])), np.uint8)
        mask = cv2.dilate(mask, kernel) if rng.random() < 0.6 else cv2.erode(mask, kernel)
    if rng.random() < 0.3:
        step = rng.randint(3, 5)
        grid = np.ones((h, w), np.float32)
        grid[::step] = grid[:, ::step] = rng.uniform(0.15, 0.6)
        mask = mask * grid
    if rng.random() < 0.35:
        rows = np_rng.random(h) < rng.uniform(0.03, 0.15)
        mask = mask * np.where(rows, rng.uniform(0.1, 0.6), 1).astype(np.float32)[:, None]
    if rng.random() < 0.6:
        coarse = np_rng.uniform(rng.uniform(0.25, 0.9), 1, (2, max(2, w // (2 * h)))).astype(np.float32)
        mask = mask * cv2.resize(coarse, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    if rng.random() < 0.3:
        mask = mask * (np_rng.random((h, w)) > rng.uniform(0.02, 0.2))
    return mask.astype(np.float32)


def render_receipt(text, font_path, rng, np_rng, neighbour=""):
    """Vẽ một dòng hoá đơn lên giấy; `neighbour` là chữ của dòng trên hoặc dưới lọt vào mép ảnh."""
    size = rng.randint(24, 44)
    font = ImageFont.truetype(font_path, size)
    left, top, right, bottom = font.getbbox(text)
    pad_x, pad_top, pad_bottom = (rng.randint(1, size // 2), rng.randint(1, size // 3), rng.randint(1, size // 3))
    width, height = right - left + 2 * pad_x, bottom - top + pad_top + pad_bottom
    canvas = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(canvas)
    draw.text((pad_x - left, pad_top - top), text, font=font, fill=255)
    if neighbour and rng.random() < 0.3:
        shift = rng.randint(2, 5)
        if rng.random() < 0.5:
            y = height - max(1, pad_bottom - shift + 2) - font.getbbox(neighbour)[1]
        else:
            y = max(1, pad_top - shift + 1) - font.getbbox(neighbour)[3]
        draw.text((pad_x - left - rng.randint(0, size), y), neighbour, font=font, fill=255)
    mask = thermal(np.asarray(canvas, np.float32) / 255, rng, np_rng)
    paper = np.array([rng.randint(160, 255)] * 3, np.float32) + np_rng.uniform(-22, 4, 3)
    ink = np.array([rng.randint(10, 100)] * 3, np.float32) + np_rng.uniform(-10, 25, 3)
    if rng.random() < 0.03:
        paper, ink = ink, paper
    img = paper + (ink - paper) * mask[:, :, None]
    if rng.random() < 0.35:  # giấy nhàu: vài vệt sáng tối chéo
        xs, ys = np.meshgrid(np.arange(width), np.arange(height))
        for _ in range(rng.randint(1, 3)):
            distance = np.abs(xs + rng.uniform(-2, 2) * ys - rng.uniform(0, width))
            img += (rng.choice([-1, 1]) * rng.uniform(10, 45) * np.exp(-distance / rng.uniform(2, 14)))[:, :, None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    stretch_x, stretch_y = (rng.uniform(0.65, 1.35), rng.uniform(0.9, 1.6) if rng.random() < 0.5 else 1)
    return cv2.resize(
        img, (max(16, int(width * stretch_x)), max(16, int(height * stretch_y))), interpolation=cv2.INTER_AREA
    )

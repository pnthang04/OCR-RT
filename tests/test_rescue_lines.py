from rescue_lines import lost_lines, rescue

TEXT = ["Tiêu đề báo cáo", "Đoạn văn đầu", "Doanh thu", "1.200", "Đoạn văn cuối"]
LINES = [[0, 0, 200, 20], [0, 40, 200, 60], [0, 80, 90, 100], [120, 80, 200, 100], [0, 120, 200, 140]]


def test_lines_outside_every_block_return_in_reading_order():
    boxes = [["text", 0.9, [0, 0, 200, 62]], ["text", 0.9, [0, 118, 200, 142]]]
    blocks = [["text", boxes[0][2], "Tiêu đề báo cáo Đoạn văn đầu"], ["text", boxes[1][2], "Đoạn văn cuối"]]
    md, n = rescue("Tiêu đề báo cáo Đoạn văn đầu\n\nĐoạn văn cuối", TEXT, LINES, boxes, blocks)
    assert n == 2
    assert md == "Tiêu đề báo cáo Đoạn văn đầu\n\nDoanh thu 1.200\n\nĐoạn văn cuối"


def test_page_taken_as_one_picture_keeps_its_text():
    boxes = [["image", 0.6, [0, 0, 210, 150]]]
    md, n = rescue("", TEXT, LINES, boxes, [["image", boxes[0][2], ""]])
    assert n == 5
    assert md.split() == " ".join(TEXT).split()


def test_text_inside_a_small_picture_or_a_known_block_is_left_alone():
    boxes = [["text", 0.9, [0, 0, 200, 62]], ["image", 0.9, [0, 78, 200, 102]], ["footer", 0.9, [0, 118, 200, 142]]]
    assert lost_lines(TEXT, LINES, boxes) == []
    assert rescue("giữ nguyên", TEXT, LINES, boxes, []) == ("giữ nguyên", 0)

"""
Signature "move names" for each boss archetype -- satirical phrases already
popularised and circulating among Vietnamese citizens/netizens describing
that exact kind of everyday behaviour (traffic-stop shakedowns, red-tape
stalling, post takedowns, land grabs, ...). Every time a boss moves, one of
its own move names gets called out, like a fighting-game special-move
callout, except the "special move" is bureaucracy.
"""
import random

MOVE_NAMES = {
    "police": [
        "Vẫy Xe Ăn Vạ", "Phạt Nguội Thần Tốc", "Thổi Còi Bất Ngờ",
        "Núp Lùm Đại Pháp", "Giấy Tờ Chưa Đủ Combo", "Đưa Cà Phê Lẹ",
    ],
    "official": [
        "Một Cửa Nhiều Khoá", "Ngâm Hồ Sơ Trường Kỳ", "Con Dấu Đỏ Chí Mạng",
        "Bổ Sung Giấy Tờ Vô Tận", "Quy Hoạch Treo Vĩnh Cửu", "Tuần Sau Quay Lại",
    ],
    "censor": [
        "Bay Màu Thần Tốc", "Report Hội Đồng", "Khoá Mõm Tự Động",
        "Vi Phạm Tiêu Chuẩn Cộng Đồng", "Xoá Bài Không Báo Trước",
    ],
    "landlord": [
        "Sang Tên Đổi Chủ", "Sổ Đỏ Bay Màu", "Giải Toả Thần Tốc",
        "Đền Bù Giá Bèo", "Cắm Cọc Chiếm Đất", "Kiện Cũng Thua",
    ],
    "tollbooth": [
        "Thu Phí Vô Tội Vạ", "Đặt Trạm Nhầm Chỗ", "Barie Hạ Thần Tốc",
        "Đường Tránh Vẫn Phải Trả", "Phí Chồng Phí",
    ],
    "propaganda_bot": [
        "Định Hướng Dư Luận", "Auto Report Trái Chiều", "Copy Paste Đồng Loạt",
        "Spam Bình Luận Yêu Nước", "Tường Lửa Ý Kiến", "Xử Lý Êm Đẹp",
    ],
    "scammer": [
        "Đóng Tiền Thành Tỷ Phú", "Đa Cấp Biến Hình", "Cam Kết Lãi Khủng",
        "Bánh Vẽ 4.0", "Rút Tiền Là Mất Nick",
    ],
    "hospital_broker": [
        "Xếp Hàng Là Thua", "Phong Bì Thông Quan", "Khám Nhanh Giá Chát",
        "Chen Ngang Trắng Trợn", "Cò Mồi Thần Tốc",
    ],
    "generic": [
        "Đúng Quy Trình", "Cứ Từ Từ Đã", "Thiếu Một Chữ Ký",
        "Chờ Ý Kiến Cấp Trên", "Hẹn Tuần Sau Quay Lại", "Linh Động Là Chính",
    ],
    "final_boss": [
        "Ván Cờ Định Mệnh", "Toàn Cục Đã An Bài", "Không Ai Thoát Được Hệ Thống",
        "Luật Chơi Do Ta Đặt", "Cả Hệ Thống Đứng Sau Tao",
    ],
}

CAPTURE_SUFFIXES = ["", " (Combo!)", " - Ăn Trọn!", " - Dính Chưởng!"]


def get_move_name(kind, capture=False, rng=None):
    rng = rng or random
    pool = MOVE_NAMES.get(kind, MOVE_NAMES["generic"])
    name = rng.choice(pool)
    if capture:
        name += rng.choice(CAPTURE_SUFFIXES[1:])
    return name

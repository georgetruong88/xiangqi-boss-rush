"""
Boss-rush opponent roster: loads curated archetypes, procedurally generated
filler bosses, and (optionally) real entries imported from the player's own
Facebook data export via fb_import/parse_export.py.
"""
import json
import os
import random
import sys


def _bundled_data_dir():
    """Read-only data shipped inside the app (bundled by PyInstaller when frozen)."""
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, "data")
    return os.path.join(os.path.dirname(__file__), "data")


def _user_data_dir():
    """Writable location for data that changes after install (Facebook imports)."""
    path = os.path.join(os.path.expanduser("~"), ".xiangqi-boss-rush")
    os.makedirs(path, exist_ok=True)
    return path


DATA_DIR = _bundled_data_dir()
BASE_FILE = os.path.join(DATA_DIR, "opponents_base.json")
FB_FILE = os.path.join(_user_data_dir(), "opponents_fb.json")

TITLE_POOL = [
    "Kẻ Hạch Sách", "Tay Sách Nhiễu", "Chuyên Gia Vòi Vĩnh", "Ông Trùm Thủ Tục",
    "Bà Hoàng Xếp Hàng", "Kẻ Đẻ Ra Quy Định", "Tay Chăn Dắt Dư Luận",
    "Người Gác Cổng Vô Lý", "Chuyên Viên Làm Khó", "Nhà Vô Địch Trì Hoãn",
]
COMPLAINT_POOL = [
    "Thiếu một chữ ký, mai quay lại nhé.",
    "Quy định mới ban hành sáng nay, chưa ai kịp đọc.",
    "Muốn nhanh thì biết luật rồi đấy.",
    "Anh chỉ làm đúng quy trình thôi, đừng trách anh.",
    "Hồ sơ hợp lệ nhưng thiếu tí \"thủ tục đầu tiên\".",
    "Ký xong nhớ ghé quán anh giới thiệu uống nước nhé.",
    "Cái này phải xin ý kiến cấp trên, chờ thêm vài tuần.",
    "Luật thì có nhưng \"linh động\" thì tuỳ người.",
]
NAME_PREFIX = ["Chú", "Bác", "Anh", "Chị", "Ông", "Bà", "Cán Bộ", "Đồng Chí"]
# subject -> (display text, avatar kind used to draw the caricature portrait)
NAME_SUBJECTS = [
    ("Hải Quan", "official"), ("Thuế Vụ", "official"), ("Địa Chính", "landlord"),
    ("Quản Lý Thị Trường", "official"), ("Trật Tự Đô Thị", "police"),
    ("Văn Phòng Đăng Ký Đất", "landlord"), ("Phòng Công Chứng", "official"),
    ("Ban Quản Lý Chợ", "scammer"), ("Đội Trật Tự Phường", "police"),
    ("Sở Xây Dựng", "official"), ("Phòng Tài Nguyên", "landlord"),
    ("Chi Cục Thuế", "official"),
]


def _load_json(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_base_opponents():
    return _load_json(BASE_FILE)


def load_fb_opponents():
    """Entries generated from the player's real Facebook data export, if any
    have been imported via fb_import/parse_export.py."""
    return _load_json(FB_FILE)


def generate_filler(count, rng):
    filler = []
    for i in range(count):
        subject, avatar = rng.choice(NAME_SUBJECTS)
        name = f"{rng.choice(NAME_PREFIX)} {subject}"
        title = rng.choice(TITLE_POOL)
        quote = rng.choice(COMPLAINT_POOL)
        filler.append({
            "id": f"filler_{i:04d}",
            "name": name,
            "title": title,
            "quote": quote,
            "tier": None,  # assigned by build_campaign
            "avatar": avatar,
        })
    return filler


def _tier_to_difficulty(tier):
    """Map a 1-10 tier to (ai search depth, blunder-randomness).
    Depth is capped at 3 for all but the final boss (tier 10) -- depth 4
    takes several seconds per move in pure Python and is reserved for the
    one dramatic final showdown."""
    tier = max(1, min(10, tier))
    if tier >= 10:
        depth = 4
    elif tier >= 7:
        depth = 3
    elif tier >= 4:
        depth = 2
    else:
        depth = 1
    randomness = max(0.0, 0.55 - tier * 0.05)     # weaker bosses blunder more
    return depth, round(randomness, 2)


def build_campaign(total=200, seed=None):
    """Returns an ordered list of boss dicts (name/title/quote/tier/ai_depth/
    randomness) representing the full boss-rush run, escalating in difficulty."""
    rng = random.Random(seed)

    curated = load_base_opponents()
    fb = load_fb_opponents()

    final_boss = next((o for o in curated if o["tier"] >= 10), None)
    curated = [o for o in curated if o is not final_boss]

    # Real Facebook-derived opponents get slotted into the mid/late game,
    # since they represent the player's actual accumulated grievances.
    for entry in fb:
        entry.setdefault("tier", rng.randint(3, 8))
        entry.setdefault("avatar", "generic")

    needed_filler = max(0, total - len(curated) - len(fb) - (1 if final_boss else 0))
    filler = generate_filler(needed_filler, rng)

    pool = curated + fb + filler
    rng.shuffle(pool)

    # Assign an ascending tier ramp across the run for anything without one.
    n = len(pool)
    for i, entry in enumerate(pool):
        if entry.get("tier") is None:
            entry["tier"] = 1 + int((i / max(1, n - 1)) * 8)  # 1..9

    pool.sort(key=lambda o: (o["tier"], rng.random()))

    if final_boss:
        pool.append(final_boss)

    for entry in pool:
        depth, randomness = _tier_to_difficulty(entry["tier"])
        entry["ai_depth"] = depth
        entry["randomness"] = randomness

    return pool

#!/usr/bin/env python3
"""
Parse a Facebook "Download Your Information" data export (JSON format,
official Meta self-export feature -- NOT scraping, NOT the Graph API) and
turn your own posts into boss-rush opponents for the Xiangqi game.

Usage:
    python3 fb_import/parse_export.py /path/to/facebook_export
    python3 fb_import/parse_export.py /path/to/some_posts_file.json

Re-run this any time you re-export your data; new posts are appended to
~/.xiangqi-boss-rush/opponents_fb.json (deduplicated), existing entries are
kept -- this is the same file the packaged game reads its Facebook-derived
opponents from, so it works whether you're running from source or from the
built executable.

How to get the export: Facebook -> Settings -> "Your Facebook Information"
-> "Download Your Information" -> format: JSON -> select at least "Posts".
"""
import json
import os
import re
import sys
import hashlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from opponents import FB_FILE as OUT_FILE  # noqa: E402

MIN_LEN = 15  # ignore trivial/empty posts ("", "ok", single emoji, etc.)

#  keyword -> (archetype display name, caricature avatar kind)
RANT_KEYWORDS = {
    "công an": ("Bóng Ma Áo Vàng", "police"),
    "csgt": ("Bóng Ma Áo Vàng", "police"),
    "phường": ("Cường Hào Cấp Phường", "official"),
    "quy hoạch": ("Kẻ Vẽ Bản Đồ Treo", "official"),
    "bot": ("Ma Trạm Thu Phí", "tollbooth"),
    "giá xăng": ("Quỷ Tăng Giá", "scammer"),
    "grab": ("Quỷ Tăng Giá", "scammer"),
    "kiểm duyệt": ("Tay Xoá Bài Vô Hình", "censor"),
    "report": ("Tay Xoá Bài Vô Hình", "censor"),
    "đất": ("Cường Hào Đất Đai", "landlord"),
    "thuế": ("Chuyên Viên Vòi Vĩnh", "official"),
}


def fix_mojibake(text):
    """Facebook's JSON export escapes UTF-8 bytes as if they were Latin-1
    code points. This undoes that well-known mangling."""
    try:
        return text.encode("latin1").decode("utf8")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return text


def find_json_files(path):
    if os.path.isfile(path) and path.endswith(".json"):
        return [path]
    hits = []
    for root, _dirs, files in os.walk(path):
        for fn in files:
            if fn.endswith(".json") and ("post" in fn.lower() or "comment" in fn.lower()):
                hits.append(os.path.join(root, fn))
    return hits


def extract_texts(obj):
    """Walk a parsed FB export JSON structure and yield raw post/comment text."""
    if isinstance(obj, dict):
        if "post" in obj and isinstance(obj["post"], str):
            yield obj["post"]
        if "comment" in obj and isinstance(obj.get("comment"), dict):
            txt = obj["comment"].get("comment")
            if isinstance(txt, str):
                yield txt
        for v in obj.values():
            yield from extract_texts(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from extract_texts(item)


def classify(text):
    lower = text.lower()
    for kw, (name, avatar) in RANT_KEYWORDS.items():
        if kw in lower:
            return name, avatar
    return "Nỗi Bức Xúc Từ Newsfeed", "generic"


def tier_for(text):
    score = min(len(text), 300) / 300.0
    score += text.count("!") * 0.05
    score += sum(1 for ch in text if ch.isupper()) / max(len(text), 1)
    tier = 3 + round(score * 6)
    return max(1, min(9, tier))


def make_quote(text):
    text = " ".join(text.split())
    if len(text) <= 140:
        return text
    return text[:137].rsplit(" ", 1)[0] + "..."


def load_existing():
    if os.path.exists(OUT_FILE):
        with open(OUT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)

    src = sys.argv[1]
    if not os.path.exists(src):
        print(f"Path not found: {src}")
        sys.exit(1)

    files = find_json_files(src)
    if not files:
        print("No posts/comments JSON files found under that path.")
        sys.exit(1)

    existing = load_existing()
    seen_hashes = {e["id"] for e in existing}

    new_entries = []
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            print(f"skip {fp}: {e}")
            continue

        for raw in extract_texts(data):
            text = fix_mojibake(raw).strip()
            if len(text) < MIN_LEN:
                continue
            h = "fb_" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            name, avatar = classify(text)
            new_entries.append({
                "id": h,
                "name": name,
                "title": "Trích Từ Newsfeed Của Bạn",
                "quote": make_quote(text),
                "tier": tier_for(text),
                "avatar": avatar,
                "source": "facebook_export",
            })

    all_entries = existing + new_entries
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_entries, f, ensure_ascii=False, indent=2)

    print(f"Scanned {len(files)} file(s). Added {len(new_entries)} new opponent(s).")
    print(f"Total Facebook-derived opponents: {len(all_entries)} -> {OUT_FILE}")


if __name__ == "__main__":
    main()

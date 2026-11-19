#!/usr/bin/env python3
"""
Xiangqi: Doi Dau Cuoc Song (Boss-Rush Xiangqi)

A satirical Xiangqi (Chinese chess) game where you play a real, fully-legal
game of Xiangqi against a long escalating gauntlet of opponents themed after
the everyday frustrations of modern Vietnamese bureaucracy/online life --
plus, optionally, real vent-posts pulled from your own Facebook data export
(see fb_import/parse_export.py).

Controls: click a piece, click a highlighted destination to move.
"""
import os
import sys
import math
import pygame

from xiangqi import (
    initial_board, legal_moves, apply_move, choose_ai_move,
    is_checkmate_or_stalemate, in_check, RED, BLACK, other,
)
from opponents import build_campaign
from caricature import draw_caricature, draw_halo, draw_shadow
from move_names import get_move_name

WIDTH, HEIGHT = 720, 900
MARGIN = 56
CELL = 68
BOARD_W = CELL * 8
BOARD_H = CELL * 9

COL_BG = (235, 200, 145)
COL_BG_DARK = (206, 168, 110)
COL_LINE = (90, 55, 25)
COL_FRAME = (92, 52, 24)
COL_FRAME_HI = (170, 110, 55)
COL_RED = (192, 32, 32)
COL_BLACK = (30, 28, 32)
COL_PIECE_FACE = (250, 240, 214)
COL_SELECT = (255, 205, 50)
COL_MOVE_DOT = (40, 170, 110)
COL_TEXT = (30, 20, 10)
COL_PANEL = (32, 24, 40)
COL_PANEL_TEXT = (240, 235, 245)
COL_ACCENT = (255, 200, 70)

CJK_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
]
# DroidSansFallbackFull renders CJK piece glyphs fine but is missing usable
# Latin outlines (renders as tofu boxes), so all Vietnamese/Latin UI text
# needs a proper Latin font with full Vietnamese diacritic coverage instead.
UI_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

PIECE_GLYPH = {
    "r": {"G": "帥", "A": "仕", "E": "相", "H": "馬", "R": "車", "C": "炮", "P": "兵"},
    "b": {"G": "將", "A": "士", "E": "象", "H": "馬", "R": "車", "C": "砲", "P": "卒"},
}

HUMAN = RED
AI = BLACK

STATE_MENU, STATE_INTRO, STATE_PLAY, STATE_RESULT, STATE_DONE = range(5)


def _find_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    return pygame.font.SysFont(None, size)


def find_cjk_font(size):
    return _find_font(CJK_FONT_CANDIDATES, size)


def find_ui_font(size):
    return _find_font(UI_FONT_CANDIDATES, size)


def board_to_screen(r, c):
    return MARGIN + c * CELL, MARGIN + r * CELL


def screen_to_board(x, y):
    c = round((x - MARGIN) / CELL)
    r = round((y - MARGIN) / CELL)
    if 0 <= r < 10 and 0 <= c < 9:
        return r, c
    return None


def draw_comic_text(surf, font, text, center, color, shadow_color=(0, 0, 0), offset=3):
    """Layered pop-art text: a flat drop shadow behind a bright fill, comic-title style."""
    shadow = font.render(text, True, shadow_color)
    surf.blit(shadow, shadow.get_rect(center=(center[0] + offset, center[1] + offset)))
    main = font.render(text, True, color)
    rect = main.get_rect(center=center)
    surf.blit(main, rect)
    return rect


def draw_comic_text_wrapped(surf, font, text, top_center, color, shadow_color=(0, 0, 0),
                             offset=3, max_width=WIDTH - 60, line_height=48):
    """Same pop-art layered text as draw_comic_text, but wraps across lines
    when too wide for the screen (long boss names/results)."""
    cx, y = top_center
    for line in wrap_text(text, font, max_width):
        draw_comic_text(surf, font, line, (cx, y), color, shadow_color, offset)
        y += line_height
    return y


def build_halftone(size, dot_color=(255, 255, 255), spacing=26, base=(15, 15, 20)):
    """Precomputed Ben-Day-dot comic backdrop, so we don't redraw hundreds of
    circles every frame."""
    surf = pygame.Surface(size)
    surf.fill(base)
    w, h = size
    row = 0
    y = spacing / 2
    while y < h:
        offset = (spacing / 2) if row % 2 else 0
        x = offset
        while x < w:
            d = 3 + 2 * math.sin(x * 0.02) * math.cos(y * 0.02)
            pygame.draw.circle(surf, dot_color, (int(x), int(y)), max(1, int(d)))
            x += spacing
        y += spacing
        row += 1
    return surf


def draw_action_burst(surf, center, text, font, fill=(255, 210, 60), text_color=(30, 15, 15)):
    """A comic-book 'POW!' style jagged burst with a named move on it."""
    cx, cy = center
    w, h = font.size(text)
    rw, rh = max(w, h) * 0.75 + 26, h + 22
    spikes = 14
    pts = []
    for i in range(spikes * 2):
        a = math.pi * i / spikes
        rr = (rw if i % 2 == 0 else rw * 0.72)
        rrh = (rh if i % 2 == 0 else rh * 0.72)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rrh))
    pygame.draw.polygon(surf, fill, pts)
    pygame.draw.polygon(surf, (25, 18, 12), pts, 3)
    label = font.render(text, True, text_color)
    surf.blit(label, label.get_rect(center=(cx, cy)))


def draw_speech_bubble(surf, rect, tail_x, font, lines, text_color=(30, 20, 15)):
    """A rounded comic speech-bubble with a little tail pointing up at the speaker."""
    x, y, w, h = rect
    bubble = pygame.Surface((w, h + 24), pygame.SRCALPHA)
    body = pygame.Rect(0, 24, w, h)
    pygame.draw.rect(bubble, (250, 246, 235), body, border_radius=22)
    pygame.draw.rect(bubble, (25, 18, 15), body, 4, border_radius=22)
    tail_local = max(20, min(w - 20, tail_x - x))
    pygame.draw.polygon(bubble, (250, 246, 235), [
        (tail_local - 16, 26), (tail_local + 4, 26), (tail_local - 10, 2)])
    pygame.draw.polygon(bubble, (25, 18, 15), [
        (tail_local - 16, 26), (tail_local + 4, 26), (tail_local - 10, 2)], 3)
    pygame.draw.line(bubble, (250, 246, 235), (tail_local - 15, 27), (tail_local + 3, 27), 4)
    surf.blit(bubble, (x, y))
    ty = y + 24 + 16
    for line in lines:
        t = font.render(line, True, text_color)
        surf.blit(t, t.get_rect(center=(x + w // 2, ty)))
        ty += 30
    return ty


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Xiangqi: Doi Dau Cuoc Song")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        # This game has no free-text entry, so SDL's text-input/IME mode only
        # gets in the way: under IBus (common on Vietnamese-locale desktops),
        # printable keys like Space get consumed for text composition and
        # never reach us as a normal KEYDOWN, only as a TEXTINPUT event.
        # Stopping text input makes SDL deliver raw key presses instead.
        pygame.key.stop_text_input()
        self.clock = pygame.time.Clock()
        self.piece_font = find_cjk_font(34)
        self.piece_font.set_bold(True)
        self.ui_font = find_ui_font(22)
        self.big_font = find_ui_font(44)
        self.big_font.set_bold(True)
        self.small_font = find_ui_font(17)

        self.halftone_bg = build_halftone((WIDTH, HEIGHT), (35, 35, 45), spacing=24, base=(16, 14, 22))
        self.board_bg = self._build_board_surface()

        self.campaign = build_campaign(total=200, seed=None)
        self.boss_index = 0
        self.state = STATE_MENU
        self.reset_board()
        self.selected = None
        self.legal_dests = []
        self.message = ""
        self.result_text = ""

    def _build_board_surface(self):
        """Pre-render the wooden board (grain + frame + corner ornaments) once."""
        h = MARGIN * 2 + BOARD_H
        surf = pygame.Surface((WIDTH, h))
        surf.fill(COL_BG)
        band_h = 6
        y = 0
        while y < h:
            shade = 8 if (y // band_h) % 2 == 0 else -6
            col = tuple(max(0, min(255, c + shade)) for c in COL_BG)
            pygame.draw.rect(surf, col, (0, y, WIDTH, band_h))
            y += band_h
        pygame.draw.rect(surf, COL_FRAME, (0, 0, WIDTH, h), 10)
        pygame.draw.rect(surf, COL_FRAME_HI, (6, 6, WIDTH - 12, h - 12), 3)
        for cx, cy in [(24, 24), (WIDTH - 24, 24), (24, h - 24), (WIDTH - 24, h - 24)]:
            pygame.draw.circle(surf, COL_ACCENT, (cx, cy), 10)
            pygame.draw.circle(surf, COL_FRAME, (cx, cy), 10, 2)
        return surf

    def reset_board(self):
        self.board = initial_board()
        self.turn = HUMAN
        self.selected = None
        self.legal_dests = []
        self.move_call = None
        self.move_call_pos = None

    @property
    def boss(self):
        return self.campaign[self.boss_index]

    # -- drawing -----------------------------------------------------
    def draw_board(self):
        self.screen.blit(self.board_bg, (0, 0))
        for r in range(10):
            x0, y0 = board_to_screen(r, 0)
            x1, _ = board_to_screen(r, 8)
            pygame.draw.line(self.screen, COL_LINE, (x0, y0), (x1, y0), 2)
        for c in range(9):
            x, y0 = board_to_screen(0, c)
            _, y_river_top = board_to_screen(4, c)
            _, y_river_bot = board_to_screen(5, c)
            _, y9 = board_to_screen(9, c)
            if c in (0, 8):
                pygame.draw.line(self.screen, COL_LINE, (x, y0), (x, y9), 2)
            else:
                pygame.draw.line(self.screen, COL_LINE, (x, y0), (x, y_river_top), 2)
                pygame.draw.line(self.screen, COL_LINE, (x, y_river_bot), (x, y9), 2)

        for rows in ((0, 2), (7, 9)):
            x0, y0 = board_to_screen(rows[0], 3)
            x1, y1 = board_to_screen(rows[1], 5)
            pygame.draw.line(self.screen, COL_LINE, (x0, y0), (x1, y1), 2)
            x0, y0 = board_to_screen(rows[0], 5)
            x1, y1 = board_to_screen(rows[1], 3)
            pygame.draw.line(self.screen, COL_LINE, (x0, y0), (x1, y1), 2)

        river_y = (board_to_screen(4, 0)[1] + board_to_screen(5, 0)[1]) // 2
        label = self.piece_font.render("楚 河            漢 界", True, COL_LINE)
        self.screen.blit(label, label.get_rect(center=(MARGIN + BOARD_W // 2, river_y)))

        if self.selected:
            x, y = board_to_screen(*self.selected)
            glow = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*COL_SELECT, 90), (CELL // 2, CELL // 2), CELL // 2 - 2)
            self.screen.blit(glow, (x - CELL // 2, y - CELL // 2))
            pygame.draw.circle(self.screen, COL_SELECT, (x, y), CELL // 2 - 4, 4)

        for (r, c) in self.legal_dests:
            x, y = board_to_screen(r, c)
            if self.board[r][c] is not None:
                pygame.draw.circle(self.screen, (220, 60, 60), (x, y), CELL // 2 - 5, 4)
            else:
                pygame.draw.circle(self.screen, COL_MOVE_DOT, (x, y), 10)
                pygame.draw.circle(self.screen, (20, 60, 45), (x, y), 10, 2)

        for r in range(10):
            for c in range(9):
                piece = self.board[r][c]
                if not piece:
                    continue
                x, y = board_to_screen(r, c)
                colour, kind = piece[0], piece[1]
                ring = COL_RED if colour == RED else COL_BLACK
                rad = CELL // 2 - 6
                pygame.draw.circle(self.screen, (0, 0, 0, 60), (x + 3, y + 4), rad)
                pygame.draw.circle(self.screen, ring, (x, y), rad + 3)
                pygame.draw.circle(self.screen, COL_PIECE_FACE, (x, y), rad)
                pygame.draw.circle(self.screen, ring, (x, y), rad, 3)
                pygame.draw.arc(self.screen, (255, 255, 255),
                                 (x - rad + 4, y - rad + 4, rad * 2 - 8, rad * 2 - 8),
                                 math.radians(110), math.radians(200), 3)
                glyph = PIECE_GLYPH[colour][kind]
                surf = self.piece_font.render(glyph, True, ring)
                self.screen.blit(surf, surf.get_rect(center=(x, y)))

        if self.move_call:
            bx, by = board_to_screen(*self.move_call_pos)
            bx = max(90, min(WIDTH - 90, bx))
            by = max(60, min(MARGIN * 2 + BOARD_H - 40, by))
            draw_action_burst(self.screen, (bx, by), self.move_call, self.small_font)

    def draw_hud(self):
        top = MARGIN * 2 + BOARD_H
        pygame.draw.rect(self.screen, COL_PANEL, (0, top, WIDTH, HEIGHT - top))
        header = (f"Đối thủ {self.boss_index + 1}/{len(self.campaign)}: "
                  f"{self.boss['name']} - {self.boss['title']}")
        lines = wrap_text(header, self.ui_font, WIDTH - 40) + [self.message]
        y = top + 10
        for line in lines:
            surf = self.ui_font.render(line, True, COL_PANEL_TEXT)
            self.screen.blit(surf, (20, y))
            y += 28
        if self.move_call:
            surf = self.ui_font.render(f"Chiêu vừa ra: {self.move_call}", True, COL_ACCENT)
            self.screen.blit(surf, (20, y))

    def draw_menu(self):
        self.screen.blit(self.halftone_bg, (0, 0))
        draw_comic_text(self.screen, self.big_font, "XIANGQI:", (WIDTH // 2, 190),
                         COL_ACCENT, (120, 60, 10), offset=4)
        draw_comic_text(self.screen, self.big_font, "ĐỐI ĐẦU CUỘC SỐNG", (WIDTH // 2, 245),
                         (250, 240, 230), (150, 40, 40), offset=4)
        subtitle = self.ui_font.render(
            f"{len(self.campaign)} đối thủ. Mỗi người là một kiểu bức xúc thời nay.",
            True, (210, 210, 215))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 300)))

        draw_caricature(self.screen, (WIDTH // 2, 430), "final_boss", radius=70)

        prompt = self.ui_font.render("Nhấn SPACE để bắt đầu chiến dịch", True, (140, 235, 150))
        self.screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, 560)))
        hint = self.small_font.render(
            "Bạn có thể thêm đối thủ từ Facebook của bạn: xem fb_import/parse_export.py",
            True, (150, 150, 160))
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 610)))
        esc = self.small_font.render("ESC để thoát", True, (130, 130, 140))
        self.screen.blit(esc, esc.get_rect(center=(WIDTH // 2, 850)))

    def draw_intro(self):
        self.screen.blit(self.halftone_bg, (0, 0))
        boss = self.boss
        avatar = boss.get("avatar", "generic")

        portrait_cy = 175
        draw_halo(self.screen, (WIDTH // 2, portrait_cy), 95, avatar)
        draw_shadow(self.screen, (WIDTH // 2, portrait_cy), 95)
        draw_caricature(self.screen, (WIDTH // 2, portrait_cy), avatar, radius=95)

        name_bottom = draw_comic_text_wrapped(
            self.screen, self.big_font, boss["name"], (WIDTH // 2, 300),
            COL_ACCENT, (60, 35, 10), offset=3, max_width=WIDTH - 60, line_height=44)

        title = self.ui_font.render(boss["title"], True, (215, 190, 140))
        title_y = name_bottom + 6
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, title_y)))

        quote_lines = wrap_text(boss["quote"], self.ui_font, WIDTH - 200)
        bubble_w = min(WIDTH - 80, max(self.ui_font.size(l)[0] for l in quote_lines) + 60)
        bubble_h = len(quote_lines) * 30 + 20
        bubble_x = (WIDTH - bubble_w) // 2
        bubble_y = title_y + 30
        draw_speech_bubble(self.screen, (bubble_x, bubble_y, bubble_w, bubble_h), WIDTH // 2,
                            self.ui_font, quote_lines)

        y = bubble_y + bubble_h + 50
        tier = self.small_font.render(f"Độ khó: cấp {boss['tier']}/10", True, (170, 170, 180))
        self.screen.blit(tier, tier.get_rect(center=(WIDTH // 2, y)))

        prompt = self.ui_font.render("Nhấn SPACE để vào ván cờ", True, (140, 235, 150))
        self.screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, 780)))

    def draw_result(self):
        self.screen.blit(self.halftone_bg, (0, 0))
        won = self.result_text.startswith("Bạn thắng")
        color = (150, 240, 160) if won else (240, 110, 100)
        draw_comic_text_wrapped(self.screen, self.big_font, self.result_text, (WIDTH // 2, 280),
                                 color, (30, 20, 15), offset=4)
        banner = "THẮNG!" if won else "THUA CUỘC!"
        draw_action_burst(self.screen, (WIDTH // 2, 460), banner, self.big_font,
                           fill=COL_ACCENT if won else (210, 70, 60))
        prompt = self.ui_font.render("Nhấn SPACE để tiếp tục", True, (150, 220, 150))
        self.screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, 620)))

    def draw_done(self):
        self.screen.blit(self.halftone_bg, (0, 0))
        draw_caricature(self.screen, (WIDTH // 2, 190), "final_boss", radius=95)
        draw_comic_text(self.screen, self.big_font, "BẠN ĐÃ THẮNG CẢ HỆ THỐNG?!",
                         (WIDTH // 2, 360), COL_ACCENT, (60, 20, 20), offset=4)
        sub = self.ui_font.render(
            "...ít nhất là trên bàn cờ. Đối thủ thật thì ngày mai lại xuất hiện.",
            True, (210, 210, 215))
        self.screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 420)))
        prompt = self.small_font.render("ESC để thoát", True, (160, 160, 170))
        self.screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, 520)))

    # -- game logic ----------------------------------------------------
    def handle_click(self, pos):
        if self.turn != HUMAN:
            return
        cell = screen_to_board(*pos)
        if cell is None:
            return
        r, c = cell
        piece = self.board[r][c]

        if self.selected and (r, c) in self.legal_dests:
            self.make_move((self.selected, (r, c)))
            return

        if piece and piece[0] == HUMAN:
            self.selected = (r, c)
            all_legal = legal_moves(self.board, HUMAN)
            self.legal_dests = [dst for (src, dst) in all_legal if src == (r, c)]
        else:
            self.selected = None
            self.legal_dests = []

    def make_move(self, move):
        self.move_call = None
        self.move_call_pos = None
        self.board = apply_move(self.board, move)
        self.selected = None
        self.legal_dests = []
        self.turn = other(self.turn)
        self.after_move_check()

    def after_move_check(self):
        loser = None
        if is_checkmate_or_stalemate(self.board, self.turn):
            loser = self.turn
        if loser is not None:
            if loser == AI:
                self.result_text = f"Bạn thắng {self.boss['name']}!"
                self.boss_index += 1
                if self.boss_index >= len(self.campaign):
                    self.state = STATE_DONE
                    return
            else:
                self.result_text = f"{self.boss['name']} thắng bạn rồi."
            self.state = STATE_RESULT
            return

        self.message = "Chiếu tướng!" if in_check(self.board, self.turn) else ""

        if self.turn == AI:
            self.message = "Đối thủ đang suy nghĩ..."
            self.draw_frame()
            pygame.display.flip()
            mv = choose_ai_move(self.board, AI, depth=self.boss["ai_depth"],
                                 randomness=self.boss["randomness"])
            if mv is None:
                self.result_text = f"Bạn thắng {self.boss['name']}!"
                self.boss_index += 1
                if self.boss_index >= len(self.campaign):
                    self.state = STATE_DONE
                else:
                    self.state = STATE_RESULT
                return
            (fr, fc), (tr, tc) = mv
            captured = self.board[tr][tc] is not None
            self.move_call = get_move_name(self.boss.get("avatar", "generic"), capture=captured)
            self.move_call_pos = (tr, tc)
            self.board = apply_move(self.board, mv)
            self.turn = HUMAN
            if is_checkmate_or_stalemate(self.board, HUMAN):
                self.result_text = f"{self.boss['name']} thắng bạn rồi."
                self.state = STATE_RESULT
                return
            self.message = "Chiếu tướng!" if in_check(self.board, HUMAN) else ""

    def start_boss(self):
        self.reset_board()
        self.message = ""
        self.state = STATE_INTRO

    def retry_or_advance(self):
        # boss_index was already advanced on a win (or left as-is on a loss,
        # to retry the same boss) back in after_move_check.
        self.start_boss()

    def draw_frame(self):
        if self.state == STATE_MENU:
            self.draw_menu()
        elif self.state == STATE_INTRO:
            self.draw_intro()
        elif self.state == STATE_PLAY:
            self.draw_board()
            self.draw_hud()
        elif self.state == STATE_RESULT:
            self.draw_result()
        elif self.state == STATE_DONE:
            self.draw_done()

    def advance_screen(self):
        """Handles SPACE (or an equivalent) at menu/intro/result screens."""
        if self.state == STATE_MENU:
            self.boss_index = 0
            self.start_boss()
        elif self.state == STATE_INTRO:
            self.state = STATE_PLAY
        elif self.state == STATE_RESULT:
            self.retry_or_advance()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.advance_screen()
                elif event.type == pygame.TEXTINPUT and event.text == " ":
                    # Some IME setups (e.g. IBus on Vietnamese-locale desktops)
                    # consume Space for text composition and only deliver it
                    # here rather than as a KEYDOWN -- handle it either way.
                    self.advance_screen()
                elif event.type == pygame.MOUSEBUTTONDOWN and self.state == STATE_PLAY:
                    self.handle_click(event.pos)

            self.draw_frame()
            pygame.display.flip()
            self.clock.tick(30)

        pygame.quit()


def wrap_text(text, font, max_width):
    words = text.split(" ")
    lines, current = [], ""
    for w in words:
        trial = (current + " " + w).strip()
        if font.size(trial)[0] > max_width and current:
            lines.append(current)
            current = w
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


if __name__ == "__main__":
    Game().run()

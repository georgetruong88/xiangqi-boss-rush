"""
Procedurally-drawn comic-book style caricature portraits for boss-rush
opponents: bold ink outlines, blush, exaggerated eyebrows/props, drawn in
the spirit of editorial-cartoon satire.

These are generic archetypes (a traffic cop, a red-tape official, an online
censor, a land-grabbing landlord, ...) built from simple shapes -- not
depictions of any real, identifiable person.
"""
import math
import random
import pygame

SKIN = (250, 205, 160)
SKIN_SHADOW = (225, 170, 125)
BLUSH = (240, 110, 110)
INK = (25, 18, 15)          # bold comic outline colour
WHITE = (250, 250, 248)
GOLD = (255, 210, 70)


def _outline(surf, draw_fn, *args, width=None, **kwargs):
    """Run a pygame.draw primitive, then re-stroke it in a thick ink outline."""
    result = draw_fn(surf, *args, **kwargs)
    return result


def _ink_circle(surf, center, r, fill, outline_w=4):
    pygame.draw.circle(surf, fill, center, r)
    pygame.draw.circle(surf, INK, center, r, outline_w)


def _ink_poly(surf, points, fill, outline_w=4):
    pygame.draw.polygon(surf, fill, points)
    pygame.draw.polygon(surf, INK, points, outline_w)


def _ink_rect(surf, rect, fill, outline_w=4, border_radius=0):
    pygame.draw.rect(surf, fill, rect, border_radius=border_radius)
    pygame.draw.rect(surf, INK, rect, outline_w, border_radius=border_radius)


def _thick_arc(surf, color, rect, start_rad, end_rad, width=3, segments=20):
    """pygame.draw.arc renders gappy/broken outlines at width > ~2 (a known
    SDL limitation); this samples points along the same ellipse and draws a
    continuous polyline instead, for a clean thick comic-ink stroke."""
    x, y, w, h = rect
    cx, cy = x + w / 2, y + h / 2
    rx, ry = w / 2, h / 2
    pts = [(cx + math.cos(start_rad + (end_rad - start_rad) * i / segments) * rx,
            cy + math.sin(start_rad + (end_rad - start_rad) * i / segments) * ry)
           for i in range(segments + 1)]
    pygame.draw.lines(surf, color, False, pts, width)


def _wobble_points(cx, cy, r, n, seed, wobble=0.06):
    rng = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (1 + rng.uniform(-wobble, wobble))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def _face(surf, cx, cy, r, seed=0, wide=False):
    n = 22
    w_mult = 1.12 if wide else 1.0
    pts = [(cx + (x - cx) * w_mult, y) for x, y in _wobble_points(cx, cy, r, n, seed)]
    _ink_poly(surf, pts, SKIN, outline_w=5)
    # simple soft shading crescent on the left side
    shade = [(cx - r * w_mult * 0.55, cy - r * 0.5), (cx - r * w_mult * 0.75, cy),
              (cx - r * w_mult * 0.55, cy + r * 0.5)]
    pygame.draw.polygon(surf, SKIN_SHADOW, shade)
    return r


def _blush(surf, cx, cy, r):
    for side in (-1, 1):
        pygame.draw.ellipse(surf, BLUSH, (cx + side * r * 0.62 - r * 0.16,
                                           cy + r * 0.18, r * 0.32, r * 0.18))


def _eyes(surf, cx, cy, r, style="normal"):
    dy = -r * 0.05
    dx = r * 0.38
    for side in (-1, 1):
        ex, ey = cx + side * dx, cy + dy
        radius = r * 0.19 if style != "wide" else r * 0.25
        pygame.draw.circle(surf, WHITE, (ex, ey), radius)
        pygame.draw.circle(surf, INK, (ex, ey), radius, 3)
        pupil_dx = side * radius * 0.25 if style == "sly" else 0
        pygame.draw.circle(surf, INK, (ex + pupil_dx, ey + radius * 0.1), radius * 0.42)
        pygame.draw.circle(surf, WHITE, (ex + pupil_dx - radius * 0.12, ey + radius * 0.1 - radius * 0.12),
                            radius * 0.12)


def _eyebrows(surf, cx, cy, r, style="flat"):
    dx = r * 0.38
    y = cy - r * 0.32
    for side in (-1, 1):
        ex = cx + side * dx
        if style == "angry":
            p1 = (ex - side * r * 0.22, y + (r * 0.12 if side < 0 else -r * 0.02))
            p2 = (ex + side * r * 0.22, y - (r * 0.1 if side < 0 else -r * 0.05))
            pygame.draw.line(surf, INK, p1, p2, 6)
        elif style == "sly":
            pygame.draw.line(surf, INK, (ex - r * 0.2, y + r * 0.05), (ex + r * 0.22, y - r * 0.08), 5)
        elif style == "worried":
            _thick_arc(surf, INK, (ex - r * 0.22, y - r * 0.1, r * 0.44, r * 0.3),
                             math.radians(20), math.radians(160), 4)
        else:
            pygame.draw.line(surf, INK, (ex - r * 0.2, y), (ex + r * 0.2, y), 5)


def _mouth(surf, cx, cy, r, kind="smug"):
    y = cy + r * 0.48
    if kind == "smug":
        _thick_arc(surf, INK, (cx - r * 0.32, y - r * 0.22, r * 0.64, r * 0.36),
                         math.radians(200), math.radians(340), 4)
    elif kind == "flat":
        pygame.draw.line(surf, INK, (cx - r * 0.28, y), (cx + r * 0.28, y), 5)
    elif kind == "grin":
        pts = [(cx - r * 0.38, y - r * 0.05), (cx + r * 0.38, y - r * 0.05),
               (cx + r * 0.2, y + r * 0.28), (cx - r * 0.2, y + r * 0.28)]
        _ink_poly(surf, pts, (200, 60, 60), outline_w=4)
        pygame.draw.line(surf, WHITE, (cx - r * 0.3, y + r * 0.02), (cx + r * 0.3, y + r * 0.02), 3)
    elif kind == "openlaugh":
        pygame.draw.ellipse(surf, (140, 30, 30), (cx - r * 0.28, y - r * 0.1, r * 0.56, r * 0.32))
        pygame.draw.ellipse(surf, INK, (cx - r * 0.28, y - r * 0.1, r * 0.56, r * 0.32), 4)


def _sparkle(surf, pos, size, color=WHITE):
    x, y = pos
    pygame.draw.polygon(surf, color, [
        (x, y - size), (x + size * 0.28, y - size * 0.28),
        (x + size, y), (x + size * 0.28, y + size * 0.28),
        (x, y + size), (x - size * 0.28, y + size * 0.28),
        (x - size, y), (x - size * 0.28, y - size * 0.28),
    ])


def _sweat_drop(surf, pos, size):
    x, y = pos
    pygame.draw.polygon(surf, (120, 200, 240), [
        (x, y - size), (x + size * 0.65, y + size * 0.4), (x, y + size * 1.1), (x - size * 0.65, y + size * 0.4)])
    pygame.draw.polygon(surf, INK, [
        (x, y - size), (x + size * 0.65, y + size * 0.4), (x, y + size * 1.1), (x - size * 0.65, y + size * 0.4)], 2)


def _anger_marks(surf, cx, cy, r):
    ox, oy = cx + r * 0.7, cy - r * 0.85
    pygame.draw.line(surf, (210, 30, 30), (ox - 10, oy - 10), (ox + 10, oy + 10), 5)
    pygame.draw.line(surf, (210, 30, 30), (ox - 10, oy + 10), (ox + 10, oy - 10), 5)
    pygame.draw.line(surf, (210, 30, 30), (ox - 18, oy), (ox + 2, oy - 4), 4)


def _steam(surf, cx, cy, r):
    for side in (-1, 1):
        bx = cx + side * r * 1.05
        for i in range(2):
            by = cy - r * 0.5 - i * r * 0.28
            _thick_arc(surf, (210, 210, 210), (bx - 12, by - 10, 24, 20),
                             math.radians(200), math.radians(20), 3)


def draw_police(surf, cx, cy, r):
    seed = 1
    _face(surf, cx, cy, r, seed)
    _blush(surf, cx, cy, r)
    # comic-thick moustache
    pygame.draw.polygon(surf, (40, 30, 25), [
        (cx - r * 0.34, cy + r * 0.28), (cx, cy + r * 0.2), (cx + r * 0.34, cy + r * 0.28),
        (cx + r * 0.2, cy + r * 0.4), (cx, cy + r * 0.3), (cx - r * 0.2, cy + r * 0.4)])
    _mouth(surf, cx, cy, r, "flat")
    # sunglasses (comic wide bar)
    _ink_rect(surf, (cx - r * 0.55, cy - r * 0.18, r * 1.1, r * 0.3), (30, 30, 35),
              outline_w=4, border_radius=int(r * 0.08))
    pygame.draw.line(surf, WHITE, (cx - r * 0.3, cy - r * 0.06), (cx - r * 0.15, cy - r * 0.06), 3)
    # cap
    _ink_rect(surf, (cx - r * 0.78, cy - r * 0.85, r * 1.56, r * 0.5), (55, 95, 60),
              outline_w=4, border_radius=int(r * 0.1))
    pygame.draw.ellipse(surf, (35, 60, 38), (cx - r * 0.9, cy - r * 0.6, r * 1.8, r * 0.35))
    pygame.draw.ellipse(surf, INK, (cx - r * 0.9, cy - r * 0.6, r * 1.8, r * 0.35), 4)
    _ink_rect(surf, (cx - r * 0.16, cy - r * 0.78, r * 0.32, r * 0.18), GOLD, outline_w=3)
    _steam(surf, cx, cy, r)


def draw_official(surf, cx, cy, r):
    seed = 2
    _face(surf, cx, cy, r, seed)
    _blush(surf, cx, cy, r)
    # comb-over hair
    _thick_arc(surf, INK, (cx - r * 0.75, cy - r * 1.05, r * 1.5, r * 1.0),
                     math.radians(10), math.radians(160), 6)
    _eyebrows(surf, cx, cy, r, "worried")
    _eyes(surf, cx, cy, r)
    _mouth(surf, cx, cy, r, "flat")
    _ink_rect(surf, (cx - r * 0.6, cy + r * 0.55, r * 1.2, r * 0.65), (45, 45, 70), outline_w=4)
    _ink_poly(surf, [(cx, cy + r * 0.5), (cx - r * 0.18, cy + r * 0.8), (cx + r * 0.18, cy + r * 0.8)],
              (210, 40, 40), outline_w=3)
    # big satisfying rubber stamp
    stamp_c = (cx + r * 0.95, cy + r * 0.15)
    _ink_circle(surf, stamp_c, r * 0.34, (210, 40, 40), outline_w=4)
    pygame.draw.circle(surf, WHITE, stamp_c, r * 0.13)
    for i in range(8):
        a = i * math.pi / 4
        pygame.draw.line(surf, (210, 40, 40),
                          (stamp_c[0] + math.cos(a) * r * 0.4, stamp_c[1] + math.sin(a) * r * 0.4),
                          (stamp_c[0] + math.cos(a) * r * 0.5, stamp_c[1] + math.sin(a) * r * 0.5), 3)


def draw_censor(surf, cx, cy, r):
    seed = 3
    _face(surf, cx, cy, r, seed)
    _blush(surf, cx, cy, r)
    _eyebrows(surf, cx, cy, r, "sly")
    _eyes(surf, cx, cy, r, "sly")
    _ink_rect(surf, (cx - r * 0.5, cy + r * 0.32, r * 1.0, r * 0.24), INK, outline_w=3)
    pygame.draw.line(surf, (200, 200, 200), (cx - r * 0.4, cy + r * 0.44), (cx + r * 0.4, cy + r * 0.44), 2)
    # little "no entry" sign floating beside head
    sign_c = (cx + r * 1.05, cy - r * 0.55)
    _ink_circle(surf, sign_c, r * 0.24, (230, 230, 230), outline_w=4)
    pygame.draw.line(surf, (210, 30, 30), (sign_c[0] - r * 0.16, sign_c[1] - r * 0.16),
                      (sign_c[0] + r * 0.16, sign_c[1] + r * 0.16), 5)
    pygame.draw.circle(surf, (210, 30, 30), sign_c, r * 0.24, 5)
    laptop = (cx + r * 0.55, cy + r * 0.55)
    _ink_rect(surf, (laptop[0], laptop[1], r * 0.42, r * 0.5), (35, 35, 40), outline_w=3)
    pygame.draw.rect(surf, (60, 210, 100), (laptop[0] + r * 0.06, laptop[1] + r * 0.32, r * 0.3, r * 0.12))


def draw_landlord(surf, cx, cy, r):
    seed = 4
    _face(surf, cx, cy, r, seed, wide=True)
    _blush(surf, cx, cy, r)
    _mouth(surf, cx, cy, r, "grin")
    _sparkle(surf, (cx + r * 0.12, cy + r * 0.55), r * 0.05, GOLD)
    _ink_rect(surf, (cx - r * 0.55, cy - r * 0.16, r * 1.1, r * 0.24), (25, 25, 25),
              outline_w=4, border_radius=int(r * 0.08))
    for side in (-1, 1):
        _ink_circle(surf, (cx + side * r * 0.58, cy - r * 0.04), r * 0.1, (25, 25, 25), outline_w=3)
    # slicked comb hair swirl
    _thick_arc(surf, INK, (cx - r * 0.5, cy - r * 1.1, r * 1.0, r * 0.7),
                     math.radians(0), math.radians(180), 5)
    for i in range(4):
        _ink_circle(surf, (cx - r * 0.12 + i * r * 0.08, cy + r * 0.68), r * 0.075, GOLD, outline_w=2)
    # cigar with ember + smoke
    cig = (cx + r * 0.5, cy + r * 0.62)
    pygame.draw.line(surf, (200, 170, 120), cig, (cig[0] + r * 0.4, cig[1] + r * 0.06), 8)
    pygame.draw.circle(surf, (230, 90, 30), (cig[0] + r * 0.42, cig[1] + r * 0.07), 5)
    _thick_arc(surf, (210, 210, 210), (cig[0] + r * 0.4, cig[1] - r * 0.3, 20, 20),
                     math.radians(200), math.radians(20), 2)


def draw_tollbooth(surf, cx, cy, r):
    seed = 5
    _face(surf, cx, cy, r, seed)
    _blush(surf, cx, cy, r)
    _eyebrows(surf, cx, cy, r, "flat")
    _eyes(surf, cx, cy, r)
    _mouth(surf, cx, cy, r, "flat")
    bar_y = cy - r * 0.58
    _ink_rect(surf, (cx - r * 0.95, bar_y, r * 1.9, r * 0.2), (200, 40, 40), outline_w=4,
              border_radius=int(r * 0.05))
    for i in range(4):
        seg_x = cx - r * 0.9 + i * r * 0.48
        pygame.draw.rect(surf, WHITE, (seg_x, bar_y + 3, r * 0.22, r * 0.14))
    for side in (-1, 1):
        c = (cx + side * r * 0.85, cy + r * 0.5)
        _ink_circle(surf, c, r * 0.2, GOLD, outline_w=3)
        f = pygame.font.SysFont(None, int(r * 0.28))
        t = f.render("$", True, (120, 90, 10))
        surf.blit(t, t.get_rect(center=c))


def draw_propaganda_bot(surf, cx, cy, r):
    box = (cx - r, cy - r, r * 2, r * 2)
    _ink_rect(surf, box, (170, 170, 182), outline_w=5, border_radius=int(r * 0.22))
    pygame.draw.rect(surf, (110, 110, 125), (cx - r * 0.75, cy - r * 0.75, r * 1.5, r * 1.5), 3,
                      border_radius=int(r * 0.15))
    pygame.draw.line(surf, INK, (cx, cy - r), (cx, cy - r * 1.45), 4)
    _ink_circle(surf, (cx, cy - r * 1.45), 8, (230, 50, 50), outline_w=2)
    for side in (-1, 1):
        ex = cx + side * r * 0.42
        pygame.draw.rect(surf, (230, 40, 40), (ex - 10, cy - r * 0.18, 20, 14))
        pygame.draw.rect(surf, (255, 150, 150), (ex - 6, cy - r * 0.14, 6, 6))
    _eyebrows(surf, cx, cy - r * 0.15, r * 0.9, "angry")
    pygame.draw.rect(surf, (30, 30, 30), (cx - r * 0.35, cy + r * 0.3, r * 0.7, r * 0.18), border_radius=4)
    for i in range(5):
        pygame.draw.line(surf, (90, 200, 130), (cx - r * 0.3 + i * r * 0.15, cy + r * 0.32),
                          (cx - r * 0.3 + i * r * 0.15, cy + r * 0.44), 2)
    # little speech bubble "OK" -- obedient broadcast
    bub = (cx + r * 0.95, cy - r * 0.55)
    _ink_rect(surf, (bub[0], bub[1], r * 0.55, r * 0.35), WHITE, outline_w=3, border_radius=6)
    f = pygame.font.SysFont(None, int(r * 0.24))
    t = f.render("OK!", True, INK)
    surf.blit(t, t.get_rect(center=(bub[0] + r * 0.28, bub[1] + r * 0.18)))


def draw_scammer(surf, cx, cy, r):
    seed = 6
    _face(surf, cx, cy, r, seed)
    _blush(surf, cx, cy, r)
    _eyebrows(surf, cx, cy, r, "sly")
    _mouth(surf, cx, cy, r, "openlaugh")
    _sparkle(surf, (cx + r * 0.05, cy + r * 0.58), r * 0.06, WHITE)
    _ink_rect(surf, (cx - r * 0.5, cy - r * 0.16, r * 1.0, r * 0.22), (30, 30, 30),
              outline_w=4, border_radius=int(r * 0.08))
    bag_cx, bag_cy = cx + r * 0.95, cy + r * 0.55
    _ink_poly(surf, [
        (bag_cx - r * 0.3, bag_cy - r * 0.08), (bag_cx + r * 0.3, bag_cy - r * 0.08),
        (bag_cx + r * 0.38, bag_cy + r * 0.42), (bag_cx - r * 0.38, bag_cy + r * 0.42)],
        (180, 130, 45), outline_w=4)
    _thick_arc(surf, INK, (bag_cx - r * 0.16, bag_cy - r * 0.32, r * 0.32, r * 0.26),
                     math.radians(0), math.radians(180), 3)
    f = pygame.font.SysFont(None, int(r * 0.34))
    t = f.render("$", True, GOLD)
    surf.blit(t, t.get_rect(center=(bag_cx, bag_cy + r * 0.14)))


def draw_hospital_broker(surf, cx, cy, r):
    seed = 7
    _face(surf, cx, cy, r, seed)
    _blush(surf, cx, cy, r)
    _eyebrows(surf, cx, cy, r, "sly")
    _eyes(surf, cx, cy, r)
    _ink_poly(surf, [(cx - r * 0.42, cy + r * 0.18), (cx + r * 0.42, cy + r * 0.18),
                       (cx + r * 0.4, cy + r * 0.58), (cx - r * 0.4, cy + r * 0.58)],
              (225, 235, 240), outline_w=3)
    for side in (-1, 1):
        pygame.draw.line(surf, (170, 170, 175), (cx + side * r * 0.42, cy + r * 0.3),
                          (cx + side * r * 0.7, cy - r * 0.05), 3)
    _ink_rect(surf, (cx - r * 0.5, cy - r * 0.95, r * 0.16, r * 0.42), (210, 40, 40), outline_w=2)
    _ink_rect(surf, (cx - r * 0.62, cy - r * 0.82, r * 0.4, r * 0.16), (210, 40, 40), outline_w=2)
    pygame.draw.circle(surf, (210, 210, 220), (int(cx - r * 0.85), int(cy + r * 0.3)), int(r * 0.16), 3)
    pygame.draw.line(surf, (210, 210, 220), (cx - r * 0.85, cy + r * 0.46), (cx - r * 0.6, cy + r * 0.65), 3)
    pygame.draw.line(surf, (210, 210, 220), (cx - r * 0.6, cy + r * 0.65), (cx - r * 0.3, cy + r * 0.6), 3)


def draw_generic(surf, cx, cy, r):
    seed = 8
    _face(surf, cx, cy, r, seed)
    _blush(surf, cx, cy, r)
    _thick_arc(surf, INK, (cx - r * 0.7, cy - r * 1.0, r * 1.4, r * 0.9),
                     math.radians(15), math.radians(165), 6)
    _eyebrows(surf, cx, cy, r, "worried")
    _eyes(surf, cx, cy, r)
    _mouth(surf, cx, cy, r, "flat")
    for side in (-1, 1):
        _ink_circle(surf, (cx + side * r * 0.38, cy - r * 0.03), r * 0.22, (255, 255, 255, 0),
                    outline_w=3)
    pygame.draw.line(surf, INK, (cx - r * 0.16, cy - r * 0.03), (cx + r * 0.16, cy - r * 0.03), 3)
    _ink_rect(surf, (cx - r * 0.45, cy + r * 0.65, r * 0.9, r * 0.45), (60, 60, 95), outline_w=4)
    _ink_poly(surf, [(cx, cy + r * 0.58), (cx - r * 0.12, cy + r * 0.82), (cx + r * 0.12, cy + r * 0.82)],
              (210, 40, 40), outline_w=3)
    pygame.draw.rect(surf, GOLD, (cx - r * 0.1, cy + r * 0.78, r * 0.2, r * 0.08))


def draw_final_boss(surf, cx, cy, r):
    for i in range(14):
        a = i * math.pi / 7
        jag = r * 1.7 if i % 2 == 0 else r * 1.4
        x2, y2 = cx + math.cos(a) * jag, cy + math.sin(a) * jag
        pygame.draw.line(surf, (140, 20, 20), (cx, cy), (x2, y2), 5)
    _ink_circle(surf, (cx, cy), r, (20, 15, 22), outline_w=5)
    pygame.draw.circle(surf, (200, 30, 30), (cx, cy), r, 3)
    _eyebrows(surf, cx, cy - r * 0.05, r * 1.1, "angry")
    for side in (-1, 1):
        ex = cx + side * r * 0.4
        pygame.draw.circle(surf, (235, 40, 40), (ex, cy - r * 0.02), r * 0.2)
        pygame.draw.circle(surf, WHITE, (ex, cy - r * 0.02), r * 0.07)
    # melodramatic villain grin + curled moustache
    _thick_arc(surf, (230, 230, 230), (cx - r * 0.35, cy + r * 0.15, r * 0.7, r * 0.35),
                     math.radians(200), math.radians(340), 4)
    for side in (-1, 1):
        _thick_arc(surf, (60, 30, 30), (cx + side * r * 0.5 - 14, cy + r * 0.25, 28, 20),
                         math.radians(0 if side > 0 else 90), math.radians(90 if side > 0 else 180), 5)


DRAWERS = {
    "police": draw_police,
    "official": draw_official,
    "censor": draw_censor,
    "landlord": draw_landlord,
    "tollbooth": draw_tollbooth,
    "propaganda_bot": draw_propaganda_bot,
    "scammer": draw_scammer,
    "hospital_broker": draw_hospital_broker,
    "generic": draw_generic,
    "final_boss": draw_final_boss,
}

HALO_COLOR = {
    "police": (70, 130, 90),
    "official": (200, 60, 60),
    "censor": (60, 60, 70),
    "landlord": (220, 190, 60),
    "tollbooth": (210, 60, 60),
    "propaganda_bot": (130, 140, 170),
    "scammer": (220, 160, 40),
    "hospital_broker": (120, 190, 210),
    "generic": (130, 130, 160),
    "final_boss": (150, 20, 20),
}


def draw_halo(surf, center, radius, kind, rays=16):
    """A comic-panel style burst behind the portrait for pop and impact."""
    cx, cy = center
    color = HALO_COLOR.get(kind, (150, 150, 160))
    for i in range(rays):
        a = 2 * math.pi * i / rays
        len1 = radius * (1.35 if i % 2 == 0 else 1.15)
        x2, y2 = cx + math.cos(a) * len1, cy + math.sin(a) * len1
        pygame.draw.line(surf, color, (cx, cy), (x2, y2), 3)
    pygame.draw.circle(surf, color, center, int(radius * 1.02), 6)


def draw_shadow(surf, center, radius):
    cx, cy = center
    shadow = pygame.Surface((radius * 2 + 20, radius * 2 + 20), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 70), (10, radius * 1.5, radius * 2, radius * 0.4))
    surf.blit(shadow, (cx - radius - 10, cy - radius - 10))


def draw_caricature(surf, center, kind, radius=90):
    cx, cy = center
    drawer = DRAWERS.get(kind, draw_generic)
    drawer(surf, cx, cy, radius)

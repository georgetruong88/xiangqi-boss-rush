"""
Full-rules Xiangqi (Chinese Chess) engine: board, legal move generation,
check/checkmate/stalemate detection, and a minimax AI.

Board layout: 10 rows x 9 cols. Row 0 = black back rank, row 9 = red back rank.
River lies between row 4 and row 5. Palaces are cols 3-5, rows 0-2 (black)
and rows 7-9 (red).

Pieces are 2-char strings: colour ('r'/'b') + type letter:
  G general, A advisor, E elephant, H horse, R chariot, C cannon, P soldier
"""
import copy

ROWS, COLS = 10, 9
RED, BLACK = "r", "b"


def initial_board():
    b = [[None] * COLS for _ in range(ROWS)]
    back = ["R", "H", "E", "A", "G", "A", "E", "H", "R"]
    for c in range(COLS):
        b[0][c] = BLACK + back[c]
        b[9][c] = RED + back[c]
    for c in (1, 7):
        b[2][c] = BLACK + "C"
        b[7][c] = RED + "C"
    for c in (0, 2, 4, 6, 8):
        b[3][c] = BLACK + "P"
        b[6][c] = RED + "P"
    return b


def other(colour):
    return BLACK if colour == RED else RED


def in_palace(colour, r, c):
    if c < 3 or c > 5:
        return False
    return (0 <= r <= 2) if colour == BLACK else (7 <= r <= 9)


def in_own_side(colour, r):
    return (r <= 4) if colour == BLACK else (r >= 5)


def on_board(r, c):
    return 0 <= r < ROWS and 0 <= c < COLS


def _slide_moves(board, r, c, colour, deltas):
    moves = []
    for dr, dc in deltas:
        nr, nc = r + dr, c + dc
        while on_board(nr, nc):
            target = board[nr][nc]
            if target is None:
                moves.append((nr, nc))
            else:
                if target[0] != colour:
                    moves.append((nr, nc))
                break
            nr += dr
            nc += dc
    return moves


def pseudo_moves_for(board, r, c):
    """All pseudo-legal destination squares for the piece at (r,c)."""
    piece = board[r][c]
    if piece is None:
        return []
    colour, kind = piece[0], piece[1]
    moves = []

    if kind == "G":
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if in_palace(colour, nr, nc):
                target = board[nr][nc]
                if target is None or target[0] != colour:
                    moves.append((nr, nc))

    elif kind == "A":
        for dr, dc in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            nr, nc = r + dr, c + dc
            if in_palace(colour, nr, nc):
                target = board[nr][nc]
                if target is None or target[0] != colour:
                    moves.append((nr, nc))

    elif kind == "E":
        for dr, dc in ((2, 2), (2, -2), (-2, 2), (-2, -2)):
            nr, nc = r + dr, c + dc
            eye_r, eye_c = r + dr // 2, c + dc // 2
            if on_board(nr, nc) and in_own_side(colour, nr) and board[eye_r][eye_c] is None:
                target = board[nr][nc]
                if target is None or target[0] != colour:
                    moves.append((nr, nc))

    elif kind == "H":
        steps = [
            ((2, 1), (1, 0)), ((2, -1), (1, 0)),
            ((-2, 1), (-1, 0)), ((-2, -1), (-1, 0)),
            ((1, 2), (0, 1)), ((-1, 2), (0, 1)),
            ((1, -2), (0, -1)), ((-1, -2), (0, -1)),
        ]
        for (dr, dc), (lr, lc) in steps:
            nr, nc = r + dr, c + dc
            leg_r, leg_c = r + lr, c + lc
            if on_board(nr, nc) and board[leg_r][leg_c] is None:
                target = board[nr][nc]
                if target is None or target[0] != colour:
                    moves.append((nr, nc))

    elif kind == "R":
        moves.extend(_slide_moves(board, r, c, colour, ((1, 0), (-1, 0), (0, 1), (0, -1))))

    elif kind == "C":
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            screen = False
            while on_board(nr, nc):
                target = board[nr][nc]
                if not screen:
                    if target is None:
                        moves.append((nr, nc))
                    else:
                        screen = True
                else:
                    if target is not None:
                        if target[0] != colour:
                            moves.append((nr, nc))
                        break
                nr += dr
                nc += dc

    elif kind == "P":
        forward = -1 if colour == BLACK else 1
        nr, nc = r + forward, c
        if on_board(nr, nc):
            target = board[nr][nc]
            if target is None or target[0] != colour:
                moves.append((nr, nc))
        if not in_own_side(colour, r):
            for dc in (1, -1):
                nr2, nc2 = r, c + dc
                if on_board(nr2, nc2):
                    target = board[nr2][nc2]
                    if target is None or target[0] != colour:
                        moves.append((nr2, nc2))

    return moves


def find_general(board, colour):
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c] == colour + "G":
                return r, c
    return None


def generals_face_off(board):
    rr = find_general(board, RED)
    rb = find_general(board, BLACK)
    if rr is None or rb is None:
        return False
    if rr[1] != rb[1]:
        return False
    col = rr[1]
    lo, hi = sorted((rr[0], rb[0]))
    for row in range(lo + 1, hi):
        if board[row][col] is not None:
            return False
    return True


def square_attacked(board, r, c, by_colour):
    for rr in range(ROWS):
        for cc in range(COLS):
            piece = board[rr][cc]
            if piece and piece[0] == by_colour:
                if (r, c) in pseudo_moves_for(board, rr, cc):
                    return True
    return False


def in_check(board, colour):
    pos = find_general(board, colour)
    if pos is None:
        return True
    r, c = pos
    return square_attacked(board, r, c, other(colour))


def apply_move(board, move):
    (fr, fc), (tr, tc) = move
    nb = [row[:] for row in board]
    nb[tr][tc] = nb[fr][fc]
    nb[fr][fc] = None
    return nb


def legal_moves(board, colour):
    """All fully-legal moves for colour: (from, to) that don't self-check
    and don't create an illegal general face-off."""
    result = []
    for r in range(ROWS):
        for c in range(COLS):
            piece = board[r][c]
            if not piece or piece[0] != colour:
                continue
            for (tr, tc) in pseudo_moves_for(board, r, c):
                nb = apply_move(board, ((r, c), (tr, tc)))
                if in_check(nb, colour):
                    continue
                if generals_face_off(nb):
                    continue
                result.append(((r, c), (tr, tc)))
    return result


def is_checkmate_or_stalemate(board, colour):
    """Returns True if colour has no legal moves (loses either way in Xiangqi)."""
    return len(legal_moves(board, colour)) == 0


# ---------------------------------------------------------------------------
# AI
# ---------------------------------------------------------------------------

PIECE_VALUE = {"G": 10000, "A": 200, "E": 200, "H": 450, "R": 900, "C": 450, "P": 100}

# simple positional bonus: soldiers/horses/cannons more valuable advanced
def evaluate(board, colour):
    score = 0
    for r in range(ROWS):
        for c in range(COLS):
            piece = board[r][c]
            if not piece:
                continue
            val = PIECE_VALUE[piece[1]]
            if piece[1] == "P":
                advanced = r if piece[0] == BLACK else (ROWS - 1 - r)
                if not in_own_side(piece[0], r):
                    val += advanced * 8
            sign = 1 if piece[0] == colour else -1
            score += sign * val
    return score


def _minimax(board, colour, root_colour, depth, alpha, beta):
    if depth == 0:
        return evaluate(board, root_colour), None

    moves = legal_moves(board, colour)
    if not moves:
        # no legal moves = loss for `colour`
        loss_score = -100000 if colour == root_colour else 100000
        return loss_score, None

    best_move = None
    if colour == root_colour:
        best = -float("inf")
        for mv in moves:
            nb = apply_move(board, mv)
            score, _ = _minimax(nb, other(colour), root_colour, depth - 1, alpha, beta)
            if score > best:
                best, best_move = score, mv
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best, best_move
    else:
        best = float("inf")
        for mv in moves:
            nb = apply_move(board, mv)
            score, _ = _minimax(nb, other(colour), root_colour, depth - 1, alpha, beta)
            if score < best:
                best, best_move = score, mv
            beta = min(beta, best)
            if alpha >= beta:
                break
        return best, best_move


def choose_ai_move(board, colour, depth=2, randomness=0.0):
    """Pick a move for `colour` using minimax at the given depth.
    `randomness` in [0,1]: chance to instead pick a random legal move
    (used to make low-tier bosses play weaker/sloppier)."""
    import random
    moves = legal_moves(board, colour)
    if not moves:
        return None
    if randomness > 0 and random.random() < randomness:
        return random.choice(moves)
    _, move = _minimax(board, colour, colour, depth, -float("inf"), float("inf"))
    return move or random.choice(moves)

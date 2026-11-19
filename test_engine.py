from xiangqi import initial_board, legal_moves, RED, BLACK, choose_ai_move, apply_move, in_check

b = initial_board()
rm = legal_moves(b, RED)
bm = legal_moves(b, BLACK)
print("red opening legal moves:", len(rm))
print("black opening legal moves:", len(bm))
assert len(rm) == len(bm) == 44, f"expected 44/44 symmetric opening moves, got {len(rm)}/{len(bm)}"
assert not in_check(b, RED) and not in_check(b, BLACK)

# play a few plies with AI vs AI to make sure nothing crashes
board = b
colour = RED
for i in range(20):
    mv = choose_ai_move(board, colour, depth=1)
    if mv is None:
        print(f"ply {i}: {colour} has no moves (mate/stalemate)")
        break
    board = apply_move(board, mv)
    colour = BLACK if colour == RED else RED

print("engine smoke test passed")

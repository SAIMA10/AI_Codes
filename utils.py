import sys

"""
is_different
checks if two cells are the same
"""
def is_different(a, b):
    return a != b

def is_solved(board):
    return all(board[i][j] != 0 for i in range(9) for j in range(9))

def peers_of(r, c):
    row = {(r, j) for j in range(9)}
    col = {(i, c) for i in range(9)}
    br, bc = 3 * (r // 3), 3 * (c // 3)
    box = {(i, j) for i in range(br, br + 3) for j in range(bc, bc + 3)}
    peers = (row | col | box)
    peers.discard((r, c))
    return peers

import copy
from collections import deque
import time

def print_board(board, title=None):
    if title:
        print(title)
    for i in range(9):
        row = ""
        for j in range(9):
            row += str(board[i][j]) + " "
            if (j + 1) % 3 == 0 and j < 8:
                row += "| "
        print(row)
        if (i + 1) % 3 == 0 and i < 8:
            print("-" * 21)
    print()


def is_solved(board):
    return all(board[r][c] != 0 for r in range(9) for c in range(9))


def peers_of(r, c):
    row = {(r, j) for j in range(9)}
    col = {(i, c) for i in range(9)}
    br, bc = 3 * (r // 3), 3 * (c // 3)
    box = {(i, j) for i in range(br, br + 3) for j in range(bc, bc + 3)}
    peers = row | col | box
    peers.discard((r, c))
    return peers


# This creates a list of all 81 Sudoku cell coordinates:
ALL_VARS = [(r, c) for r in range(9) for c in range(9)]
# dictionary comprehension - from above v is (0,1), *v is tuple unpacking, if v = (0,1), then peers_of(*v) = peers_of(0,1)
# This function returns the set of all peer cells that share a row, column, or 3×3 box with (r, c).
# ALL_PEERS = {
#     (0, 0): {... set of its peers ...},
#     (0, 1): {... set of its peers ...},
#     (0, 2): {...},
#     ...
#     (8, 8): {...}
# }
ALL_PEERS = {v: peers_of(*v) for v in ALL_VARS}


def get_domain_from_board(board, r, c):
    if board[r][c] != 0:
        return [board[r][c]]
    s = set(range(1, 10))
    for k in range(9):
        s.discard(board[r][k])
        s.discard(board[k][c])
    br, bc = 3 * (r // 3), 3 * (c // 3)
    for i in range(br, br + 3):
        for j in range(bc, bc + 3):
            s.discard(board[i][j])
    return sorted(s)


# {
#   (0, 0): {1, 2, 3, 5, 7, 9},
#   (0, 1): {4},
#   (0, 2): {6},
#   ...
#   (8, 8): {1, 3, 5}
# }
def init_domains(board):
    return {
        (r, c): set(get_domain_from_board(board, r, c))
        for r in range(9)
        for c in range(9)
    }


def ac3(domains, queue=None):
    """
    domains: dict[(r,c)] -> set[int]; modifies in place.
    Returns (consistent: bool, changed: bool)
    queue: optional list of arcs (Xi, Xj)
    """

    if queue is None:
        queue = deque((Xi, Xj) for Xi in ALL_VARS for Xj in ALL_PEERS[Xi])
    else:
        queue = deque(queue)

    changed = False

    def revise(Xi, Xj):
        removed = False
        di, dj = domains[Xi], domains[Xj]
        to_remove = set()
        for x in di:
            # Sudoku peer constraint: need some y != x in Dom(Xj)
            if not any(y != x for y in dj):
                to_remove.add(x)
        if to_remove:
            di -= to_remove
            return True
        return removed

    while queue:
        Xi, Xj = queue.popleft()
        #  if there was a removal of any value from the domain, then changed = True
        if revise(Xi, Xj):
            changed = True
            if not domains[Xi]:
                return False, True  # unsolvable as the domain got empty
            #  check all neighbors of Xi (except Xj)
            for Xk in ALL_PEERS[Xi]:
                if Xk != Xj:
                    queue.append((Xk, Xi))
                    # add (Xk, Xi) to the queue to check other domains if they need revision for consistency
    return True, changed


def write_singletons_to_board(board, domains):
    wrote = 0
    # no backtracking here, just write singletons
    for (r, c), dom in domains.items():
        if board[r][c] == 0 and len(dom) == 1:
            board[r][c] = next(iter(dom))
            wrote += 1
    return wrote


"""AC-3 repeatedly ensures that each cell’s domain is consistent with all its peers.
If any value in a cell’s domain conflicts with all possibilities of a neighbor, that value is removed.
It stops when:
No more domains shrink (fully arc-consistent), or
Some domain becomes empty (puzzle inconsistent)."""


# Forward checking
def find_unassigned_simple(board):
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                return (r, c)
    return None


def forward_checking(board, domains, use_incremental_ac3=True):
    if is_solved(board):
        return True

    cell = find_unassigned_simple(board)
    if cell is None:
        return True
    r, c = cell

    current_domain = sorted(domains[(r, c)])
    if not current_domain:
        return False  # domain empty - backtrack

    for val in current_domain:
        # skip if val conflicts with any assigned peer
        if any(board[pr][pc] == val for (pr, pc) in ALL_PEERS[(r, c)]):
            continue

        # assign
        board[r][c] = val
        new_domains = copy.deepcopy(domains)
        new_domains[(r, c)] = {val}

        # forward-check: remove val from peers' domains
        wipeout = False
        for pr, pc in ALL_PEERS[(r, c)]:
            if board[pr][pc] == 0 and val in new_domains[(pr, pc)]:
                new_domains[(pr, pc)].discard(val)
                if not new_domains[(pr, pc)]:
                    wipeout = True
                    break

        if not wipeout and use_incremental_ac3:
            # Optional deeper propagation
            # after we assign a value and do basic forward checking, (which only removes that value from peers' domains),
            # we can run AC-3 starting from the affected arcs to do more pruning. This can catch more inconsistencies early.
            # This is more expensive but can reduce the search space significantly.
            seed = [(nbr, (r, c)) for nbr in ALL_PEERS[(r, c)]]
            ok, _ = ac3(new_domains, queue=seed)
            if not ok:
                wipeout = True

        if not wipeout:
            if forward_checking(board, new_domains, use_incremental_ac3):
                return True

        # undo and try again, backtrack
        board[r][c] = 0

    return False


def solve_sudoku_ac3_fc(puzzle, pre_ac3=True, incremental_ac3=True):
    board = [row[:] for row in puzzle]
    domains = init_domains(board)

    print_board(board, "Initial:")

    if pre_ac3:
        # global AC-3 prune (no heuristics)
        while True:
            ok, changed = ac3(domains)
            if not ok:
                print("Inconsistent puzzle (AC-3).")
                return None
            wrote = write_singletons_to_board(board, domains)
            if not changed and wrote == 0:
                break
        print_board(board, "After AC-3:")

    if forward_checking(board, domains, use_incremental_ac3=incremental_ac3):
        print_board(board, "Solved:")
        return board
    else:
        print("No solution found.")
        return None


if __name__ == "__main__":
    t1 = 0
    t1 = time.time()
    puzzle = [
        [0, 0, 6, 0, 0, 0, 0, 0, 3],
        [8, 0, 0, 5, 0, 0, 0, 0, 2],
        [0, 3, 0, 0, 0, 4, 6, 9, 0],
        [9, 0, 0, 6, 2, 0, 0, 1, 0],
        [6, 4, 0, 8, 0, 0, 0, 2, 0],
        [2, 0, 8, 0, 5, 0, 9, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 2, 4, 0, 0, 0, 0],
        [0, 0, 4, 9, 1, 0, 0, 0, 0],
    ]
    solve_sudoku_ac3_fc(puzzle, pre_ac3=True, incremental_ac3=True)
    t2 = time.time()
    print(f"Time taken: {t2 - t1} seconds")

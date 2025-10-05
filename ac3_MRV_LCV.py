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


ALL_VARS = [(r, c) for r in range(9) for c in range(9)]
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
        di, dj = domains[Xi], domains[Xj]
        to_remove = {x for x in di if not any(y != x for y in dj)}
        if to_remove:
            di -= to_remove
            return True
        return False

    while queue:
        Xi, Xj = queue.popleft()
        if revise(Xi, Xj):
            changed = True
            if not domains[Xi]:
                return False, True  # domain empty
            for Xk in ALL_PEERS[Xi]:
                if Xk != Xj:
                    queue.append((Xk, Xi))
    return True, changed


def write_singletons_to_board(board, domains):
    wrote = 0
    for (r, c), dom in domains.items():
        if board[r][c] == 0 and len(dom) == 1:
            board[r][c] = next(iter(dom))
            wrote += 1
    return wrote


def select_unassigned_variable_mrv(board, domains):
    """
    MRV: choose an unfilled cell with the fewest remaining values.
    """
    candidates = [(len(domains[v]), v) for v in ALL_VARS if board[v[0]][v[1]] == 0]
    if not candidates:
        return None
    return min(candidates, key=lambda t: (t[0], t[1][0], t[1][1]))[1]


def number_of_conflicts(board, domains, cell, value):
    """
    How many peer domain options would be ruled out if `cell=value`?
    that’s the count of peers whose domain currently contains `value`.
    used to implement LCV
    """
    cnt = 0
    for pr, pc in ALL_PEERS[cell]:
        if board[pr][pc] == 0 and value in domains[(pr, pc)]:
            cnt += 1
    return cnt


def order_domain_values_lcv(board, domains, cell):
    """
    LCV: sort values by how few peer-domain entries they eliminate.
    Lower cost first => least constraining.
    """
    return sorted(
        domains[cell], key=lambda v: number_of_conflicts(board, domains, cell, v)
    )


def forward_checking(
    board, domains, use_incremental_ac3=True, use_mrv=True, use_lcv=True
):
    if is_solved(board):
        return True

    # Variable choice
    if use_mrv:
        cell = select_unassigned_variable_mrv(board, domains)
    else:
        # fallback: first unassigned
        cell = next(
            ((r, c) for r in range(9) for c in range(9) if board[r][c] == 0), None
        )

    if cell is None:
        return True

    r, c = cell
    # Domain for this cell
    if not domains[cell]:
        return False  # domain empty

    if use_lcv:
        try_values = list(order_domain_values_lcv(board, domains, cell))
    else:
        try_values = sorted(domains[cell])

    for val in try_values:
        # quick consistency: fixed peers can't already be val
        if any(board[pr][pc] == val for (pr, pc) in ALL_PEERS[cell]):
            continue

        # Tentative assignment
        board[r][c] = val
        new_domains = copy.deepcopy(domains)
        new_domains[cell] = {val}

        # Forward-check prune on peers
        wipeout = False
        for pr, pc in ALL_PEERS[cell]:
            if board[pr][pc] == 0 and val in new_domains[(pr, pc)]:
                new_domains[(pr, pc)].discard(val)
                if not new_domains[(pr, pc)]:
                    wipeout = True
                    break

        # deeper propagation: incremental AC-3 - optional
        if not wipeout and use_incremental_ac3:
            seed = [(nbr, cell) for nbr in ALL_PEERS[cell]]
            ok, _ = ac3(new_domains, queue=seed)
            if not ok:
                wipeout = True

        if not wipeout:
            if forward_checking(
                board, new_domains, use_incremental_ac3, use_mrv, use_lcv
            ):
                return True

        # Undo and try again, backtrack
        board[r][c] = 0

    return False


def solve_sudoku_ac3_fc(
    puzzle, pre_ac3=True, incremental_ac3=True, use_mrv=True, use_lcv=True
):
    board = [row[:] for row in puzzle]
    domains = init_domains(board)

    print_board(board, "Initial:")

    if pre_ac3:
        # Global AC-3 prune before search (safe to write singles to board here)
        while True:
            ok, changed = ac3(domains)
            if not ok:
                print("Inconsistent puzzle (AC-3).")
                return None
            wrote = write_singletons_to_board(board, domains)
            if not changed and wrote == 0:
                break
        print_board(board, "After AC-3:")
    if forward_checking(
        board,
        domains,
        use_incremental_ac3=incremental_ac3,
        use_mrv=use_mrv,
        use_lcv=use_lcv,
    ):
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

    solve_sudoku_ac3_fc(
        puzzle,
        pre_ac3=True,  # AC-3 prune before search
        incremental_ac3=True,  # AC-3 after each assignment
        use_mrv=True,  # MRV ON
        use_lcv=True,  # LCV ON
    )
    t2 = time.time()
    print("Time taken:", t2 - t1, "seconds")

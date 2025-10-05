import copy
import time

def print_board(board):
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


def find_unassigned(board):
    for i in range(9):
        for j in range(9):
            if board[i][j] == 0:
                return (i, j)
    return None


def get_domain(board, row, col):
    domain = set(range(1, 10))
    # Remove values from the same row and column
    for k in range(9):
        domain.discard(board[row][k])
        domain.discard(board[k][col])
    # Remove values from the same 3x3 box
    box_row, box_col = 3 * (row // 3), 3 * (col // 3)
    for i in range(box_row, box_row + 3):
        for j in range(box_col, box_col + 3):
            domain.discard(board[i][j])
    return list(domain)


def forward_checking(board, domains):
    unassigned = find_unassigned(board)
    if not unassigned:
        print("Solution found:")
        print_board(board)
        return True

    row, col = unassigned

    # In case domains got stale, ensure we try only values that are actually legal now
    # current_domain = [
    #     v for v in domains[(row, col)] if v in get_domain(board, row, col)
    # ]

    fresh_domain = set(get_domain(board, row, col))
    current_domain = list(set(domains[(row, col)]) & fresh_domain)
    # print(fresh_domain, "fresh domain", end=" ")
    # print(current_domain, "current domain", end=" ")

    for value in current_domain:
        # Assign tentatively
        board[row][col] = value

        # Copy domains for forward checking
        new_domains = copy.deepcopy(domains)
        # why deepcopy - gives you a sandbox for this branch.
        # If it fails, you throw it away and only undo the one line on the board (board[row][col] = 0).
        # No need to restore pruned values manually—deepcopy took care of it.

        # Set the assigned cell's domain to [value] so it is never pruned to empty by mistake
        new_domains[(row, col)] = [value]

        # Forward checking: remove 'value' from peers' domains
        for k in range(9):
            # Row peers
            pos = (row, k)
            if pos in new_domains and pos != (row, col):
                if value in new_domains[pos]:
                    new_domains[pos].remove(value)

            # Column peers
            pos = (k, col)
            if pos in new_domains and pos != (row, col):
                if value in new_domains[pos]:
                    new_domains[pos].remove(value)

        box_row, box_col = 3 * (row // 3), 3 * (col // 3)
        for i in range(box_row, box_row + 3):
            for j in range(box_col, box_col + 3):
                pos = (i, j)
                if pos in new_domains and pos != (row, col):
                    if value in new_domains[pos]:
                        new_domains[pos].remove(value)

        # Check for any empty domains (failure)
        if all(new_domains[key] for key in new_domains):
            # Keep going
            if forward_checking(board, new_domains):
                return True

        # Undo assignment and try next value
        board[row][col] = 0

    return False


def sudoku_solver(board):
    # Initialize domains for all unassigned cells
    domains = {}
    for i in range(9):
        for j in range(9):
            if board[i][j] == 0:
                domains[(i, j)] = get_domain(board, i, j)
    # print(domains, "domains assigned")
    print("Initial board:")
    print_board(board)
    if not forward_checking(board, domains):
        print("No solution exists.")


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
    sudoku_solver(puzzle)
    t2 = time.time()
    print(f"Time taken: {t2 - t1} seconds")

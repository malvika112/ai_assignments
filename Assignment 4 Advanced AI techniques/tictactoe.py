# Basic Tic-Tac-Toe rules.
# The search algorithms need some problem to search on, so they use these functions.
# The board is a list of 9 items: 'X', 'O' or ' '
# Positions are numbered 0 to 8, row by row:
#   0 1 2
#   3 4 5
#   6 7 8
# X plays first and tries to MAXIMIZE the score. O tries to MINIMIZE it.

LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8),   
         (0, 3, 6), (1, 4, 7), (2, 5, 8),   
         (0, 4, 8), (2, 4, 6)]             

def new_board():
    return [' '] * 9


def whose_turn(board):
    # X goes first, so if both have the same number of marks it is X's turn
    if board.count('X') == board.count('O'):
        return 'X'
    return 'O'


def moves(board):
    # all empty positions
    return [i for i in range(9) if board[i] == ' ']


def make_move(board, move):
    # returns a NEW board, the old one is not changed
    new = board[:]
    new[move] = whose_turn(board)
    return new


def winner(board):
    for a, b, c in LINES:
        if board[a] != ' ' and board[a] == board[b] == board[c]:
            return board[a]
    return None


def game_over(board):
    return winner(board) is not None or ' ' not in board


def score(board):
    # only meant for finished games: +1 X wins, -1 O wins, 0 draw
    w = winner(board)
    if w == 'X':
        return 1
    if w == 'O':
        return -1
    return 0


def heuristic(board):
    # estimate for an unfinished board
    value = 0
    for line in LINES:
        marks = [board[i] for i in line]
        if 'O' not in marks:
            value += 1
        if 'X' not in marks:
            value -= 1
    return value


def show(board):
    for r in range(3):
        print(' '.join(board[r * 3:r * 3 + 3]).replace(' ', '.'))
    print()

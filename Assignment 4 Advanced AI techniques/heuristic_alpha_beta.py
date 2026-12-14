# Heuristic Alpha-Beta search
#
# Alpha-beta that only looks a fixed number of moves ahead (the depth).
# When the depth runs out and the game is not finished, we guess the value of
# the board using the heuristic function from tictactoe.py.
# This is needed for big games where we cannot search to the end.

import math
from tictactoe import (moves, make_move, whose_turn, game_over, score,heuristic)
nodes_visited = 0   # how many boards we looked at (used in the tests)
# A finished game must be worth more than any heuristic guess.
# The guess for Tic-Tac-Toe is between -8 and 8, so 100 is plenty.
WIN_VALUE = 100

def heuristic_alpha_beta(board, depth, alpha=-math.inf, beta=math.inf):
    """Estimated value of the board, looking `depth` moves ahead."""
    global nodes_visited
    nodes_visited += 1
    if game_over(board):
        # adding depth makes quick wins better than slow wins
        return score(board) * (WIN_VALUE + depth)
    if depth == 0:
        return heuristic(board)   
    if whose_turn(board) == 'X':
        best = -math.inf
        for m in moves(board):
            value = heuristic_alpha_beta(make_move(board, m), depth - 1, alpha, beta)
            best = max(best, value)
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best
    else:
        best = math.inf
        for m in moves(board):
            value = heuristic_alpha_beta(make_move(board, m), depth - 1, alpha, beta)
            best = min(best, value)
            beta = min(beta, best)
            if alpha >= beta:
                break
        return best

def best_move(board, depth):
    """Returns the best move when looking `depth` moves ahead."""
    player = whose_turn(board)
    alpha = -math.inf
    beta = math.inf
    best = None
    best_value = None
    for m in moves(board):
        value = heuristic_alpha_beta(make_move(board, m), depth - 1, alpha, beta)
        if best_value is None:
            better = True
        elif player == 'X':
            better = value > best_value
        else:
            better = value < best_value
        if better:
            best = m
            best_value = value
        if player == 'X':
            alpha = max(alpha, best_value)
        else:
            beta = min(beta, best_value)
    return best

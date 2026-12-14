# Alpha-Beta search
#
# Same answer as minimax but faster, because it stops looking at moves that
# cannot change the result.
#   alpha = best value X is already sure to get on this path
#   beta  = best value O is already sure to get on this path
# If alpha >= beta, the player above will never let the game reach this board,
# so the remaining moves can be skipped.

import math
from tictactoe import moves, make_move, whose_turn, game_over, score
nodes_visited = 0   # how many boards we looked at (used in the tests)

def alpha_beta(board, alpha=-math.inf, beta=math.inf):
    """Value of the board with perfect play: 1 = X wins, -1 = O wins, 0 = draw."""
    global nodes_visited
    nodes_visited += 1
    if game_over(board):
        return score(board)
    if whose_turn(board) == 'X':
        best = -math.inf
        for m in moves(board):
            value = alpha_beta(make_move(board, m), alpha, beta)
            best = max(best, value)
            alpha = max(alpha, best)
            if alpha >= beta:
                break           
        return best
    else:
        best = math.inf
        for m in moves(board):
            value = alpha_beta(make_move(board, m), alpha, beta)
            best = min(best, value)
            beta = min(beta, best)
            if alpha >= beta:
                break           
        return best


def best_move(board):
    """Returns the best move for the player whose turn it is."""
    player = whose_turn(board)
    alpha = -math.inf
    beta = math.inf
    best = None
    best_value = None
    for m in moves(board):
        value = alpha_beta(make_move(board, m), alpha, beta)
        if best_value is None:
            better = True
        elif player == 'X':
            better = value > best_value
        else:
            better = value < best_value
        if better:
            best = m
            best_value = value
        # keep the window updated at the top level too
        if player == 'X':
            alpha = max(alpha, best_value)
        else:
            beta = min(beta, best_value)
    return best

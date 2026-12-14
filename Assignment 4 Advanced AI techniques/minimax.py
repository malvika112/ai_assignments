# Minimax search
#
# Idea: X wants the biggest score, O wants the smallest score. We look at every
# possible way the game can continue and assume both players play perfectly.

from tictactoe import moves, make_move, whose_turn, game_over, score

nodes_visited = 0   # how many boards we looked at (used in the tests)


def minimax(board):
    """Value of the board with perfect play: 1 = X wins, -1 = O wins, 0 = draw."""
    global nodes_visited
    nodes_visited += 1

    # game finished, so just return the result
    if game_over(board):
        return score(board)

    # find the value of every possible move
    values = []
    for m in moves(board):
        values.append(minimax(make_move(board, m)))

    # X picks the biggest value, O picks the smallest
    if whose_turn(board) == 'X':
        return max(values)
    else:
        return min(values)


def best_move(board):
    """Returns the best move for the player whose turn it is."""
    player = whose_turn(board)
    best = None
    best_value = None

    for m in moves(board):
        value = minimax(make_move(board, m))
        if best_value is None:
            better = True
        elif player == 'X':
            better = value > best_value
        else:
            better = value < best_value

        if better:
            best = m
            best_value = value
    return best

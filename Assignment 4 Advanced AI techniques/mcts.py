# Monte-Carlo Tree Search (MCTS)
#
# Instead of looking at every move, we play many random games and keep track of
# which moves lead to more wins. Each loop does 4 steps:
#   1. Selection       - walk down the tree choosing the most promising child
#   2. Expansion       - add one new child to the tree
#   3. Simulation      - play random moves until the game ends
#   4. Backpropagation - update wins and visits on the way back up
# At the end we choose the move that was visited the most.

import math
import random
from tictactoe import moves, make_move, whose_turn, game_over, score

class Node:
    def __init__(self, board, parent=None, move=None):
        self.board = board
        self.parent = parent
        self.move = move                
        self.children = []
        self.untried = [] if game_over(board) else moves(board)
        self.visits = 0
        self.wins = 0                    # counts for the player who made `move`
        # the player who made the move into this board
        if whose_turn(board) == 'X':
            self.just_moved = 'O'
        else:
            self.just_moved = 'X'


def uct_value(child, parent_visits, c=1.4):
    # average wins (exploitation) + bonus for rarely visited children (exploration)
    return child.wins / child.visits + c * math.sqrt(math.log(parent_visits) / child.visits)

def random_playout(board):
    # play random moves until the game is over, return the score (1, -1 or 0)
    while not game_over(board):
        board = make_move(board, random.choice(moves(board)))
    return score(board)

def mcts_search(board, iterations=1000):
    """Runs MCTS and returns the root node (so the statistics can be checked)."""
    root = Node(board)
    for _ in range(iterations):
        node = root
        # 1. selection: go down while the node is fully expanded
        while not node.untried and node.children:
            node = max(node.children, key=lambda ch: uct_value(ch, node.visits))
        # 2. expansion: add one new child
        if node.untried:
            m = random.choice(node.untried)
            node.untried.remove(m)
            child = Node(make_move(node.board, m), parent=node, move=m)
            node.children.append(child)
            node = child
        # 3. simulation: random game from here
        result = random_playout(node.board)
        # 4. backpropagation: win = 1, draw = 0.5, loss = 0
        while node is not None:
            node.visits += 1
            if result == 0:
                node.wins += 0.5
            elif (result == 1 and node.just_moved == 'X') or \
                 (result == -1 and node.just_moved == 'O'):
                node.wins += 1
            node = node.parent
    return root

def mcts(board, iterations=1000):
    """Returns the move that MCTS thinks is best."""
    if len(moves(board)) == 1:
        return moves(board)[0]
    root = mcts_search(board, iterations)
    best_child = max(root.children, key=lambda ch: ch.visits)
    return best_child.move

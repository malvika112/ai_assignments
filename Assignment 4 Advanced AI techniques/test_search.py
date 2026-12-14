# Test cases for the four search algorithms.

import random
import unittest
import tictactoe
import minimax
import alpha_beta
import heuristic_alpha_beta
import mcts
from tictactoe import new_board, make_move, moves, game_over, whose_turn

def make(text):
    # turns a string like "XX.OO...." into a board ('.' means empty)
    return [' ' if ch == '.' else ch for ch in text]


def random_boards(how_many, seed):
    # random unfinished boards, used to compare the algorithms with each other
    rng = random.Random(seed)
    boards = []
    while len(boards) < how_many:
        board = new_board()
        for _ in range(rng.randint(2, 7)):
            if game_over(board):
                break
            board = make_move(board, rng.choice(moves(board)))
        if not game_over(board):
            boards.append(board)
    return boards


def play_game(player_x, player_o):
    # each player is a function: board -> move. Returns 1, -1 or 0.
    board = new_board()
    while not game_over(board):
        if whose_turn(board) == 'X':
            board = make_move(board, player_x(board))
        else:
            board = make_move(board, player_o(board))
    return tictactoe.score(board)


def random_player(board):
    return random.choice(moves(board))



# Tic-Tac-Toe helper functions
class TestRules(unittest.TestCase):
    def test_x_goes_first_then_players_alternate(self):
        board = new_board()
        self.assertEqual(whose_turn(board), 'X')
        board = make_move(board, 4)
        self.assertEqual(whose_turn(board), 'O')

    def test_make_move_does_not_change_old_board(self):
        board = new_board()
        make_move(board, 0)
        self.assertEqual(board, new_board())

    def test_all_eight_lines_are_wins(self):
        for line in tictactoe.LINES:
            board = new_board()
            for i in line:
                board[i] = 'X'
            self.assertEqual(tictactoe.winner(board), 'X')

    def test_draw(self):
        board = make("XOXXOOOXX")
        self.assertEqual(tictactoe.winner(board), None)
        self.assertTrue(game_over(board))
        self.assertEqual(tictactoe.score(board), 0)

    def test_o_win_score(self):
        self.assertEqual(tictactoe.score(make("OOOXX.X..")), -1)

# Minimax
class TestMinimax(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # solve the empty board once (takes about a second)
        minimax.nodes_visited = 0
        cls.empty_value = minimax.minimax(new_board())
        cls.empty_nodes = minimax.nodes_visited

    def test_empty_board_is_a_draw(self):
        self.assertEqual(self.empty_value, 0)

    def test_number_of_nodes(self):
        # the full Tic-Tac-Toe game tree has 549,946 nodes
        self.assertEqual(self.empty_nodes, 549946)

    def test_finished_games(self):
        self.assertEqual(minimax.minimax(make("XXXOO....")), 1)
        self.assertEqual(minimax.minimax(make("OOOXX.X..")), -1)
        self.assertEqual(minimax.minimax(make("XOXXOOOXX")), 0)

    def test_x_takes_winning_move(self):
        self.assertEqual(minimax.best_move(make("XX.OO....")), 2)

    def test_o_takes_winning_move(self):
        # O to move, position 5 wins (X also threatens position 2)
        self.assertEqual(minimax.best_move(make("XX.OO.X..")), 5)

    def test_x_blocks_o(self):
        board = make("OO.X....X")          # X to move, O threatens position 2
        self.assertEqual(minimax.best_move(board), 2)

    def test_not_blocking_loses(self):
        # every other move for X lets O win, so the value must be -1
        board = make("OO.X....X")
        for m in moves(board):
            if m != 2:
                self.assertEqual(minimax.minimax(make_move(board, m)), -1)

    def test_o_blocks_x(self):
        self.assertEqual(minimax.best_move(make("XX..O....")), 2)

    def test_corner_then_edge_is_won_for_x(self):
        self.assertEqual(minimax.minimax(make("XO.......")), 1)

    def test_perfect_players_draw(self):
        result = play_game(minimax.best_move, minimax.best_move)
        self.assertEqual(result, 0)

# Alpha-Beta
class TestAlphaBeta(unittest.TestCase):
    def test_empty_board_is_a_draw(self):
        self.assertEqual(alpha_beta.alpha_beta(new_board()), 0)

    def test_same_value_as_minimax(self):
        for board in random_boards(40, seed=1):
            self.assertEqual(alpha_beta.alpha_beta(board), minimax.minimax(board))

    def test_same_best_move_as_minimax(self):
        for board in random_boards(40, seed=2):
            self.assertEqual(alpha_beta.best_move(board), minimax.best_move(board))

    def test_visits_fewer_nodes_than_minimax(self):
        minimax.nodes_visited = 0
        minimax.minimax(new_board())
        alpha_beta.nodes_visited = 0
        alpha_beta.alpha_beta(new_board())
        self.assertLess(alpha_beta.nodes_visited, minimax.nodes_visited / 5)

    def test_takes_winning_move(self):
        self.assertEqual(alpha_beta.best_move(make("XX.OO....")), 2)
        self.assertEqual(alpha_beta.best_move(make("XX.OO.X..")), 5)

    def test_blocks(self):
        self.assertEqual(alpha_beta.best_move(make("XX..O....")), 2)
        self.assertEqual(alpha_beta.best_move(make("OO.X....X")), 2)

    def test_finished_game(self):
        self.assertEqual(alpha_beta.alpha_beta(make("OOOXX.X..")), -1)

    def test_never_loses_to_random_player(self):
        random.seed(5)
        for _ in range(10):
            self.assertGreaterEqual(play_game(alpha_beta.best_move, random_player), 0)
            self.assertLessEqual(play_game(random_player, alpha_beta.best_move), 0)

# Heuristic Alpha-Beta
class TestHeuristicAlphaBeta(unittest.TestCase):
    def test_depth_zero_gives_heuristic(self):
        board = make("X...O....")
        self.assertEqual(heuristic_alpha_beta.heuristic_alpha_beta(board, 0),
                         tictactoe.heuristic(board))

    def test_win_is_worth_more_than_any_guess(self):
        value = heuristic_alpha_beta.heuristic_alpha_beta(make("XXXOO...."), 3)
        self.assertGreater(value, 8)         # the heuristic is never above 8

    def test_loss_is_negative(self):
        value = heuristic_alpha_beta.heuristic_alpha_beta(make("OOOXX.X.."), 3)
        self.assertLess(value, -8)

    def test_takes_winning_move(self):
        self.assertEqual(heuristic_alpha_beta.best_move(make("XX.OO...."), 3), 2)

    def test_o_takes_winning_move(self):
        self.assertEqual(heuristic_alpha_beta.best_move(make("XX.OO.X.."), 3), 5)

    def test_blocks(self):
        self.assertEqual(heuristic_alpha_beta.best_move(make("XX..O...."), 2), 2)
        self.assertEqual(heuristic_alpha_beta.best_move(make("OO.X....X"), 2), 2)

    def test_prefers_the_faster_win(self):
        # X wins right now at 7. Playing 0 or 8 also wins, but only later, and
        # 0 comes first in the move order. Without the depth bonus the code
        # would wrongly choose 0.
        board = make(".XOOX....")
        self.assertEqual(minimax.minimax(make_move(board, 0)), 1)   # slow win exists
        self.assertEqual(heuristic_alpha_beta.best_move(board, 9), 7)

    def test_full_depth_gives_same_result_as_minimax(self):
        # with enough depth to reach the end of the game, only the sign matters
        for board in random_boards(30, seed=3):
            value = heuristic_alpha_beta.heuristic_alpha_beta(board, 9)
            expected = minimax.minimax(board)
            sign = (value > 0) - (value < 0)
            self.assertEqual(sign, expected)

    def test_smaller_depth_visits_fewer_nodes(self):
        heuristic_alpha_beta.nodes_visited = 0
        heuristic_alpha_beta.heuristic_alpha_beta(new_board(), 3)
        small = heuristic_alpha_beta.nodes_visited
        heuristic_alpha_beta.nodes_visited = 0
        heuristic_alpha_beta.heuristic_alpha_beta(new_board(), 9)
        big = heuristic_alpha_beta.nodes_visited
        self.assertLess(small, big)

    def test_opening_move_is_the_centre(self):
        self.assertEqual(heuristic_alpha_beta.best_move(new_board(), 3), 4)

    def test_never_loses_to_random_player(self):
        random.seed(6)
        x_player = lambda b: heuristic_alpha_beta.best_move(b, 4)
        for _ in range(10):
            self.assertGreaterEqual(play_game(x_player, random_player), 0)
            self.assertLessEqual(play_game(random_player, x_player), 0)


# Monte-Carlo Tree Search
class TestMCTS(unittest.TestCase):
    def test_finds_winning_move_for_x(self):
        random.seed(1)
        self.assertEqual(mcts.mcts(make("XX.OO...."), 2000), 2)

    def test_finds_winning_move_for_o(self):
        random.seed(1)
        self.assertEqual(mcts.mcts(make("XX.OO.X.."), 2000), 5)

    def test_blocks_x(self):
        random.seed(1)
        self.assertEqual(mcts.mcts(make("XX..O...."), 3000), 2)

    def test_blocks_o(self):
        random.seed(1)
        self.assertEqual(mcts.mcts(make("OO.X....X"), 3000), 2)

    def test_returns_a_legal_move(self):
        random.seed(2)
        board = make("X...O....")
        self.assertIn(mcts.mcts(board, 200), moves(board))

    def test_only_one_move_left(self):
        self.assertEqual(mcts.mcts(make("XOXXOOOX."), 10), 8)

    def test_visits_add_up_to_iterations(self):
        random.seed(3)
        root = mcts.mcts_search(make("X...O...."), 500)
        self.assertEqual(root.visits, 500)
        self.assertEqual(sum(child.visits for child in root.children), 500)

    def test_same_seed_gives_same_move(self):
        board = make("X...O....")
        random.seed(42)
        first = mcts.mcts(board, 800)
        random.seed(42)
        second = mcts.mcts(board, 800)
        self.assertEqual(first, second)

    def test_winning_move_has_best_win_rate(self):
        random.seed(4)
        root = mcts.mcts_search(make("XX.OO...."), 2000)
        rates = {ch.move: ch.wins / ch.visits for ch in root.children}
        self.assertEqual(max(rates, key=rates.get), 2)
        self.assertAlmostEqual(rates[2], 1.0)    # move 2 always wins

    def test_does_not_lose_to_random_player(self):
        random.seed(7)
        player = lambda b: mcts.mcts(b, 1000)
        for _ in range(5):
            self.assertGreaterEqual(play_game(player, random_player), 0)
            self.assertLessEqual(play_game(random_player, player), 0)


# All four together
class TestAllAlgorithms(unittest.TestCase):
    def test_same_move_on_clear_positions(self):
        random.seed(1)
        cases = [("XX.OO....", 2), ("XX..O....", 2), ("XX.OO.X..", 5)]
        for text, expected in cases:
            board = make(text)
            self.assertEqual(minimax.best_move(board), expected)
            self.assertEqual(alpha_beta.best_move(board), expected)
            self.assertEqual(heuristic_alpha_beta.best_move(board, 9), expected)
            self.assertEqual(mcts.mcts(board, 3000), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)

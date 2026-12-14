# Demo and benchmark script for Minimax, Alpha-Beta, Heuristic Alpha-Beta, and MCTS
# Run with: python3 run_demo.py

import random
import time

import alpha_beta
import heuristic_alpha_beta
import mcts
import minimax
from tictactoe import make_move, new_board, show, whose_turn


def format_board(text):
    return [" " if ch == "." else ch for ch in text]


def run_empty_board_benchmarks():
    print("=" * 72)
    print("1. EMPTY BOARD BENCHMARK (X to move)")
    print("=" * 72)
    print(f"{'Algorithm':<32} | {'Value':>6} | {'Move':>6} | {'Nodes / Sims':>14} | {'Time (s)':>8}")
    print("-" * 72)

    # 1. Minimax
    board = new_board()
    minimax.nodes_visited = 0
    t0 = time.perf_counter()
    val = minimax.minimax(board)
    dt = time.perf_counter() - t0
    print(f"{'Minimax':<32} | {val:>6} | {'-':>6} | {minimax.nodes_visited:>14,} | {dt:>8.4f}")

    # 2. Alpha-Beta
    alpha_beta.nodes_visited = 0
    t0 = time.perf_counter()
    val = alpha_beta.alpha_beta(board)
    dt = time.perf_counter() - t0
    print(f"{'Alpha-Beta':<32} | {val:>6} | {'-':>6} | {alpha_beta.nodes_visited:>14,} | {dt:>8.4f}")

    # 3. Heuristic Alpha-Beta (depths 3, 5, 9)
    for depth in (3, 5, 9):
        heuristic_alpha_beta.nodes_visited = 0
        t0 = time.perf_counter()
        val = heuristic_alpha_beta.heuristic_alpha_beta(board, depth)
        move = heuristic_alpha_beta.best_move(board, depth)
        dt = time.perf_counter() - t0
        label = f"Heuristic Alpha-Beta (depth={depth})"
        print(f"{label:<32} | {val:>6} | {move:>6} | {heuristic_alpha_beta.nodes_visited:>14,} | {dt:>8.4f}")

    # 4. MCTS (5000 iterations)
    random.seed(42)
    t0 = time.perf_counter()
    move = mcts.mcts(board, iterations=5000)
    dt = time.perf_counter() - t0
    print(f"{'MCTS (5000 iterations)':<32} | {'-':>6} | {move:>6} | {'5,000 sims':>14} | {dt:>8.4f}")
    print()


def run_tactical_demo():
    print("=" * 72)
    print("2. TACTICAL POSITION DEMO")
    print("=" * 72)

    # Board: X threatens 2 (top row), O has played 3 and 4
    board = format_board("XX.OO....")
    print(f"Board state (Turn: {whose_turn(board)}):")
    show(board)

    random.seed(42)
    print("Chosen best move (index 0-8):")
    print(f"  Minimax              : {minimax.best_move(board)}")
    print(f"  Alpha-Beta           : {alpha_beta.best_move(board)}")
    print(f"  Heuristic Alpha-Beta : {heuristic_alpha_beta.best_move(board, depth=4)}")
    print(f"  MCTS (2000 iters)    : {mcts.mcts(board, iterations=2000)}")

    after = make_move(board, alpha_beta.best_move(board))
    print("\nBoard after optimal move:")
    show(after)


if __name__ == "__main__":
    run_empty_board_benchmarks()
    run_tactical_demo()
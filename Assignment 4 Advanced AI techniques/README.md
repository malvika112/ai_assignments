# Game Search Algorithms: Minimax, Alpha-Beta, Heuristic Alpha-Beta and MCTS

## 1. Introduction

This project implements four search techniques used for two-player games:

1. Minimax search
2. Alpha-Beta search
3. Heuristic Alpha-Beta search
4. Monte-Carlo Tree Search (MCTS)

A search algorithm needs a problem to work on, so I used **Tic-Tac-Toe**. The game is small enough that minimax can check every possible game, which means the answers of the other algorithms can be compared with a result that is known to be correct.

## 2. Files

| File | Description |
|------|-------------|
| `minimax.py` | Minimax search |
| `alpha_beta.py` | Alpha-Beta search |
| `heuristic_alpha_beta.py` | Depth-limited Alpha-Beta with a heuristic function |
| `mcts.py` | Monte-Carlo Tree Search |
| `tictactoe.py` | Basic Tic-Tac-Toe rules used by the searches (moves, winner, score, heuristic) |
| `test_search.py` | Test cases for everything above |
| `README.md` | This file |

## 3. How to run

Only Python 3 is needed. No extra libraries.

Run all the tests:

```
python -m unittest test_search -v
```

Use the algorithms in your own code:

```python
from tictactoe import new_board, make_move, show
import minimax, alpha_beta, heuristic_alpha_beta, mcts

board = new_board()
board = make_move(board, 4)            # X plays the centre

print(minimax.best_move(board))
print(alpha_beta.best_move(board))
print(heuristic_alpha_beta.best_move(board, 4))   # looks 4 moves ahead
print(mcts.mcts(board, 2000))                     # 2000 random simulations
```

## 4. Representation

- The board is a list of 9 items: `'X'`, `'O'` or `' '`, numbered row by row (0 to 8).
- X plays first and is the **MAX** player. O is the **MIN** player.
- Score of a finished game: `+1` X wins, `-1` O wins, `0` draw.

## 5. Algorithms

### 5.1 Minimax

Minimax assumes both players play perfectly. X chooses the move with the biggest value and O chooses the move with the smallest value. The algorithm tries every possible game until it reaches the end and passes the results back up.

```
minimax(board):
    if game over: return score
    values = minimax of every possible next board
    if X's turn: return max(values)
    else:        return min(values)
```

It always gives the correct answer, but it checks every board. Tic-Tac-Toe from an empty board has 549,946 of them.

### 5.2 Alpha-Beta

Alpha-Beta gives the same answer as minimax but skips moves that cannot change the result.

- `alpha` is the best value X is already sure to get.
- `beta` is the best value O is already sure to get.

If `alpha >= beta`, the player higher up in the tree would never choose this branch, so the remaining moves are not checked. This is called a cutoff.

### 5.3 Heuristic Alpha-Beta

For big games the search cannot reach the end, so this version stops after a fixed number of moves (the depth). At that point it guesses the value of the board with a heuristic function.

- **Heuristic used:** number of lines where X can still win minus number of lines where O can still win.
- **Finished games are worth 100 plus the remaining depth.** The guess is never above 8, so a real win or loss always counts more than a guess. Adding the depth also makes a quick win better than a slow win.

### 5.4 Monte-Carlo Tree Search

MCTS plays many random games and slowly learns which moves work best. One loop does four steps:

1. **Selection:** go down the tree choosing the best child by the UCT formula.
2. **Expansion:** add a new child node.
3. **Simulation:** play random moves until the game ends.
4. **Backpropagation:** update visits and wins on the way back to the root.

The UCT formula is `wins / visits + 1.4 * sqrt(ln(parent visits) / visits)`. The first part prefers moves that win often. The second part encourages trying moves that were visited only a few times.

A win counts as 1, a draw as 0.5 and a loss as 0, from the point of view of the player who made the move. After all the iterations, the move visited the most is chosen.

## 6. Test cases

`test_search.py` has 45 tests, all passing.

| Group | Tests | What is checked |
|-------|------:|-----------------|
| Game rules | 5 | X starts, players alternate, a move does not change the old board, all 8 winning lines, draw, O win |
| Minimax | 10 | Empty board is a draw, exactly 549,946 nodes, finished games, X and O take a winning move, both players block, every non-blocking move loses, corner-then-edge is a win for X, perfect players draw |
| Alpha-Beta | 8 | Same value and same best move as minimax on 40 random boards each, far fewer nodes than minimax, wins, blocks, never loses to a random player |
| Heuristic Alpha-Beta | 11 | Depth 0 returns the heuristic, wins and losses beat any guess, takes wins, blocks, prefers the faster win, same result as minimax at full depth, less depth means fewer nodes, opening move is the centre, never loses to a random player |
| MCTS | 10 | Finds wins for X and O, blocks, returns a legal move, handles one move left, visits add up to the iterations, same seed gives same move, winning move has a 100 percent win rate, does not lose to a random player |
| All together | 1 | All four algorithms choose the same move on clear positions |

### Why I trust the tests

- **Known answer.** Minimax proves Tic-Tac-Toe is a draw and visits exactly 549,946 boards, which is the known size of the game tree.
- **Comparison.** Alpha-Beta is compared with minimax on 40 random boards for both the value and the move. If pruning removed a branch it should not have, this would fail.
- **Both players.** Most tests are done once for X and once for O, because mistakes with signs often show up on only one side.
- **Deliberate bugs.** I broke the code on purpose in a copy to check that the tests notice. All 7 bugs were detected:

| Bug added | Detected |
|-----------|----------|
| Minimax: X picks the smallest value | Yes |
| Alpha-Beta: stops after the first move | Yes |
| Alpha-Beta: alpha is never updated | Yes |
| Heuristic: no bonus for faster wins | Yes |
| Heuristic: sign of a finished game flipped | Yes |
| MCTS: returns the least visited move | Yes |
| MCTS: win given to the wrong player | Yes |

The "no bonus for faster wins" bug was not detected at first. My original test position let the quick win come first in the move order, so the test passed either way. I replaced it with a position where a slower win comes first, and it is now detected.

## 7. Results

Solving the empty board:

| Algorithm | Value | Move | Boards looked at | Time (s) |
|-----------|------:|-----:|-----------------:|---------:|
| Minimax | 0 | - | 549,946 | 0.58 |
| Alpha-Beta | 0 | - | 18,297 | 0.02 |
| Heuristic Alpha-Beta, depth 3 | 3 | 4 | 163 | under 0.01 |
| Heuristic Alpha-Beta, depth 5 | 3 | 4 | 1,692 | under 0.01 |
| Heuristic Alpha-Beta, depth 9 | 0 | 0 | 20,866 | 0.03 |
| MCTS, 5000 iterations | - | 4 | 5,000 simulations | 0.06 |

Times were measured on my machine and will differ on yours.

Observations:

- Minimax and Alpha-Beta both find that the game is a draw, but Alpha-Beta looks at about 30 times fewer boards.
- At depth 9 the heuristic search reaches the end of the game, so it returns 0 like minimax. With a smaller depth it returns a guess (3) and prefers the centre square, which is a good first move.
- MCTS also chose the centre. It only samples random games, so unlike minimax it does not prove the result and can be wrong if it has too few iterations.

## 8. Limitations

- Everything is tested only on Tic-Tac-Toe. The search logic is the same for other two-player games, but each game would need its own rules and heuristic.
- The heuristic is simple. In a larger game its quality would decide how well the search plays.
- MCTS uses fully random simulations and a fixed number of iterations, so its results vary unless the random seed is fixed.
- No transposition table is used, so the same board reached by different move orders is searched again.

## 9. References

- Russell, S. and Norvig, P. Artificial Intelligence: A Modern Approach, chapter on adversarial search.
- Kocsis, L. and Szepesvari, C. (2006). Bandit Based Monte-Carlo Planning (the UCT formula).
- Browne, C. et al. (2012). A Survey of Monte Carlo Tree Search Methods.

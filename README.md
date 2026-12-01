# Developing and Evaluating a Chess AI using Mini-max and Alpha-Beta Pruning

## Short description of the project
For our project, we plan to develop a chess-playing artificial intelligence capable of selecting the best move from a given chess position. The primary goal will be to implement the Mini-Max algorithm with Alpha-Beta pruning and evaluate our best move while utilizing pruning to improve efficiency of searching through the chess game tree.
Our Chess AI will generate legal moves from the current board position and game state and possibly attempt to search ahead to determine which move produces the best expected outcome. Since completely searching a game tree of chess is computationally infeasible, Alpha-Beta pruning will be used alongside a depth limit to eliminate branches that cannot influence the final decision.
The program will use a heuristic evaluation function to estimate the strength of board positions when the search reaches its depth limit. A basic evaluation function based primarily on material value will first be implemented, with the goal of creating an enhanced version that considers additional chess concepts such as piece position, king safety, mobility and pawn structure.
Our intention is not to recreate the stockfish engine one to one, but rather to investigate and study how a classical AI search algorithm performs on chess and how its decisions compare with those of a modern chess engine as a benchmark. Then showing how each of the different tactics affects the results and the speed of the algorithms.

## Programming language to be used
The project will primarily be implemented using Python. If a front-end is needed for any future deployment case we may utilize HTML/CSS/Javascript, and if we have enough time we can incorporate the React library, for any potential user interfaces so that users can view the board and play a game of chess.
We plan to use the python-chess library to help us represent the chess board, detect checks/checkmates, generate legal moves and to help us benchmark our AI with Stockfish for evaluation.

## Algorithms to be used
The primary algorithms and techniques to be used in the project will be:
  - Max Algorithm: To search possible future moves while assuming that both players attempt to make the optimal decision.
  - Alpha-Beta Pruning: To improve our search algorithm by eliminating branches from the search tree that will not affect the final decision.
  - Depth-Limited Search: Limits how far the AI searches because the chess game tree will be too large to evaluate.
  - Heuristic Evaluation Function: Estimate the value of a chess piece and position when the search depth limit is reached.
  - Move ordering: Potential best moves may be sorted to the top to be searched first so that alpha-beta pruning can begin on those trees instead of the possible worst.
Our evaluation function may consider factors including material advantage, piece-square positioning, king safety, mobility, pawn structure, and checkmate/stalemate.
## Datasets, if used
We may use the open-source datasets of chess evaluations and games from Lichess that are hosted on Hugging Face (chess-position-evaluation and standard-chess-games) that is in Forsyth-Edwards notation to help with our benchmarks if we feel it is needed.

## If you’re using open-source code or other codes available online, list which ones
We will be planning to use the following open-source libraries:
  - python-chess: An open-source Python chess library that will handle all of the chess game logic such as board representation, legal move generation, and chess rules. This will allow us to primarily focus on the chess AI aspect.
  - Stockfish: An open-source chess engine that will be used only as a benchmark for comparison with our AI.
  - Simplified Evaluation Function (Tomasz Michniewski, Chess Programming Wiki): the piece-square table values and the endgame rule in `ai/evaluation.py` are taken from https://www.chessprogramming.org/Simplified_Evaluation_Function

The Mini-max algorithm, Alpha-beta pruning implementation, heuristic evaluation function, and performance analysis will be implemented by our group.

# Project Setup Guide

This project uses Python virtual environments and `pip` with a `requirements.txt` file to manage dependencies.

Each team member should create their own local virtual environment. Do **not** commit the `.venv` folder to GitHub.

---

## Prerequisites

Make sure Python 3 is installed on your computer. Pref >=3.14 (3.13 also works; the current code was tested with it).

You can check your Python version with:

```bash
python --version
```

If that does not work on macOS, try:

```bash
python3 --version
```

---

# Windows Setup

## 1. Clone the repository


```bash
git clone https://github.com/arocegue/chess-ai.git
cd chess-ai
```

## 2. Create a virtual environment

```bash
python -m venv .venv
```

This creates a local `.venv` folder containing an isolated Python environment for the project.

## 3. Activate the virtual environment

### PowerShell

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell says running scripts is disabled, see [Troubleshooting](#troubleshooting).

### Command Prompt

```cmd
.venv\Scripts\activate
```

### Bash

```bash
source .venv/Scripts/activate
```

After activation, your terminal should show something similar to:

```text
(.venv)
```

## 4. Install project dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 5. Run the application

```bash
python app.py
```


If the Flask server starts successfully, open the address shown in the terminal, typically:

```text
http://127.0.0.1:5000
```

## 6. Deactivate the virtual environment when finished

```bash
deactivate
```

---

# macOS Setup

## 1. Clone the repository

```bash
git clone https://github.com/arocegue/chess-ai.git
cd chess-ai
```


## 2. Create a virtual environment

```bash
python3 -m venv .venv
```

## 3. Activate the virtual environment

```bash
source .venv/bin/activate
```

After activation, your terminal should show something similar to:

```text
(.venv)
```

## 4. Install project dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 5. Run the application

```bash
python app.py
```

If the Flask server starts successfully, open the address shown in the terminal, typically:

```text
http://127.0.0.1:5000
```

## 6. Deactivate the virtual environment when finished

```bash
deactivate
```

---

# Running the Project

Run every command below from the repository root (the `chess-ai` folder that contains `app.py`), with the virtual environment activated.

## Play against the AI

```bash
python app.py
```

Then open http://127.0.0.1:5000 in your browser. Stop the server with `Ctrl+C`.

Choose a mode at the top of the page:

- **Play Against AI**: pick your colour under *You Play* and the AI answers each move automatically. *Undo Move* takes back your move and the AI's reply.
- **Local Multiplayer**: two people share the board; the AI stays out.
- **Analyze Position**: after every move, the AI's suggested move is highlighted in blue.

Click a piece to see its legal moves, then click a highlighted square to move.

*Engine Settings* control how the AI searches:

| Setting | Options | Notes |
| --- | --- | --- |
| Search Algorithm | Minimax, Alpha-Beta | Alpha-Beta gives the same moves much faster. Minimax is limited to depth 3. |
| Evaluation Function | Material Only, Material + Position | Material + Position also uses piece-square tables. |
| Search Depth | 1 to 5 plies | Alpha-Beta at depth 4 usually takes under a second per move; depth 5 can take 15-20 s. |
| Quiescence search | on / off | Keeps searching captures past the depth limit. Off shows the horizon effect. |

*Find Best Move* shows the AI's suggestion in any mode without playing it. *Load Position* sets up any position from a FEN string.

## Run the tests

```bash
python -m pytest
```

This runs all tests in `tests/` (about 30 seconds). To run one file:

```bash
python -m pytest tests/test_alpha_beta.py
```

## Compare minimax and alpha-beta

```bash
python -m benchmark.compare_search
```

For three test positions, this prints the move each search chose, its score, how many positions it searched and how long it took, and checks that all searches agree on the score.

```bash
python -m benchmark.compare_search 4                # depths 1-4 (about a minute)
python -m benchmark.compare_search 2 --quiescence   # with quiescence search on
```

Quiescence search is off by default in this script, so the table compares the search algorithms themselves. With it on, plain minimax gets very slow, so keep the depth at 2 or below.

## Get a move from the command line

```bash
python -m ai.alpha_beta 4
python -m ai.alpha_beta 3 "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"
python -m ai.minimax 3
```

The number is the search depth. Add a FEN string in quotes to analyze a position other than the starting one.

## Use the AI from Python

```python
import chess
from ai.alpha_beta import find_best_move
from ai.evaluation import static_material

board = chess.Board()
move, score, stats = find_best_move(board, 4)
print(board.san(move), score, stats["nodes"])

# The same search with the basic (material only) evaluation and no quiescence search.
# Every opening move scores 0 with material only, so this one just plays the first move it finds (Nh3).
move, score, stats = find_best_move(board, 3, evaluate=static_material, use_quiescence=False)
```

`score` is in centipawns (100 = one pawn) from White's point of view. `ai.minimax.find_best_move` takes the same arguments, except `use_move_ordering`.

## Project layout

| Path | Contents |
| --- | --- |
| `app.py` | Flask web app and its JSON API |
| `ai/minimax.py` | Minimax with depth-limited search |
| `ai/alpha_beta.py` | Alpha-beta pruning |
| `ai/move_ordering.py` | Move ordering (captures first, MVV-LVA) |
| `ai/quiescence.py` | Quiescence search (avoids the horizon effect) |
| `ai/evaluation.py` | Evaluation functions: material only, and material + piece-square tables |
| `chess_engine/game.py` | `ChessGame` class used by the web app |
| `benchmark/compare_search.py` | Minimax vs alpha-beta comparison |
| `benchmark/stockfish.py` | Stockfish benchmark (not written yet) |
| `templates/`, `static/` | The web page, its JavaScript and CSS |
| `tests/` | Tests for everything above |
| `prototype.ipynb`, `prototyping.ipynb` | Exploration notebooks |

## Troubleshooting

**`No module named pytest`** (or `chess`, or `flask`): the virtual environment isn't active, or the requirements aren't installed in it. Activate it (step 3 above) and install the requirements (step 4). On Windows you can also skip activating and call the environment's Python directly:

```powershell
.\.venv\Scripts\python -m pytest
```

**`No module named 'benchmark'`** (or `'ai'`): the command was run from the wrong folder. Run it from the repository root, the folder that contains `app.py`.

**PowerShell says running scripts is disabled** when you activate the environment: use `.\.venv\Scripts\python` as shown above instead of activating. Or allow local scripts for your user account, as the Python documentation suggests:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**Port 5000 is already in use**: another copy of the app is still running, so stop it with `Ctrl+C`. On macOS, the AirPlay Receiver also uses port 5000; turn it off in System Settings, or run the app on another port:

```bash
flask --app app run --debug --port 5001
```

**The AI takes too long**: Minimax and depth 5 are slow by design. Use Alpha-Beta at depth 3 or 4.

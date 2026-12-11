## Quick Start — Run the Chess Application (Game Only)

This section is intended for the professor or anyone who wants to
run and interact with the Chess AI application without installing
the development and benchmarking dependencies.

The application runs locally through Flask and supports Local
Multiplayer, Play Against AI, and Analyze Position.

Stockfish is not required to run the game; it is only used for
benchmarking.

### Prerequisites

- Python 3.13 or 3.14 (3.14 recommended)
- A web browser
- Git (optional if using the submitted ZIP file)

### 1. Obtain the Project

Extract the submitted ZIP file and open a terminal in the
project folder containing `app.py`.

Alternatively, clone the repository:

```bash
git clone https://github.com/arocegue/chess-ai.git
cd chess-ai
```

### 2. Set Up and Run the Application

#### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-to-play.txt
.\.venv\Scripts\python.exe app.py
```

These commands use the virtual environment directly, so
activating it or changing PowerShell's execution policy
is not necessary.

#### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-to-play.txt
.venv/bin/python app.py
```

### 3. Open the Application

Once the Flask server is running, open the following URL
in your web browser:

http://127.0.0.1:5000

Keep the terminal running while using the application.

### 4. Try the Chess AI

1. Select **Play Against AI**.
2. Choose White as your color.
3. Select **Alpha-Beta** as the search algorithm.
4. Select **Material + Position** as the evaluation function.
5. Set the search depth to 3 or 4 plies.
6. Enable quiescence search.
7. Make a move and observe the AI's response and search
   statistics.

The search results include the selected move, evaluation
score, number of nodes searched, and execution time.

### 5. Stop the Application

Press `Ctrl+C` in the terminal running the Flask server.

### Additional Information

- Minimax supports search depths 1–3.
- Alpha-Beta supports search depths 1–5.
- Higher search depths may require significantly more
  computation time depending on the board position.
- Stockfish is not required to play or analyze positions.
- No database or API keys are required.

For development, automated testing, and benchmark
reproduction, refer to the full setup instructions in the README
and use `requirements.txt` instead.
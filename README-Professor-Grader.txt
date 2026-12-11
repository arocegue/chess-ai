
DEVELOPING AND EVALUATING A CHESS AI
CPSC 481 - Artificial Intelligence
Andrew Oceguera, Diyar Tohemer, Wonjun Kim

QUICK START - RUN THE CHESS APPLICATION
======================================

This guide is intended for the professor or anyone who wants to run
and interact with our chess AI without installing the development
and benchmarking dependencies.

The application runs locally through Flask and supports Local
Multiplayer, Play Against AI, and Analyze Position. Stockfish is not
required to run the game; it is used for benchmarking.

PREREQUISITES
-------------
- Python 3.13 or 3.14 (3.14 recommended)
- A web browser
- Git (optional, only needed to clone the repository)

1. OBTAIN THE PROJECT
---------------------
Extract the submitted ZIP file and open a terminal in the project
folder containing app.py and requirements-to-play.txt.

Alternatively, clone the repository:

    git clone https://github.com/arocegue/chess-ai.git
    cd chess-ai

2. INSTALL DEPENDENCIES AND RUN THE APPLICATION
-----------------------------------------------
Run the commands for your operating system, one at a time.

Windows (PowerShell):

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements-to-play.txt
    .\.venv\Scripts\python.exe app.py

macOS / Linux (Terminal):

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements-to-play.txt
    .venv/bin/python app.py

These commands use the virtual environment directly. Activation is
not required, and Windows users do not need to change the PowerShell
execution policy.

3. OPEN THE APPLICATION
-----------------------
Once the Flask server is running, open the following URL in a browser:

    http://127.0.0.1:5000

Keep the terminal running while using the application.

4. TRY THE CHESS AI
-------------------
Recommended demonstration settings:

    Game mode:           Play Against AI
    Player color:        White
    Search algorithm:    Alpha-Beta
    Evaluation function: Material + Position
    Search depth:        3 or 4 plies
    Quiescence search:   Enabled

Make a move and observe the AI's response. The Search Results panel
shows the selected move, evaluation score, nodes searched, and search
time.

The application also supports Local Multiplayer and Analyze Position.
Minimax supports depths 1-3, and Alpha-Beta supports depths 1-5.
Higher search depths may require more time, depending on the board
position and computer.

5. STOP THE APPLICATION
-----------------------
Press Ctrl+C in the terminal running the Flask server.

TROUBLESHOOTING
---------------
- If python is not recognized on Windows, try py instead of python
  when creating the virtual environment.
- If Flask or chess cannot be imported, rerun the dependency
  installation command for your operating system.
- If port 5000 is already in use, stop the existing server or use
  port 5001 instead:

  Windows (PowerShell):
    .\.venv\Scripts\python.exe -m flask --app app run --port 5001

  macOS / Linux (Terminal):
    .venv/bin/python -m flask --app app run --port 5001

  Then open http://127.0.0.1:5001 in your browser.

DEVELOPMENT AND BENCHMARKING
----------------------------
The requirements-to-play.txt file contains only the dependencies
needed to run the chess application. For development, automated
testing, and benchmark reproduction, refer to README.md and use the
full requirements.txt file instead.

Project repository: https://github.com/arocegue/chess-ai

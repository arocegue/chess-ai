import chess
class ChessGame:
    def __init__(self, fen: str = chess.STARTING_FEN):
        self.board = chess.Board(fen)

    def get_board(self) -> chess.Board: # For Minimax searching/branching for best move without modifying actual game state
        return self.board.copy()

    def get_fen(self) -> str: # Return the current board's FEN
        return self.board.fen()

    def load_fen(self, fen: str) -> None: # Update the current board
        new_board = chess.Board(fen)
        if not new_board.is_valid():
            raise ValueError("Invalid chess position")
        self.board = new_board

    def get_legal_moves(self) -> list[str]: # For Frontend/backend, UCI format
        # Iterate through all legal moves
        # Convert each move to UCI notation
        # Return a list of UCI strings
        if self.board.is_game_over():
            return []
        return [move.uci() for move in self.board.legal_moves] 

    def make_move(self, uci: str) -> bool:    
        if not isinstance(uci, str):
            return False
        # Check whether the game has already ended
        if self.is_game_over():
            return False
        # Convert the UCI string into a chess.Move object
        # Handle malformed UCI strings using try-except
        try:
            move = chess.Move.from_uci(uci)
        except chess.InvalidMoveError: 
            return False
        # Check whether the move is legal
        # Execute the move if legal
        # Return True if successful, False otherwise  
        if move in self.board.legal_moves:
            self.board.push(move)
            return True
        return False  

    def undo_move(self) -> bool:
        # Check whether the move stack contains any moves
        if self.board.move_stack:
            self.board.pop()
            return True

        # Return False if there are no moves to undo
        return False

    def get_turn(self) -> str:
        # Determine whose turn it is
        # Return "white" or "black"
        if self.board.turn:
            return "white"
        return "black"

    def get_move_history(self) -> list[str]:
        # Iterate through the move stack
        # Convert each move into UCI notation
        # Return the list of moves in order
        return [move.uci() for move in self.board.move_stack]

    def is_check(self) -> bool:
        # Return whether the current player is in check
        return self.board.is_check()

    def is_game_over(self) -> bool:
        # Return whether the game has ended
        return self.board.is_game_over()

    def get_outcome(self) -> dict | None:
        outcome = self.board.outcome()
        # Return None if the game is still in progress
        if outcome is None:
            return None
        # Determine the winner:
        # "white", "black", or None for a draw
        winner = None
        if outcome.winner == chess.WHITE:
            winner = "white"
        elif outcome.winner == chess.BLACK:
            winner = "black"
        # Retrieve the termination reason in lowercase
        termination = outcome.termination.name.lower()
        # Retrieve the result notation
        result = outcome.result()
        # Return a dictionary containing:
        # winner, termination, result
        return {
            "winner": winner,
            "termination": termination,
            "result": result
        }

    def reset_game(self) -> None:
        self.board.reset()

    def get_state(self) -> dict:
        return {
            "fen": self.get_fen(),
            "turn": self.get_turn(),
            "legal_moves": self.get_legal_moves(),
            "move_history": self.get_move_history(),
            "is_check": self.is_check(),
            "game_over": self.is_game_over(),
            "outcome": self.get_outcome()
        }
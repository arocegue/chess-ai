import os
import chess
import chess.engine
from ai.alpha_beta import find_best_move as alpha_beta_search
from ai.minimax import find_best_move as minimax_search
from ai.evaluation import static_eval
from copy import deepcopy
STOCKFISH_PATH = os.getenv("STOCKFISH_PATH", "stockfish")

class StockfishEngine:
    def __init__(self, path: str = STOCKFISH_PATH, threads: int = 1, hash_mb: int = 16):
        self.engine = chess.engine.SimpleEngine.popen_uci(path)
        self.engine.configure({
            "Threads": threads,
            "Hash": hash_mb,
            "Skill Level": 20,
            "UCI_LimitStrength": False
        })

    def get_engine_info(self) -> dict:
        return self.engine.id

    def close(self) -> None:
        self.engine.quit()

    def get_best_move(self, board: chess.Board, depth: int = 5) -> chess.Move | None:

        # Check whether the game has already ended
        if board.is_game_over():
            return None
        # Validate that the search depth is positive
        if depth < 1:
            raise ValueError("Search depth must be atleast 1")
        # Define the search limit
        limit = chess.engine.Limit(depth=depth)
        # Request Stockfish to search the position
        result = self.engine.play(board, limit, game=object())
        # Return the recommended move
        return result.move

    def analyse_position(self, board: chess.Board, depth: int = 5) -> dict | None:
        # 1. Check whether the game has ended
        if board.is_game_over():
            return None
        # 2. Validate the search depth
        if depth < 1:
            raise ValueError("Search depth must be atleast 1")
        # 3. Define the search limit
        limit = chess.engine.Limit(depth=depth)
        # 4. Analyse the position using Stockfish
        result = self.engine.analyse(board, limit, game=object())
        # 5. Retrieve the score from White's perspective
        score = result["score"].white()
        # 6. Retrieve the principal variation
        # 7. Return a dictionary containing the search results
        pv = [move.uci() for move in result.get("pv", [])]
        return {
            "best_move": pv[0] if pv else None,
            "score_cp": score.score(),
            "is_mate": score.is_mate(),
            "nodes": result.get("nodes"),
            "mate_in": score.mate(),
            "depth": result.get("depth"),
            "seldepth": result.get("seldepth"),
            "nps": result.get("nps"),
            "time": result.get("time"),
            "pv": pv
        }

    def evaluate_move(self, board: chess.Board, move: chess.Move, depth: int = 5) -> dict | None:
        # 1. Check whether the game has ended
        if board.is_game_over():
            return None
        # 2. Validate the search depth
        if depth < 1:
            raise ValueError("Search depth must be atleast 1")
        # 3. Check whether the supplied move is legal
        if move not in board.legal_moves:
            raise ValueError(f"Illegal move: {move.uci()}")
        # 4. Define the search limit
        limit = chess.engine.Limit(depth=depth)
        # 5. Analyse the position with a restricted root move
        result = self.engine.analyse(board, limit, root_moves=[move], game=object())
        # 6. Retrieve the score from White's perspective
        score = result['score'].white()
        # 7. Retrieve and convert the principal variation
        pv = [pv_move.uci() for pv_move in result.get("pv", [])]
        # 8. Return a dictionary containing the search results
        return {
            "move": move.uci(),
            "score_cp": score.score(),
            "is_mate": score.is_mate(),
            "nodes": result.get("nodes"),
            "mate_in": score.mate(),
            "depth": result.get("depth"),
            "seldepth": result.get("seldepth"),
            "nps": result.get("nps"),
            "time": result.get("time"),
            "pv": pv
        }


def calculate_centipawn_loss(best_score: int | None, candidate_score: int | None, turn: chess.Color) -> int | None:
    # 1. Check whether either score is None
    if best_score is None or candidate_score is None:
        return None
    # 2. Calculate the difference for White
    if turn == chess.WHITE:
        difference = best_score - candidate_score
    else:
    # 3. Calculate the difference for Black
        difference = candidate_score - best_score
    # 4. Prevent negative centipawn loss
    # 5. Return the centipawn loss 
    return max(0, difference)

def compare_with_stockfish(board: chess.Board, stockfish: StockfishEngine, ai_depth: int = 3, stockfish_depth: int = 5, *, algorithm: str = "alpha_beta", evaluate=static_eval, use_quiescence: bool = True, use_move_ordering: bool = True) -> dict | None:
    # 1. Check whether the game has ended
    if board.is_game_over():
        return None
    # 2. Validate both search depths
    if ai_depth < 1 or stockfish_depth < 1:
        raise ValueError("Both search depths must be atleast 1")
    if algorithm not in ("alpha_beta", "minimax"):
        raise ValueError(f"Unsupported algorithm: {algorithm}")
    if algorithm == "minimax" and use_move_ordering:
        raise ValueError("Minimax does not support move ordering")
    # 3. Retrieve our AI's recommended move,
    #    evaluation, and search statistics
    if algorithm == "alpha_beta":
        ai_move, ai_score, ai_stats = alpha_beta_search(
            board,
            depth=ai_depth,
            evaluate=evaluate,
            use_quiescence=use_quiescence,
            use_move_ordering=use_move_ordering
        )
    else:
        ai_move, ai_score, ai_stats = minimax_search(
            board,
            depth=ai_depth,
            evaluate=evaluate,
            use_quiescence=use_quiescence
        )
    # 4. Retrieve Stockfish's reference analysis
    sf_analysis = stockfish.analyse_position(
        board,
        depth=stockfish_depth
    )
    if sf_analysis is None or sf_analysis['best_move'] is None or ai_move is None:
        raise RuntimeError("An engine failed to recommend a move")
    # 5. Convert Stockfish's recommended move
    #    into a chess.Move object
    sf_move = chess.Move.from_uci(sf_analysis["best_move"])
    # 6. Calculate best-move agreement
    move_agreement = ai_move == sf_move
    # 7. Evaluate Stockfish's recommended move
    sf_evaluation = stockfish.evaluate_move(board, sf_move, depth = stockfish_depth)
    # 8. Evaluate our AI's recommended move
    if move_agreement:
        ai_evaluation = sf_evaluation
    else:
        ai_evaluation = stockfish.evaluate_move(board, ai_move, depth = stockfish_depth)
    if sf_evaluation is None or ai_evaluation is None:
        raise RuntimeError("Move evaluation failed")
    
    # 9. Calculate centipawn loss
    cpl = calculate_centipawn_loss(sf_evaluation['score_cp'], ai_evaluation['score_cp'], board.turn)
    # 10. Return comparison results
    return {
        # Position information
        "fen": board.fen(),
        "turn": "white" if board.turn == chess.WHITE else "black",

        # Move comparison
        "ai_move": ai_move.uci(),
        "stockfish_move": sf_move.uci(),
        "move_agreement": move_agreement,

        # Evaluation scores
        "ai_score": ai_score,
        "stockfish_best_score_cp": sf_evaluation['score_cp'],
        "stockfish_candidate_score_cp": ai_evaluation['score_cp'],
        "stockfish_best_mate_in": sf_evaluation['mate_in'],
        "stockfish_candidate_mate_in": ai_evaluation['mate_in'],
        "centipawn_loss": cpl,

        # Search configuration
        "algorithm": algorithm,
        "evaluation": evaluate.__name__,
        "use_quiescence": use_quiescence,
        "use_move_ordering": use_move_ordering,
        "ai_depth": ai_depth,
        "stockfish_depth": stockfish_depth,

        # Our AI's performance
        "ai_nodes": ai_stats['nodes'],
        "ai_qnodes": ai_stats['qnodes'],
        "ai_cutoffs": ai_stats.get("cutoffs", 0),
        "ai_time": ai_stats['time'],

        # Stockfish's performance
        "stockfish_nodes": sf_analysis.get("nodes"),
        "stockfish_time": sf_analysis.get("time")
    }

# ==========================================
# Cached Stockfish Engine
# ==========================================

class CachedStockfishEngine(StockfishEngine):

    def __init__(
        self,
        path: str = STOCKFISH_PATH,
        threads: int = 1,
        hash_mb: int = 16
    ):
        super().__init__(
            path=path,
            threads=threads,
            hash_mb=hash_mb
        )

        self._analysis_cache = {}
        self._move_cache = {}

        self._analysis_hits = 0
        self._analysis_misses = 0

        self._move_hits = 0
        self._move_misses = 0

    @staticmethod
    def _board_key(board: chess.Board) -> tuple:
        return (
            board.fen(),
            board.root().fen(),
            tuple(move.uci() for move in board.move_stack)
        )

    def analyse_position(
        self,
        board: chess.Board,
        depth: int = 5
    ) -> dict | None:

        key = (
            self._board_key(board),
            depth
        )

        if key in self._analysis_cache:
            self._analysis_hits += 1

            return deepcopy(self._analysis_cache[key])

        self._analysis_misses += 1

        result = super().analyse_position(
            board,
            depth=depth
        )

        self._analysis_cache[key] = deepcopy(result)

        return result

    def evaluate_move(
        self,
        board: chess.Board,
        move: chess.Move,
        depth: int = 5
    ) -> dict | None:

        key = (
            self._board_key(board),
            depth,
            move.uci()
        )

        if key in self._move_cache:
            self._move_hits += 1

            return deepcopy(self._move_cache[key])

        self._move_misses += 1

        result = super().evaluate_move(
            board,
            move,
            depth=depth
        )

        self._move_cache[key] = deepcopy(result)

        return result

    def cache_info(self) -> dict:
        total_hits = (
            self._analysis_hits + self._move_hits
        )

        total_misses = (
            self._analysis_misses + self._move_misses
        )

        total_requests = total_hits + total_misses

        return {
            "analysis_entries": len(self._analysis_cache),
            "move_entries": len(self._move_cache),
            "analysis_hits": self._analysis_hits,
            "analysis_misses": self._analysis_misses,
            "move_hits": self._move_hits,
            "move_misses": self._move_misses,
            "total_hits": total_hits,
            "total_misses": total_misses,
            "total_requests": total_requests,
            "hit_rate": (
                total_hits / total_requests
                if total_requests else 0.0
            )
        }

    def clear_cache(self) -> None:
        self._analysis_cache.clear()
        self._move_cache.clear()

        self._analysis_hits = 0
        self._analysis_misses = 0

        self._move_hits = 0
        self._move_misses = 0
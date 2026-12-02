from dataclasses import dataclass
from collections.abc import Callable

import chess

from ai.evaluation import static_eval, static_material


# ==========================================
# Experiment Configuration
# ==========================================

@dataclass(frozen=True)
class ExperimentConfig:
    id: str
    name: str
    algorithm: str
    evaluate: Callable[[chess.Board], int]
    use_move_ordering: bool
    use_quiescence: bool
    description: str

    def __post_init__(self) -> None:
        if self.algorithm not in ("minimax", "alpha_beta"):
            raise ValueError(
                f"Unsupported algorithm: {self.algorithm}"
            )

        if self.algorithm == "minimax" and self.use_move_ordering:
            raise ValueError(
                "Minimax does not support move ordering"
            )

        if not callable(self.evaluate):
            raise TypeError(
                "Evaluation function must be callable"
            )

    def get_search_kwargs(self) -> dict:
        return {
            "algorithm": self.algorithm,
            "evaluate": self.evaluate,
            "use_move_ordering": self.use_move_ordering,
            "use_quiescence": self.use_quiescence
        }
    def get_search_depths(self) -> tuple[int, ...]:
        if self.algorithm == "minimax":
            return MINIMAX_DEPTHS

        return ALPHA_BETA_DEPTHS


# ==========================================
# Experimental Configurations (A - E)
# ==========================================

CONFIGURATIONS = [
    ExperimentConfig(
        id="A",
        name="Minimax Baseline",
        algorithm="minimax",
        evaluate=static_material,
        use_move_ordering=False,
        use_quiescence=False,
        description=(
            "Baseline minimax search using material-only "
            "evaluation without search optimizations."
        )
    ),

    ExperimentConfig(
        id="B",
        name="Alpha-Beta Pruning",
        algorithm="alpha_beta",
        evaluate=static_material,
        use_move_ordering=False,
        use_quiescence=False,
        description=(
            "Evaluates the effect of alpha-beta pruning "
            "on search efficiency compared to minimax."
        )
    ),

    ExperimentConfig(
        id="C",
        name="Alpha-Beta with Move Ordering",
        algorithm="alpha_beta",
        evaluate=static_material,
        use_move_ordering=True,
        use_quiescence=False,
        description=(
            "Evaluates the effect of move ordering on "
            "alpha-beta pruning effectiveness."
        )
    ),

    ExperimentConfig(
        id="D",
        name="Alpha-Beta with Enhanced Evaluation",
        algorithm="alpha_beta",
        evaluate=static_eval,
        use_move_ordering=True,
        use_quiescence=False,
        description=(
            "Evaluates the effect of positional knowledge "
            "on move selection and decision quality."
        )
    ),

    ExperimentConfig(
        id="E",
        name="Alpha-Beta with All Enhancements",
        algorithm="alpha_beta",
        evaluate=static_eval,
        use_move_ordering=True,
        use_quiescence=True,
        description=(
            "Evaluates the complete chess engine with "
            "alpha-beta pruning, move ordering, enhanced "
            "evaluation and quiescence search."
        )
    )
]


# ==========================================
# Default Experimental Settings
# ==========================================

AI_DEPTHS = (1, 2, 3, 4, 5)

MINIMAX_DEPTHS = AI_DEPTHS[:3]
ALPHA_BETA_DEPTHS = AI_DEPTHS
STOCKFISH_DEPTH = 12
STOCKFISH_THREADS = 1
STOCKFISH_HASH_MB = 16

REPETITIONS = 3


# ==========================================
# Configuration Lookup
# ==========================================

def get_configuration(config_id: str) -> ExperimentConfig:
    for config in CONFIGURATIONS:
        if config.id == config_id.upper():
            return config

    raise ValueError(
        f"Unknown experimental configuration: {config_id}"
    )
from dataclasses import FrozenInstanceError

import pytest

from ai.evaluation import static_eval, static_material

from benchmark.configurations import (
    ExperimentConfig,
    CONFIGURATIONS,
    AI_DEPTHS,
    MINIMAX_DEPTHS,
    ALPHA_BETA_DEPTHS,
    STOCKFISH_DEPTH,
    STOCKFISH_THREADS,
    STOCKFISH_HASH_MB,
    REPETITIONS,
    get_configuration
)


# ==========================================
# Expected Configuration Settings
# ==========================================

EXPECTED_CONFIGURATIONS = [
    ("A", "minimax", static_material, False, False),
    ("B", "alpha_beta", static_material, False, False),
    ("C", "alpha_beta", static_material, True, False),
    ("D", "alpha_beta", static_eval, True, False),
    ("E", "alpha_beta", static_eval, True, True)
]


# ==========================================
# Configuration Validation
# ==========================================

def test_configuration_count():
    assert len(CONFIGURATIONS) == 5


def test_configuration_ids():
    assert [config.id for config in CONFIGURATIONS] == [
        "A", "B", "C", "D", "E"
    ]


@pytest.mark.parametrize(
    "config_id, algorithm, evaluate, ordering, quiescence",
    EXPECTED_CONFIGURATIONS,
    ids=["A", "B", "C", "D", "E"]
)
def test_configuration_settings(
    config_id,
    algorithm,
    evaluate,
    ordering,
    quiescence
):
    config = get_configuration(config_id)

    assert config.id == config_id
    assert config.algorithm == algorithm
    assert config.evaluate is evaluate
    assert config.use_move_ordering == ordering
    assert config.use_quiescence == quiescence

    assert config.name
    assert config.description


# ==========================================
# Search Arguments
# ==========================================

@pytest.mark.parametrize(
    "config_id, algorithm, evaluate, ordering, quiescence",
    EXPECTED_CONFIGURATIONS,
    ids=["A", "B", "C", "D", "E"]
)
def test_get_search_kwargs(
    config_id,
    algorithm,
    evaluate,
    ordering,
    quiescence
):
    config = get_configuration(config_id)

    assert config.get_search_kwargs() == {
        "algorithm": algorithm,
        "evaluate": evaluate,
        "use_move_ordering": ordering,
        "use_quiescence": quiescence
    }


# ==========================================
# Search Depths
# ==========================================

@pytest.mark.parametrize(
    "config_id, expected_depths",
    [
        ("A", (1, 2, 3)),
        ("B", (1, 2, 3, 4, 5)),
        ("C", (1, 2, 3, 4, 5)),
        ("D", (1, 2, 3, 4, 5)),
        ("E", (1, 2, 3, 4, 5))
    ]
)
def test_get_search_depths(
    config_id,
    expected_depths
):
    config = get_configuration(config_id)

    assert config.get_search_depths() == expected_depths


# ==========================================
# Configuration Lookup
# ==========================================

@pytest.mark.parametrize(
    "config_id",
    ["A", "B", "C", "D", "E"]
)
def test_configuration_lookup(config_id):
    config = get_configuration(config_id)

    assert config.id == config_id

    assert get_configuration(
        config_id.lower()
    ) is config


def test_invalid_configuration_lookup():
    with pytest.raises(
        ValueError,
        match="Unknown experimental configuration"
    ):
        get_configuration("Z")


# ==========================================
# Invalid Configurations
# ==========================================

def test_unsupported_algorithm():
    with pytest.raises(
        ValueError,
        match="Unsupported algorithm"
    ):
        ExperimentConfig(
            id="TEST",
            name="Invalid Algorithm",
            algorithm="unknown",
            evaluate=static_material,
            use_move_ordering=False,
            use_quiescence=False,
            description="Invalid algorithm test"
        )


def test_minimax_move_ordering():
    with pytest.raises(
        ValueError,
        match="Minimax does not support move ordering"
    ):
        ExperimentConfig(
            id="TEST",
            name="Invalid Minimax",
            algorithm="minimax",
            evaluate=static_material,
            use_move_ordering=True,
            use_quiescence=False,
            description="Invalid move ordering test"
        )


def test_invalid_evaluation_function():
    with pytest.raises(
        TypeError,
        match="Evaluation function must be callable"
    ):
        ExperimentConfig(
            id="TEST",
            name="Invalid Evaluation",
            algorithm="minimax",
            evaluate=None,
            use_move_ordering=False,
            use_quiescence=False,
            description="Invalid evaluation test"
        )


# ==========================================
# Dataclass Immutability
# ==========================================

def test_configuration_immutability():
    config = get_configuration("A")

    with pytest.raises(FrozenInstanceError):
        config.algorithm = "alpha_beta"


# ==========================================
# Default Experimental Settings
# ==========================================

def test_default_search_depths():
    assert AI_DEPTHS == (1, 2, 3, 4, 5)
    assert MINIMAX_DEPTHS == (1, 2, 3)
    assert ALPHA_BETA_DEPTHS == (1, 2, 3, 4, 5)


def test_default_stockfish_settings():
    assert STOCKFISH_DEPTH == 12
    assert STOCKFISH_THREADS == 1
    assert STOCKFISH_HASH_MB == 16


def test_default_repetitions():
    assert REPETITIONS == 3


# ==========================================
# Experimental Workload
# ==========================================

def test_experiment_workload():
    position_count = 40

    unique_experiments = sum(
        position_count * len(config.get_search_depths())
        for config in CONFIGURATIONS
    )

    total_searches = unique_experiments * REPETITIONS

    assert unique_experiments == 920
    assert total_searches == 2760
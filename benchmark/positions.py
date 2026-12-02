from dataclasses import dataclass

import chess


@dataclass(frozen=True)
class BenchmarkPosition:
    id: str
    name: str
    category: str
    fen: str
    description: str
    source: str
    expected_mate_in: int | None = None
    source_url: str | None = None

    def get_board(self) -> chess.Board:
        try:
            board = chess.Board(self.fen)
        except ValueError as error:
            raise ValueError(f"Position {self.id} contains an invalid FEN") from error
        if not board.is_valid():
            raise ValueError(f"Position {self.id} is invalid")
        return board


def fen_from_moves(moves: list[str]) -> str:
    # 1. Initialize a new chess board
    board = chess.Board()
    # 2. Iterate through the supplied moves
    for move in moves:
    # 3. Apply each move using SAN notation
        try:
            board.push_san(move)
        except ValueError as error:
            raise ValueError(f"Invalid SAN move: {move}") from error
    # 4. Return the resulting FEN
    return board.fen()

def fen_from_puzzle(fen: str, first_move: str) -> str:
    board = chess.Board(fen)

    if not board.is_valid():
        raise ValueError("Invalid puzzle position")

    try:
        board.push_uci(first_move)
    except ValueError as error:
        raise ValueError(
            f"Invalid puzzle move: {first_move}"
        ) from error

    return board.fen()

POSITIONS = [
    # ==========================================
    # Opening Positions (OP01 - OP08)
    # ==========================================

    BenchmarkPosition(
        id="OP01",
        name="Starting Position",
        category="opening",
        fen=chess.STARTING_FEN,
        description="Evaluates opening development and positional awareness.",
        source="FIDE Laws of Chess, Article 2.3",
        source_url="https://handbook.fide.com/chapter/e012023"
    ),

    BenchmarkPosition(
        id="OP02",
        name="King's Pawn Opening",
        category="opening",
        fen=fen_from_moves(["e4"]),
        description="Evaluates Black's response to White's central pawn advance.",
        source="Lichess - King's Pawn Game",
        source_url="https://lichess.org/opening/Kings_Pawn_Game/e4"
    ),

    BenchmarkPosition(
        id="OP03",
        name="Sicilian Defense",
        category="opening",
        fen=fen_from_moves(["e4", "c5"]),
        description="Evaluates decision-making in an asymmetrical opening structure.",
        source="Lichess - Sicilian Defense",
        source_url="https://lichess.org/opening/Sicilian_Defense/e4_c5"
    ),

    BenchmarkPosition(
        id="OP04",
        name="French Defense: Normal Variation",
        category="opening",
        fen=fen_from_moves(["e4", "e6", "d4"]),
        description="Evaluates Black's response to White's central pawn formation.",
        source="Lichess - French Defense: Normal Variation",
        source_url="https://lichess.org/opening/French_Defense_Normal_Variation/e4_e6_d4"
    ),

    BenchmarkPosition(
        id="OP05",
        name="Queen's Gambit",
        category="opening",
        fen=fen_from_moves(["d4", "d5", "c4"]),
        description="Evaluates central pawn tension and potential capture decisions.",
        source="Chess.com - Queen's Gambit",
        source_url="https://www.chess.com/openings/Queens-Gambit"
    ),

    BenchmarkPosition(
        id="OP06",
        name="Italian Game: Giuoco Piano",
        category="opening",
        fen=fen_from_moves([
            "e4", "e5",
            "Nf3", "Nc6",
            "Bc4", "Bc5"
        ]),
        description="Evaluates minor-piece development and central control.",
        source="Chess.com - Giuoco Piano Game",
        source_url="https://www.chess.com/openings/Giuoco-Piano-Game"
    ),

    BenchmarkPosition(
        id="OP07",
        name="Ruy Lopez",
        category="opening",
        fen=fen_from_moves([
            "e4", "e5",
            "Nf3", "Nc6",
            "Bb5"
        ]),
        description="Evaluates positional pressure on Black's queenside knight.",
        source="Chess.com - Ruy Lopez Opening",
        source_url="https://www.chess.com/openings/Ruy-Lopez-Opening"
    ),

    BenchmarkPosition(
        id="OP08",
        name="King's Indian Defense",
        category="opening",
        fen=fen_from_moves([
            "d4", "Nf6",
            "c4", "g6",
            "Nc3", "Bg7"
        ]),
        description="Evaluates fianchetto development and indirect central control.",
        source="Chess.com - King's Indian Defense: Normal Variation",
        source_url="https://www.chess.com/openings/Kings-Indian-Defense-Normal-Variation"
    )
]

# ==========================================
# Middlegame Source Games
# ==========================================

MIDDLEGAME_GAMES = [
    {
        "name": "Fischer vs. Spassky (1972)",
        "source": "World Chess Championship 1972, Game 6",
        "source_url": (
            "https://historicchessgames.com/games/"
            "world-championship-1972-fischer-spassky-6/"
        ),
        "description": (
            "Evaluates central pawn structure, piece activity "
            "and positional pressure."
        ),
        "moves": (
            "c4 e6 Nf3 d5 d4 Nf6 Nc3 Be7 "
            "Bg5 O-O e3 h6 Bh4 b6 cxd5 Nxd5 "
            "Bxe7 Qxe7 Nxd5 exd5 Rc1 Be6 Qa4 c5 "
            "Qa3 Rc8 Bb5 a6 dxc5 bxc5 O-O Ra7 "
            "Be2 Nd7 Nd4 Qf8"
        ).split()
    },
    {
        "name": "Anand vs. Carlsen (2013)",
        "source": "World Chess Championship 2013, Game 9",
        "source_url": (
            "https://www.rediff.com/sports/report/"
            "moves-anand-vs-carlsen-game-9-world-chess-championship/"
            "20131121.htm"
        ),
        "description": (
            "Evaluates opposing pawn advances, king safety "
            "and attacking opportunities."
        ),
        "moves": (
            "d4 Nf6 c4 e6 Nc3 Bb4 f3 d5 "
            "a3 Bxc3+ bxc3 c5 cxd5 exd5 e3 c4 "
            "Ne2 Nc6 g4 O-O Bg2 Na5 O-O Nb3 "
            "Ra2 b5 Ng3 a5 g5 Ne8 e4 Nxc1 "
            "Qxc1 Ra6 e5 Nc7"
        ).split()
    },
    {
        "name": "Carlsen vs. Karjakin (2016)",
        "source": "World Chess Championship 2016, Game 10",
        "source_url": (
            "https://historicchessgames.com/games/"
            "world-championship-2016-carlsen-karjakin-10/"
        ),
        "description": (
            "Evaluates kingside pressure, defensive decisions "
            "and minor-piece coordination."
        ),
        "moves": (
            "e4 e5 Nf3 Nc6 Bb5 Nf6 d3 Bc5 "
            "c3 O-O Bg5 h6 Bh4 Be7 O-O d6 "
            "Nbd2 Nh5 Bxe7 Qxe7 Nc4 Nf4 Ne3 Qf6 "
            "g3 Nh3+ Kh1 Ne7 Bc4 c6 Bb3 Ng6 "
            "Qe2 a5 a4 Be6"
        ).split()
    },
    {
        "name": "Carlsen vs. Caruana (2018)",
        "source": "World Chess Championship 2018, Game 6",
        "source_url": (
            "https://historicchessgames.com/games/"
            "world-championship-2018-carlsen-caruana-6/"
        ),
        "description": (
            "Evaluates queenless middlegame positions, "
            "minor-piece activity and central pawn structures."
        ),
        "moves": (
            "e4 e5 Nf3 Nf6 Nxe5 d6 Nd3 Nxe4 "
            "Qe2 Qe7 Nf4 Nc6 Nd5 Nd4 Nxe7 Nxe2 "
            "Nd5 Nd4 Na3 Ne6 f3 N4c5 d4 Nd7 "
            "c3 c6 Nf4 Nb6 Bd3 d5 Nc2 Bd6 "
            "Nxe6 Bxe6 Kf2 h5"
        ).split()
    },
    {
        "name": "Carlsen vs. Nepomniachtchi (2021)",
        "source": "World Chess Championship 2021, Game 6",
        "source_url": (
            "https://en.wikipedia.org/wiki/"
            "Carlsen_versus_Nepomniachtchi,"
            "_World_Chess_Championship_2021,_Game_6"
        ),
        "description": (
            "Evaluates piece exchanges, asymmetric pawn "
            "structures and positional imbalances."
        ),
        "moves": (
            "d4 Nf6 Nf3 d5 g3 e6 Bg2 Be7 "
            "O-O O-O b3 c5 dxc5 Bxc5 c4 dxc4 "
            "Qc2 Qe7 Nbd2 Nc6 Nxc4 b5 Nce5 Nb4 "
            "Qb2 Bb7 a3 Nc6 Nd3 Bb6 Bg5 Rfd8 "
            "Bxf6 gxf6 Rac1 Nd4"
        ).split()
    },
    {
        "name": "Nepomniachtchi vs. Ding (2023)",
        "source": "World Chess Championship 2023, Game 7",
        "source_url": (
            "https://historicchessgames.com/games/"
            "world-championship-2023-nepomniachtchi-ding-7/"
        ),
        "description": (
            "Evaluates attacking opportunities, open files "
            "and tactical piece coordination."
        ),
        "moves": (
            "e4 e6 d4 d5 Nd2 c5 Ngf3 cxd4 "
            "Nxd4 Nf6 exd5 Nxd5 N2f3 Be7 Bc4 Nc6 "
            "Nxc6 bxc6 O-O O-O Qe2 Bb7 Bd3 Qc7 "
            "Qe4 Nf6 Qh4 c5 Bf4 Qb6 Ne5 Rad8 "
            "Rae1 g6 Bg5 Rd4"
        ).split()
    }
]

# ==========================================
# Tactical Puzzle Records
# Source: Lichess Puzzle Database (CC0)
# ==========================================

TACTICAL_PUZZLES = [
    {
        "puzzle_id": "00008",
        "name": "Hanging Piece",
        "fen": (
            "r6k/pp2r2p/4Rp1Q/3p4/8/"
            "1N1P2R1/PqP2bPP/7K b - - 0 24"
        ),
        "moves": (
            "f2g3 e6e7 b2b1 b3c1 b1c1 h6c1"
        ).split(),
        "description": (
            "Evaluates tactical captures and "
            "multi-move calculation."
        )
    },
    {
        "puzzle_id": "001wr",
        "name": "Fork - Black",
        "fen": (
            "r4rk1/p3ppbp/Pp1q1np1/3PpbB1/"
            "2B5/2N5/1PPQ1PPP/3RR1K1 w - - 4 18"
        ),
        "moves": "f2f3 d6c5 g1h1 c5c4".split(),
        "description": (
            "Evaluates recognition of multiple "
            "simultaneous threats."
        )
    },
    {
        "puzzle_id": "0017R",
        "name": "Fork - White",
        "fen": (
            "r2qk2r/pp2ppbp/1n1p2p1/3Pn3/"
            "2P5/2NBBP1P/PP3P2/R2QK2R b KQkq - 0 12"
        ),
        "moves": (
            "e5c4 d3c4 b6c4 d1a4 d8d7 a4c4"
        ).split(),
        "description": (
            "Evaluates tactical exchanges and "
            "fork opportunities."
        )
    },
    {
        "puzzle_id": "000lC",
        "name": "Hanging Piece - Black",
        "fen": (
            "3r3r/pQNk1ppp/1qnb1n2/1B6/"
            "8/8/PPP3PP/3R1R1K w - - 5 19"
        ),
        "moves": "d1d6 d7d6 b7b6 a7b6".split(),
        "description": (
            "Evaluates capture sequences and "
            "material advantage."
        )
    },
    {
        "puzzle_id": "001XA",
        "name": "Discovered Attack and Sacrifice",
        "fen": (
            "1qr2rk1/pb2bppp/8/8/2p1N3/"
            "P1Bn2P1/2Q2PBP/1R3RK1 b - - 3 23"
        ),
        "moves": (
            "b8c7 b1b7 c7b7 e4f6 e7f6 g2b7"
        ).split(),
        "description": (
            "Evaluates material sacrifices and "
            "discovered attacking opportunities."
        )
    },
    {
        "puzzle_id": "000h0",
        "name": "Interference and Kingside Attack",
        "fen": (
            "5rk1/p5p1/3bpr1p/1Pp4q/"
            "3pR3/1P1Q1N2/P4PPP/4R1K1 w - - 4 22"
        ),
        "moves": (
            "e4e6 f6f3 g2f3 h5h2 "
            "g1f1 h2h3 f1e2 h3e6"
        ).split(),
        "description": (
            "Evaluates forcing moves, interference "
            "and king safety."
        )
    },
    {
        "puzzle_id": "001h8",
        "name": "Deflection and Sacrifice",
        "fen": (
            "2r3k1/2r4p/4p1p1/1p1q1pP1/"
            "p1bP1P1Q/P6R/5B2/2R3K1 b - - 5 34"
        ),
        "moves": (
            "c4e2 h4h7 c7h7 c1c8 g8g7 c8c7"
        ).split(),
        "description": (
            "Evaluates sacrifices that redirect "
            "defending pieces."
        )
    },
    {
        "puzzle_id": "000aY",
        "name": "Tactical Capture Sequence",
        "fen": (
            "r4rk1/pp3ppp/2n1b3/q1pp2B1/"
            "8/P1Q2NP1/1PP1PP1P/2KR3R w - - 0 15"
        ),
        "moves": "g5e7 a5c3 b2c3 c6e7".split(),
        "description": (
            "Evaluates exchanges and the resulting "
            "material advantage."
        )
    }
]

# ==========================================
# Endgame Puzzle Records
# Source: Lichess Puzzle Database (CC0)
# ==========================================

ENDGAME_PUZZLES = [
    {
        "puzzle_id": "00HqY",
        "name": "Pawn Endgame - White",
        "theme": "pawnEndgame",
        "fen": (
            "8/6p1/8/6k1/4P3/5KpP/8/8 b - - 3 46"
        ),
        "moves": (
            "g5h4 f3g2 h4g5 g2g3"
        ).split(),
        "description": (
            "Evaluates king positioning, pawn advancement "
            "and zugzwang."
        )
    },
    {
        "puzzle_id": "00347",
        "name": "Pawn Endgame - Black",
        "theme": "pawnEndgame",
        "fen": (
            "8/2p5/8/2pPk2p/8/4K2P/6P1/8 w - - 1 42"
        ),
        "moves": (
            "e3d3 h5h4 d3c4 e5d6"
        ).split(),
        "description": (
            "Evaluates quiet pawn moves and "
            "endgame king activity."
        )
    },
    {
        "puzzle_id": "004Ax",
        "name": "Rook Endgame - White",
        "theme": "rookEndgame",
        "fen": (
            "8/8/4R1kp/p7/5rPK/8/7P/8 b - - 2 42"
        ),
        "moves": (
            "g6f7 e6h6 f4f6 h6h7 f7g6 h7a7"
        ).split(),
        "description": (
            "Evaluates rook activity, exposed kings "
            "and pawn captures."
        )
    },
    {
        "puzzle_id": "002Uy",
        "name": "Rook Endgame - Black",
        "theme": "rookEndgame",
        "fen": (
            "8/8/1p6/k7/P1R5/1K5r/8/8 w - - 26 64"
        ),
        "moves": (
            "c4c3 h3c3 b3c3 a5a4 c3b2 a4b4"
        ).split(),
        "description": (
            "Evaluates rook exchanges and the "
            "resulting pawn endgame."
        )
    },
    {
        "puzzle_id": "003UW",
        "name": "Queen Endgame - White",
        "theme": "queenEndgame",
        "fen": (
            "8/6pk/7p/2p5/2qp4/5PP1/P3QK1P/8 b - - 1 40"
        ),
        "moves": (
            "c4d5 e2e4 d5e4 f3e4"
        ).split(),
        "description": (
            "Evaluates queen exchanges and "
            "transitioning into a pawn endgame."
        )
    },
    {
        "puzzle_id": "00HeG",
        "name": "Queen Endgame - Black",
        "theme": "queenEndgame",
        "fen": (
            "8/1p5k/p3pQq1/3pP3/2p3P1/2P5/"
            "PP6/2K5 w - - 3 33"
        ),
        "moves": (
            "f6h4 g6h6 h4h6 h7h6"
        ).split(),
        "description": (
            "Evaluates queen exchanges, material advantage "
            "and king positioning."
        )
    },
    {
        "puzzle_id": "002Ds",
        "name": "Knight Endgame - White",
        "theme": "knightEndgame",
        "fen": (
            "8/1pp5/p2p4/P2Pk2p/1PP1p2P/"
            "2n1K2P/3N4/8 b - - 0 45"
        ),
        "moves": (
            "b7b6 b4b5 c3d1 e3e2 a6b5 a5a6"
        ).split(),
        "description": (
            "Evaluates knight endgame calculation "
            "and passed-pawn creation."
        )
    },
    {
        "puzzle_id": "004b0",
        "name": "Bishop Endgame - Black",
        "theme": "bishopEndgame",
        "fen": (
            "5kB1/4b3/4P3/2p2P2/2b5/8/p7/"
            "B6K w - - 4 48"
        ),
        "moves": (
            "g8f7 e7g5 f5f6 g5e3 a1e5 "
            "e3f4 e5f4 a2a1q"
        ).split(),
        "description": (
            "Evaluates bishop coordination, deflection "
            "and pawn promotion."
        )
    }
]

# ==========================================
# Forced-Mate Puzzle Records
# Source: Lichess Puzzle Database (CC0)
# ==========================================

MATE_PUZZLES = [
    {
        "puzzle_id": "001KR",
        "name": "Mate in One - White",
        "theme": "mateIn1",
        "fen": (
            "6Qk/p1p3pp/4N3/1p6/2q1r1n1/"
            "2B5/PP4PP/3R1R1K b - - 0 28"
        ),
        "moves": "h8g8 f1f8".split(),
        "expected_mate_in": 1,
        "description": (
            "Evaluates recognition of an immediate "
            "checkmate using rook and minor-piece coordination."
        )
    },
    {
        "puzzle_id": "0000H",
        "name": "Mate in One - Black",
        "theme": "mateIn1",
        "fen": (
            "r4rk1/pp3ppp/8/2bqp2b/3N4/"
            "P2Bn2P/1PPN1P2/R1BQ1RK1 w - - 1 15"
        ),
        "moves": "d1h5 d5g2".split(),
        "expected_mate_in": -1,
        "description": (
            "Evaluates recognition of an immediate "
            "queen checkmate against an exposed king."
        )
    },
    {
        "puzzle_id": "001Wz",
        "name": "Back-Rank Mate in Two - White",
        "theme": "mateIn2",
        "fen": (
            "4r1k1/5ppp/r1p5/p1n1RP2/8/"
            "2P2N1P/2P3P1/3R2K1 b - - 0 21"
        ),
        "moves": "e8e5 d1d8 e5e8 d8e8".split(),
        "expected_mate_in": 2,
        "description": (
            "Evaluates forced back-rank checkmate "
            "and calculation of defensive responses."
        )
    },
    {
        "puzzle_id": "000Zo",
        "name": "Opera Mate in Two - Black",
        "theme": "mateIn2",
        "fen": (
            "4r3/1k6/pp3r2/1b2P2p/3R1p2/"
            "P1R2P2/1P4PP/6K1 w - - 0 35"
        ),
        "moves": "e5f6 e8e1 g1f2 e1f1".split(),
        "expected_mate_in": -2,
        "description": (
            "Evaluates rook and bishop coordination "
            "in a forced checkmating sequence."
        )
    }
]

# ==========================================
# Middlegame Positions (MG01 - MG12)
# ==========================================

for game in MIDDLEGAME_GAMES:

    for ply, move_label in [
        (27, "After White's 14th move"),
        (36, "After Black's 18th move")
    ]:

        position_number = sum(
            position.category == "middlegame"
            for position in POSITIONS
        ) + 1

        POSITIONS.append(
            BenchmarkPosition(
                id=f"MG{position_number:02d}",
                name=f"{game['name']} - {move_label}",
                category="middlegame",
                fen=fen_from_moves(game["moves"][:ply]),
                description=game["description"],
                source=game["source"],
                source_url=game["source_url"]
            )
        )

# ==========================================
# Tactical Positions (TA01 - TA08)
# ==========================================

for index, puzzle in enumerate(TACTICAL_PUZZLES, start=1):

    POSITIONS.append(
        BenchmarkPosition(
            id=f"TA{index:02d}",
            name=puzzle["name"],
            category="tactical",
            fen=fen_from_puzzle(
                puzzle["fen"],
                puzzle["moves"][0]
            ),
            description=puzzle["description"],
            source=(
                f"Lichess Puzzle Database - "
                f"{puzzle['puzzle_id']}"
            ),
            source_url=(
                "https://lichess.org/training/"
                f"{puzzle['puzzle_id']}"
            )
        )
    )

# ==========================================
# Endgame Positions (EG01 - EG08)
# ==========================================

for index, puzzle in enumerate(
    ENDGAME_PUZZLES,
    start=1
):
    POSITIONS.append(
        BenchmarkPosition(
            id=f"EG{index:02d}",
            name=puzzle["name"],
            category="endgame",
            fen=fen_from_puzzle(
                puzzle["fen"],
                puzzle["moves"][0]
            ),
            description=puzzle["description"],
            source=(
                f"Lichess Puzzle Database - "
                f"{puzzle['puzzle_id']}"
            ),
            source_url=(
                "https://lichess.org/training/"
                f"{puzzle['puzzle_id']}"
            )
        )
    )

# ==========================================
# Forced-Mate Positions (MT01 - MT04)
# ==========================================

for index, puzzle in enumerate(
    MATE_PUZZLES,
    start=1
):
    POSITIONS.append(
        BenchmarkPosition(
            id=f"MT{index:02d}",
            name=puzzle["name"],
            category="mate",
            fen=fen_from_puzzle(
                puzzle["fen"],
                puzzle["moves"][0]
            ),
            description=puzzle["description"],
            source=(
                f"Lichess Puzzle Database - "
                f"{puzzle['puzzle_id']}"
            ),
            source_url=(
                "https://lichess.org/training/"
                f"{puzzle['puzzle_id']}"
            ),
            expected_mate_in=puzzle["expected_mate_in"]
        )
    )
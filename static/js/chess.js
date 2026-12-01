"use strict";

// Front end for the chess AI. The server (app.py) holds the game and runs the
// AI; this file draws the board, handles clicks, and calls the JSON API.

// Filled piece symbols for both colours (coloured with CSS). "︎" asks the
// browser to draw them as text, not as emoji.
const PIECE_SYMBOLS = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };
const PIECE_NAMES = { k: "king", q: "queen", r: "rook", b: "bishop", n: "knight", p: "pawn" };
const FILES = "abcdefgh";
const ALGORITHM_LABELS = { alpha_beta: "Alpha-Beta", minimax: "Minimax" };
const MAX_DEPTH = { alpha_beta: 5, minimax: 3 };  // must match app.py

const state = {
    game: null,          // latest game state from the server
    mode: "ai",          // "ai" | "multiplayer" | "analysis"
    humanColor: "white", // the colour you play in AI mode
    flipped: false,      // board turned around with the Flip button
    selected: null,      // square of the piece you clicked, e.g. "e2"
    thinking: false,     // waiting for the AI
    hintMove: null,      // suggested move to highlight, e.g. "g1f3"
};

const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------------------
// Talking to the server
// ---------------------------------------------------------------------------

async function api(path, body) {
    const options = body === undefined
        ? {}
        : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error || `Request failed (${response.status})`);
    }
    return data;
}

function searchSettings() {
    return {
        algorithm: $("algorithm").value,
        evaluation: $("evaluation").value,
        depth: Number($("search-depth").value),
        quiescence: $("quiescence").checked,
    };
}

// ---------------------------------------------------------------------------
// Board helpers
// ---------------------------------------------------------------------------

// Turn the board part of a FEN into { "e1": "K", "e8": "k", ... }.
function parseFen(fen) {
    const pieces = {};
    fen.split(" ")[0].split("/").forEach((row, index) => {
        const rank = 8 - index;
        let file = 0;
        for (const char of row) {
            if (/\d/.test(char)) {
                file += Number(char);
            } else {
                pieces[FILES[file] + rank] = char;
                file += 1;
            }
        }
    });
    return pieces;
}

const colorOf = (piece) => (piece === piece.toUpperCase() ? "white" : "black");
const otherColor = (color) => (color === "white" ? "black" : "white");
const capitalize = (text) => text.charAt(0).toUpperCase() + text.slice(1);

// The colour shown at the bottom of the board.
function bottomColor() {
    const natural = state.mode === "ai" ? state.humanColor : "white";
    return state.flipped ? otherColor(natural) : natural;
}

function legalMovesFrom(square) {
    return state.game.legal_moves.filter((uci) => uci.startsWith(square));
}

function isAiTurn() {
    return state.mode === "ai" && state.game && !state.game.game_over
        && state.game.turn !== state.humanColor;
}

function humanCanMove() {
    return state.game && !state.game.game_over && !state.thinking && !isAiTurn();
}

// ---------------------------------------------------------------------------
// Drawing
// ---------------------------------------------------------------------------

function render() {
    if (!state.game) return;
    renderBoard();
    renderPlayers();
    renderHistory();
    renderStatus();
}

function renderBoard() {
    const boardEl = $("chessboard");
    boardEl.innerHTML = "";

    const pieces = parseFen(state.game.fen);
    const whiteAtBottom = bottomColor() === "white";
    const ranks = whiteAtBottom ? [8, 7, 6, 5, 4, 3, 2, 1] : [1, 2, 3, 4, 5, 6, 7, 8];
    const files = whiteAtBottom ? FILES : [...FILES].reverse().join("");

    const last = state.game.last_move;
    const hint = state.hintMove;
    const targets = new Set(
        state.selected ? legalMovesFrom(state.selected).map((uci) => uci.slice(2, 4)) : []
    );

    ranks.forEach((rank, row) => {
        [...files].forEach((file, column) => {
            const square = file + rank;
            const piece = pieces[square];
            const isLight = (FILES.indexOf(file) + rank) % 2 === 0;

            const el = document.createElement("button");
            el.type = "button";
            el.className = `square ${isLight ? "light" : "dark"}`;
            el.dataset.square = square;
            if (last && (last.slice(0, 2) === square || last.slice(2, 4) === square)) el.classList.add("last-move");
            if (hint && (hint.slice(0, 2) === square || hint.slice(2, 4) === square)) el.classList.add("hint");
            if (state.selected === square) el.classList.add("selected");
            if (state.game.check_square === square) el.classList.add("in-check");
            if (targets.has(square)) el.classList.add(piece ? "capture-target" : "move-target");

            let label = square;
            if (piece) {
                const span = document.createElement("span");
                span.className = `piece ${colorOf(piece)}`;
                span.textContent = PIECE_SYMBOLS[piece.toLowerCase()] + "︎";
                el.appendChild(span);
                label += `, ${colorOf(piece)} ${PIECE_NAMES[piece.toLowerCase()]}`;
            }
            el.setAttribute("aria-label", label);

            // Coordinates along the left and bottom edges.
            if (column === 0) el.appendChild(coordinate("rank", rank));
            if (row === 7) el.appendChild(coordinate("file", file));

            el.addEventListener("click", () => onSquareClick(square));
            boardEl.appendChild(el);
        });
    });
}

function coordinate(kind, text) {
    const span = document.createElement("span");
    span.className = `coord coord-${kind}`;
    span.textContent = text;
    return span;
}

function playerName(color) {
    if (state.mode === "ai") {
        if (color === state.humanColor) return "You";
        const settings = searchSettings();
        return `AI (${ALGORITHM_LABELS[settings.algorithm]}, depth ${settings.depth})`;
    }
    if (state.mode === "multiplayer") return color === "white" ? "Player 1" : "Player 2";
    return capitalize(color);
}

function renderPlayers() {
    const bottom = bottomColor();
    const top = otherColor(bottom);
    // Show the colour next to the name, unless the name already is the colour.
    for (const [position, color] of [["bottom", bottom], ["top", top]]) {
        const name = playerName(color);
        $(`${position}-player-name`).textContent = name;
        $(`${position}-player-color`).textContent = name === capitalize(color) ? "" : capitalize(color);
    }

    const toMove = state.game.game_over ? null : state.game.turn;
    $("bottom-player").classList.toggle("to-move", toMove === bottom);
    $("top-player").classList.toggle("to-move", toMove === top);
}

function renderHistory() {
    const list = $("move-history");
    list.innerHTML = "";
    const moves = state.game.san_history;
    // Work out who moved first (a loaded FEN may start with Black to move).
    const firstColor = moves.length % 2 === 0 ? state.game.turn : otherColor(state.game.turn);
    const padded = firstColor === "black" ? ["...", ...moves] : moves;
    for (let i = 0; i < padded.length; i += 2) {
        const item = document.createElement("li");
        item.textContent = padded.slice(i, i + 2).join("  ");
        list.appendChild(item);
    }
    list.scrollTop = list.scrollHeight;
}

function renderStatus(message, isError = false) {
    const status = $("game-status");
    status.classList.toggle("error", isError);
    if (message) {
        status.textContent = message;
        return;
    }
    const game = state.game;
    if (state.thinking) {
        status.textContent = state.mode === "ai" ? "AI is thinking..." : "Analyzing...";
    } else if (game.game_over && game.outcome) {
        const reason = capitalize(game.outcome.termination.replaceAll("_", " "));
        const result = game.outcome.winner ? `${capitalize(game.outcome.winner)} wins` : "Draw";
        status.textContent = `${reason}: ${result} (${game.outcome.result})`;
    } else {
        let text = `${capitalize(game.turn)} to move`;
        if (state.mode === "ai") text += game.turn === state.humanColor ? " (your move)" : "";
        if (game.is_check) text += " - check!";
        status.textContent = text;
    }
}

function showSearch(search) {
    $("best-move-result").textContent = search.san;
    $("evaluation-result").textContent = search.score_text;
    $("nodes-result").textContent = search.nodes.toLocaleString();
    $("time-result").textContent = `${search.time.toFixed(2)} s`;
}

function showError(error) {
    renderStatus(error.message, true);
}

// ---------------------------------------------------------------------------
// Moves
// ---------------------------------------------------------------------------

function onSquareClick(square) {
    if (!humanCanMove()) return;

    const piece = parseFen(state.game.fen)[square];

    if (state.selected) {
        const moves = legalMovesFrom(state.selected).filter((uci) => uci.slice(2, 4) === square);
        if (moves.length === 1) {
            playMove(moves[0]);
            return;
        }
        if (moves.length > 1) {
            choosePromotion(moves);  // e7e8q, e7e8r, e7e8b, e7e8n
            return;
        }
        if (square === state.selected) {
            state.selected = null;
            renderBoard();
            return;
        }
    }

    // Select one of your own pieces (that has a legal move), or clear the selection.
    const isOwnPiece = piece && colorOf(piece) === state.game.turn;
    state.selected = isOwnPiece && legalMovesFrom(square).length ? square : null;
    renderBoard();
}

function choosePromotion(moves) {
    const dialog = $("promotion-dialog");
    const choices = $("promotion-choices");
    choices.innerHTML = "";
    for (const pieceLetter of ["q", "r", "b", "n"]) {
        const uci = moves.find((move) => move.endsWith(pieceLetter));
        if (!uci) continue;
        const button = document.createElement("button");
        button.type = "button";
        button.className = `promotion-choice piece ${state.game.turn}`;
        button.textContent = PIECE_SYMBOLS[pieceLetter] + "︎";
        button.setAttribute("aria-label", PIECE_NAMES[pieceLetter]);
        button.addEventListener("click", () => {
            dialog.hidden = true;
            playMove(uci);
        });
        choices.appendChild(button);
    }
    dialog.hidden = false;
    choices.querySelector("button").focus();
}

async function playMove(uci) {
    state.selected = null;
    state.hintMove = null;
    try {
        state.game = await api("/api/move", { uci });
    } catch (error) {
        showError(error);
        return;
    }
    render();
    await afterPositionChange();
}

// After any change to the position: let the AI reply, or analyze.
async function afterPositionChange() {
    if (!state.game || state.game.game_over) return;
    if (isAiTurn()) {
        await requestAiMove();
    } else if (state.mode === "analysis") {
        await findBestMove();
    }
}

async function requestAiMove() {
    setThinking(true);
    try {
        const data = await api("/api/ai-move", searchSettings());
        state.game = data;
        showSearch(data.search);
    } catch (error) {
        setThinking(false);
        render();
        showError(error);
        return;
    }
    setThinking(false);
    render();
}

async function findBestMove() {
    if (!state.game || state.game.game_over) return;
    setThinking(true);
    try {
        const data = await api("/api/best-move", searchSettings());
        state.game = data;
        state.hintMove = data.search.move;
        showSearch(data.search);
    } catch (error) {
        setThinking(false);
        render();
        showError(error);
        return;
    }
    setThinking(false);
    render();
}

// While the AI is thinking, lock the controls so the position can't change under it.
function setThinking(thinking) {
    state.thinking = thinking;
    document.body.classList.toggle("thinking", thinking);
    document.querySelectorAll("button, select, input").forEach((el) => {
        if (el.closest("#chessboard") || el.closest("#promotion-dialog")) return;
        el.disabled = thinking;
    });
    if (!thinking) updateSettingsUi();
    renderStatus();
}

// ---------------------------------------------------------------------------
// Controls
// ---------------------------------------------------------------------------

async function newGame() {
    state.selected = null;
    state.hintMove = null;
    try {
        state.game = await api("/api/reset", {});
    } catch (error) {
        showError(error);
        return;
    }
    render();
    await afterPositionChange();
}

async function undoMove() {
    // Against the AI, take back the AI's reply and your move, so it's your turn again.
    let count = 1;
    if (state.mode === "ai" && state.game.turn === state.humanColor) count = 2;
    state.selected = null;
    state.hintMove = null;
    try {
        state.game = await api("/api/undo", { count });
    } catch (error) {
        showError(error);
        return;
    }
    render();
    if (state.mode === "analysis") await findBestMove();
}

async function loadFen() {
    const fen = $("fen-input").value.trim();
    if (!fen) return;
    state.selected = null;
    state.hintMove = null;
    try {
        state.game = await api("/api/load-fen", { fen });
    } catch (error) {
        showError(error);
        return;
    }
    render();
    await afterPositionChange();
}

async function setMode(mode) {
    state.mode = mode;
    state.selected = null;
    state.hintMove = null;
    state.flipped = false;
    for (const [id, value] of [["multiplayer-mode", "multiplayer"], ["ai-mode", "ai"], ["analysis-mode", "analysis"]]) {
        $(id).classList.toggle("active", value === mode);
    }
    updateSettingsUi();
    render();
    await afterPositionChange();
}

// Keep the settings sensible and explain what they cost.
function updateSettingsUi() {
    const algorithm = $("algorithm").value;
    const depthSelect = $("search-depth");
    const maxDepth = MAX_DEPTH[algorithm];
    for (const option of depthSelect.options) {
        option.disabled = Number(option.value) > maxDepth;
    }
    if (Number(depthSelect.value) > maxDepth) depthSelect.value = String(maxDepth);

    $("player-color").disabled = state.thinking || state.mode !== "ai";

    const depth = Number(depthSelect.value);
    const hints = [];
    if (algorithm === "minimax") {
        hints.push("Plain minimax searches every move, so it is slow: depth 3 can take minutes in busy positions.");
    } else if (depth === 5) {
        hints.push("Depth 5 can take 15-20 s per move in busy positions.");
    } else if (depth === 4) {
        hints.push("Depth 4 usually takes under a second per move, a few seconds at most.");
    }
    if (!$("quiescence").checked) {
        hints.push("Without quiescence search the AI can blunder pieces at the edge of its search (the horizon effect).");
    }
    $("search-hint").textContent = hints.join(" ");
}

async function onSettingsChange() {
    updateSettingsUi();
    if (state.game) renderPlayers();
}

async function onColorChange() {
    state.humanColor = $("player-color").value;
    state.flipped = false;
    state.selected = null;
    render();
    await afterPositionChange();
}

function setUpControls() {
    $("multiplayer-mode").addEventListener("click", () => setMode("multiplayer"));
    $("ai-mode").addEventListener("click", () => setMode("ai"));
    $("analysis-mode").addEventListener("click", () => setMode("analysis"));

    $("reset-btn").addEventListener("click", newGame);
    $("undo-btn").addEventListener("click", undoMove);
    $("flip-btn").addEventListener("click", () => {
        state.flipped = !state.flipped;
        render();
    });
    $("best-move-btn").addEventListener("click", findBestMove);
    $("load-fen-btn").addEventListener("click", loadFen);
    $("fen-input").addEventListener("keydown", (event) => {
        if (event.key === "Enter") loadFen();
    });

    for (const id of ["algorithm", "evaluation", "search-depth", "quiescence"]) {
        $(id).addEventListener("change", onSettingsChange);
    }
    $("player-color").addEventListener("change", onColorChange);

    $("promotion-cancel").addEventListener("click", () => {
        $("promotion-dialog").hidden = true;
        state.selected = null;
        renderBoard();
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !$("promotion-dialog").hidden) $("promotion-cancel").click();
    });
}

async function init() {
    setUpControls();
    updateSettingsUi();
    try {
        state.game = await api("/api/state");
    } catch (error) {
        showError(error);
        return;
    }
    render();
    await afterPositionChange();
}

init();

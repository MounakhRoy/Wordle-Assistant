from __future__ import annotations

import streamlit as st
import collections
import math
from pathlib import Path

# ================================
# Helpers
# ================================

GRAY = "\u2b1b"   # black square
YELLOW = "\U0001f7e8"  # yellow square
GREEN = "\U0001f7e9"   # green square

FEEDBACK_MAP = {
    "g": GREEN, "\U0001f7e9": GREEN,
    "y": YELLOW, "\U0001f7e8": YELLOW,
    "b": GRAY, "\u2b1b": GRAY, "\u2b1c": GRAY,
    ".": GRAY, "-": GRAY, "x": GRAY, "0": GRAY, "_": GRAY,
}


def normalize_feedback(s: str) -> str:
    """Map various inputs to a canonical 5-char pattern (green/yellow/gray)."""
    s = (s or "").strip().lower()
    if len(s) != 5:
        return ""
    out = []
    for ch in s:
        mapped = FEEDBACK_MAP.get(ch)
        if mapped is None:
            return ""
        out.append(mapped)
    return "".join(out)


# ================================
# Wordle Solver Class
# ================================

class WordleSolver:
    def __init__(self, word_list: list[str]):
        self.all_words = list(word_list)
        self.candidates = set(word_list)
        self.history: list[str] = []
        self.feedbacks: list[str] = []

    # --- core matching ---

    @staticmethod
    def compute_feedback(guess: str, target: str) -> str:
        """Compute the feedback pattern that 'target' would produce for 'guess'."""
        result = [GRAY] * 5
        target_counts = collections.Counter(target)

        for i, (g, t) in enumerate(zip(guess, target)):
            if g == t:
                result[i] = GREEN
                target_counts[g] -= 1

        for i, g in enumerate(guess):
            if result[i] == GRAY and target_counts.get(g, 0) > 0:
                result[i] = YELLOW
                target_counts[g] -= 1

        return "".join(result)

    # --- filtering ---

    def apply_feedback(self, guess: str, feedback: str):
        """Filter candidates using (guess, feedback) and record history."""
        normalized = normalize_feedback(feedback)
        if not normalized:
            raise ValueError("Feedback must be 5 chars using g/y/b or green/yellow/black emojis.")

        self.candidates = {
            w for w in self.candidates
            if w != guess and self.compute_feedback(guess, w) == normalized
        }
        self.history.append(guess)
        self.feedbacks.append(normalized)

    # --- scoring strategies ---

    def _positional_frequency_score(self, word: str, pos_freq: list[dict]) -> float:
        """Score a word by how common each letter is *at its position*."""
        seen = set()
        score = 0.0
        for i, ch in enumerate(word):
            if ch not in seen:
                score += pos_freq[i].get(ch, 0)
                seen.add(ch)
        return score

    def _entropy_score(self, guess: str) -> float:
        """Expected information gain (Shannon entropy) of a guess over candidates."""
        pattern_counts: dict[str, int] = collections.Counter()
        for w in self.candidates:
            pattern_counts[self.compute_feedback(guess, w)] += 1

        n = len(self.candidates)
        entropy = 0.0
        for count in pattern_counts.values():
            p = count / n
            if p > 0:
                entropy -= p * math.log2(p)
        return entropy

    def best_guess(self, use_entropy: bool = True) -> str | None:
        """Pick the best next guess from the remaining candidates."""
        if not self.candidates:
            return None

        n = len(self.candidates)

        # For very small sets, just pick by positional frequency (fast)
        if n <= 2:
            return sorted(self.candidates)[0]

        # Build positional letter frequency from remaining candidates
        pos_freq: list[dict[str, float]] = [{} for _ in range(5)]
        for word in self.candidates:
            for i, ch in enumerate(word):
                pos_freq[i][ch] = pos_freq[i].get(ch, 0) + 1

        # For large candidate pools, entropy is too slow — use positional frequency
        if n > 200 or not use_entropy:
            best_word, best_score = None, -1.0
            for word in self.candidates:
                score = self._positional_frequency_score(word, pos_freq)
                if score > best_score:
                    best_score, best_word = score, word
            return best_word

        # Entropy-based ranking (most informative guess)
        best_word, best_entropy = None, -1.0
        for word in self.candidates:
            ent = self._entropy_score(word)
            if ent > best_entropy or (ent == best_entropy and word < (best_word or "")):
                best_entropy, best_word = ent, word
        return best_word

    # --- letter knowledge for keyboard coloring ---

    def letter_states(self) -> dict[str, str]:
        """Return known state per letter: 'green', 'yellow', 'gray', or absent."""
        states: dict[str, str] = {}
        for guess, fb in zip(self.history, self.feedbacks):
            for ch, color in zip(guess, fb):
                if color == GREEN:
                    states[ch] = "green"
                elif color == YELLOW and states.get(ch) != "green":
                    states[ch] = "yellow"
                elif color == GRAY and ch not in states:
                    states[ch] = "gray"
        return states


# ================================
# Streamlit UI — Wordle Theme
# ================================

st.set_page_config(page_title="Wordle Assistant", page_icon=GREEN, layout="centered")

# --- Custom CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

/* Global */
.stApp {
    font-family: 'Inter', sans-serif;
}

/* Title area */
.wordle-title {
    text-align: center;
    font-size: 2.2rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    margin-bottom: 0.1em;
    color: inherit;
}
.wordle-subtitle {
    text-align: center;
    font-size: 0.95rem;
    opacity: 0.55;
    margin-bottom: 1.5em;
}

/* Tile grid */
.tile-row {
    display: flex;
    justify-content: center;
    gap: 6px;
    margin-bottom: 6px;
}
.tile {
    width: 58px;
    height: 58px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.7rem;
    font-weight: 700;
    text-transform: uppercase;
    border-radius: 4px;
    color: #ffffff;
    letter-spacing: 0.04em;
}
.tile-green  { background-color: #6aaa64; }
.tile-yellow { background-color: #c9b458; }
.tile-gray   { background-color: #787c7e; }
.tile-empty  {
    background: transparent;
    border: 2px solid currentColor;
    opacity: 0.2;
    color: inherit;
}

/* Keyboard */
.keyboard-row {
    display: flex;
    justify-content: center;
    gap: 5px;
    margin-bottom: 5px;
}
.key {
    min-width: 34px;
    height: 48px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.82rem;
    font-weight: 600;
    text-transform: uppercase;
    border-radius: 5px;
    color: inherit;
    background: rgba(128, 128, 128, 0.22);
}
.key-green  { background-color: #6aaa64; color: #fff; }
.key-yellow { background-color: #c9b458; color: #fff; }
.key-gray   { background-color: #787c7e; color: #fff; }

/* Suggestion box */
.suggestion-box {
    text-align: center;
    padding: 1.4em;
    margin: 1em auto;
    border-radius: 12px;
    background: linear-gradient(135deg, #6aaa64 0%, #538d4e 100%);
    color: #ffffff;
    max-width: 420px;
}
.suggestion-box .word {
    font-size: 2.6rem;
    font-weight: 700;
    letter-spacing: 0.18em;
    text-transform: uppercase;
}
.suggestion-box .meta {
    font-size: 0.88rem;
    opacity: 0.9;
    margin-top: 0.3em;
}

/* No candidates */
.no-candidates {
    text-align: center;
    padding: 1em;
    margin: 1em auto;
    border-radius: 12px;
    background: #787c7e;
    color: #ffffff;
    font-weight: 600;
    max-width: 420px;
}

/* Stats strip */
.stats-strip {
    display: flex;
    justify-content: center;
    gap: 2em;
    margin: 0.8em 0;
}
.stat-item {
    text-align: center;
}
.stat-num {
    font-size: 1.5rem;
    font-weight: 700;
    color: inherit;
}
.stat-label {
    font-size: 0.75rem;
    opacity: 0.5;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
</style>
""", unsafe_allow_html=True)

# --- Title ---
st.markdown('<div class="wordle-title">WORDLE ASSISTANT</div>', unsafe_allow_html=True)
st.markdown('<div class="wordle-subtitle">Enter your guess and feedback to get the best next word</div>', unsafe_allow_html=True)

# --- Load words ---
words_path = Path(__file__).parent / "words.txt"
with open(words_path) as f:
    words = [w.strip().lower() for w in f if len(w.strip()) == 5]

# --- Session state ---
if "solver" not in st.session_state:
    st.session_state.solver = WordleSolver(words)
    st.session_state.ui_history: list[tuple[str, str]] = []

solver: WordleSolver = st.session_state.solver


# --- Render tile grid ---
def render_tile_grid(history: list[tuple[str, str]]):
    color_map = {GREEN: "green", YELLOW: "yellow", GRAY: "gray"}
    html_rows = []
    for guess, fb in history:
        tiles = []
        for ch, color in zip(guess, fb):
            css = f"tile tile-{color_map.get(color, 'gray')}"
            tiles.append(f'<div class="{css}">{ch}</div>')
        html_rows.append(f'<div class="tile-row">{"".join(tiles)}</div>')

    # Add empty rows to fill up to 6
    for _ in range(6 - len(history)):
        tiles = ['<div class="tile tile-empty">&nbsp;</div>'] * 5
        html_rows.append(f'<div class="tile-row">{"".join(tiles)}</div>')

    st.markdown("".join(html_rows), unsafe_allow_html=True)


# --- Render keyboard ---
def render_keyboard(states: dict[str, str]):
    rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
    html = []
    for row in rows:
        keys = []
        for ch in row:
            css_class = f"key key-{states[ch]}" if ch in states else "key"
            keys.append(f'<div class="{css_class}">{ch}</div>')
        html.append(f'<div class="keyboard-row">{"".join(keys)}</div>')
    st.markdown("".join(html), unsafe_allow_html=True)


# --- Stats strip ---
def render_stats(solver: WordleSolver):
    turns = len(solver.history)
    remaining = len(solver.candidates)
    total = len(solver.all_words)
    eliminated = total - remaining
    html = f"""
    <div class="stats-strip">
        <div class="stat-item"><div class="stat-num">{turns}</div><div class="stat-label">Turns</div></div>
        <div class="stat-item"><div class="stat-num">{remaining}</div><div class="stat-label">Remaining</div></div>
        <div class="stat-item"><div class="stat-num">{eliminated}</div><div class="stat-label">Eliminated</div></div>
        <div class="stat-item"><div class="stat-num">{total}</div><div class="stat-label">Total Words</div></div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


# --- Input form ---
st.markdown("#### Enter Feedback")
c1, c2 = st.columns(2)
with c1:
    guess = st.text_input("Your guess (5 letters)", "", max_chars=5, key="guess_input").strip().lower()
with c2:
    fb_input = st.text_input("Feedback (g/y/b)", "", max_chars=5, key="fb_input",
                             help="g = green, y = yellow, b = black/gray").strip()

b1, b2 = st.columns(2)
with b1:
    apply = st.button("Submit", type="primary", use_container_width=True)
with b2:
    reset = st.button("Reset Game", use_container_width=True)

if reset:
    st.session_state.solver = WordleSolver(words)
    st.session_state.ui_history = []
    st.rerun()

if apply:
    if len(guess) != 5 or not guess.isalpha():
        st.error("Please enter a valid 5-letter word.")
    elif not normalize_feedback(fb_input):
        st.error("Feedback must be 5 chars: g (green), y (yellow), b (gray).")
    else:
        try:
            solver.apply_feedback(guess, fb_input)
            st.session_state.ui_history.append((guess, normalize_feedback(fb_input)))
            st.rerun()
        except ValueError as e:
            st.error(str(e))

# --- Suggestion ---
next_guess = solver.best_guess()
if next_guess:
    st.markdown(
        f'<div class="suggestion-box">'
        f'<div class="meta">Suggested Next Guess</div>'
        f'<div class="word">{next_guess}</div>'
        f'<div class="meta">{len(solver.candidates)} candidates remaining</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        '<div class="no-candidates">No candidates left — check your feedback or reset.</div>',
        unsafe_allow_html=True,
    )

st.markdown("---")

# --- Tile grid ---
render_tile_grid(st.session_state.ui_history)

# --- Stats ---
render_stats(solver)

# --- Keyboard ---
st.markdown("#### Keyboard")
render_keyboard(solver.letter_states())

# --- Candidate preview ---
if solver.candidates and len(solver.candidates) <= 20:
    with st.expander(f"Show all {len(solver.candidates)} candidates"):
        cols = st.columns(5)
        for i, w in enumerate(sorted(solver.candidates)):
            cols[i % 5].code(w.upper())

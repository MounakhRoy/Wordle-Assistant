# Wordle Assistant

A Streamlit-based Wordle solver that suggests optimal next guesses using entropy and positional frequency analysis. Works in both light and dark mode.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.24%2B-red)

## Features

- **Smart suggestions** — Uses Shannon entropy for small candidate pools and positional letter frequency for large ones
- **Visual tile grid** — Wordle-style colored tiles showing your guess history
- **Live keyboard** — Letters colored green/yellow/gray based on known information
- **Stats strip** — Tracks turns, remaining candidates, and eliminated words
- **Light & dark mode** — Adaptive UI that works with any Streamlit theme
- **Candidate preview** — Shows all remaining words when the pool is 20 or fewer

## Getting Started

### Prerequisites

- Python 3.9 or higher

### Installation

```bash
git clone https://github.com/MounakhRoy/wordle-assistant.git
cd wordle-assistant
pip install -r requirements.txt
```

### Running

```bash
streamlit run wordle_assistant.py
```

The app will open in your browser at `http://localhost:8501`.

## How to Use

1. Play Wordle in your browser as usual
2. Type the word you guessed into the **Your guess** field
3. Enter the feedback Wordle gave you in the **Feedback** field:
   - `g` = green (correct letter, correct position)
   - `y` = yellow (correct letter, wrong position)
   - `b` = gray/black (letter not in the word)
4. Click **Submit** — the assistant will suggest your next best guess
5. Repeat until solved

### Example

If you guessed `crane` and got green-gray-yellow-gray-green:

- Guess: `crane`
- Feedback: `gbygb`

## How It Works

The solver maintains a candidate pool filtered by each round of feedback. For picking the next guess:

- **Entropy scoring** (pools <= 200 words): Ranks each candidate by expected information gain — the guess that best splits the remaining possibilities
- **Positional frequency** (pools > 200 words): Scores words by how common each letter is at its specific position, preferring words with distinct letters

## Project Structure

```
wordle_final_project/
├── wordle_assistant.py   # Solver logic + Streamlit UI
├── words.txt             # 5-letter word list
├── requirements.txt      # Python dependencies
├── .gitignore            # Git ignore rules
└── README.md             # This file
```

## License

MIT

import random, pathlib
BASE = pathlib.Path(__file__).parent / "words"

def load_words(difficulty="medium"):
    path = BASE / {
        "easy": "easy.txt",
        "medium": "medium.txt",
        "hard": "hard.txt"
    }.get(difficulty, "medium.txt")
    txt = path.read_text(encoding="utf-8")
    words = [w.strip() for w in txt.splitlines() if w.strip()]
    return words

def pick_word(difficulty="medium"):
    words = load_words(difficulty)
    return random.choice(words).lower()

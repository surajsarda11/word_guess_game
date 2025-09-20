# Word Guess — Command Line (2-player & Local) 🎮
This is a full-featured command-line Word Guess game supporting:
- Local 2-player (pass-and-play)
- Remote 2-player over TCP sockets (host & join)
- Difficulty selection (Easy / Medium / Hard)
- Hint system (reveal a letter or category)
- Fun challenges after 3 consecutive wrong guesses
- Timer-per-turn (optional; requires `inputimeout` on some platforms)
- Leaderboard stored locally (accumulates scores)
- Post-game learning: shows word definition & synonyms (uses NLTK WordNet if available)
- Randomized words using included word lists for difficulty levels

## Requirements
- Python 3.8+
- Suggested: create a venv
- Install dependencies:
  ```
  pip install -r requirements.txt
  ```
  If you want definitions via NLTK WordNet:
  ```
  python -m nltk.downloader wordnet omw-1.4
  ```

## How to run
- Local pass-and-play:
  python main.py --mode local
  ```
- Host a remote game (acts as server):
  python main.py --mode host --port 5000
  ip address: ipconfig and get the ipv4 
  ```
- Join a remote game (client):
  python main.py --mode join --host 127.0.0.1 --port 5000
  ```
- example:
  hosting sever ip is 10.250.10.133 
  then to join: python main.py --mode join --host 10.250.10.133 --port 5000
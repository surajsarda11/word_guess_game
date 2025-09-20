import random, json, pathlib, time
LB_FILE = pathlib.Path(__file__).parent / "leaderboard.json"

def current_ts():
    return int(time.time())

def read_leaderboard():
    if LB_FILE.exists():
        return json.loads(LB_FILE.read_text(encoding="utf-8"))
    return {}

def write_leaderboard(data):
    LB_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def add_score(player_name, points):
    lb = read_leaderboard()
    if player_name not in lb:
        lb[player_name] = {"score": 0, "last_seen": current_ts()}
    lb[player_name]["score"] += points
    lb[player_name]["last_seen"] = current_ts()
    write_leaderboard(lb)

DARES = [
    "Send a silly emoji combo in chat!",
    "Try to do 5 jumping jacks (or pretend) 🏃",
    "Say the alphabet backwards in 10 seconds!",
    "Make up a 2-line poem about potatoes 🥔",
    "Type your best funny face using keyboard characters"
]

def random_dare():
    return random.choice(DARES)

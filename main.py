import argparse, threading, time, sys, os
from word_source import pick_word, load_words
from utils import add_score, random_dare, read_leaderboard
import utils
import socket, json

# Optional imports
try:
    from inputimeout import inputimeout, TimeoutOccurred
    INPUT_TIMEOUT_AVAILABLE = True
except Exception:
    INPUT_TIMEOUT_AVAILABLE = False

# Optional NLTK
try:
    import nltk
    from nltk.corpus import wordnet
    NLTK_AVAILABLE = True
except Exception:
    NLTK_AVAILABLE = False

# -------------------------
# --- Existing functions ---
# -------------------------
def get_definition(word):
    if not NLTK_AVAILABLE:
        return None
    syns = wordnet.synsets(word)
    if not syns:
        return None
    lemmas = syns[0].lemma_names()[:5]
    definition = syns[0].definition()
    return {"definition": definition, "synonyms": lemmas}

def reveal_letter(word, revealed):
    # reveal a letter not yet revealed
    import random
    candidates = [i for i,c in enumerate(word) if revealed[i]=='_']
    if not candidates:
        return revealed
    i = random.choice(candidates)
    lst = list(revealed)
    lst[i] = word[i]
    return "".join(lst)

def display_state(revealed, wrong_guesses, guesses_left, players, current_player_idx):
    print()
    print("Word: ", " ".join(revealed))
    print(f"Wrong guesses: {', '.join(sorted(wrong_guesses)) if wrong_guesses else '(none)'}")
    print(f"Guesses left: {guesses_left}")
    print(f"Players: {players} | Current: {players[current_player_idx]}")
    print()

def play_round_word(word, players, starting_idx=0, timer_per_turn=None, hints_allowed=1, fun_dares=True):
    word = word.lower()
    revealed = "".join([c if not c.isalpha() else '_' for c in word])
    wrong_guesses = set()
    correct = set()
    guesses_left = 6
    current_idx = starting_idx
    consecutive_wrongs = 0

    while True:
        display_state(revealed, wrong_guesses, guesses_left, players, current_idx)
        prompt = f"{players[current_idx]}'s guess (single letter or whole word). Type 'hint' to use a hint ({hints_allowed} left): "
        try:
            if timer_per_turn and INPUT_TIMEOUT_AVAILABLE:
                s = inputimeout(prompt=prompt, timeout=timer_per_turn).strip()
            else:
                s = input(prompt).strip()
        except Exception:
            # either TimeoutOccurred or other input error
            print("Time's up! Turn skipped.")
            s = ""
        if not s:
            # treat as wrong
            guesses_left -= 1
            consecutive_wrongs += 1
            print("No input detected — counted as a wrong guess.")
        else:
            s = s.lower()
            if s == 'hint':
                if hints_allowed > 0:
                    # reveal a letter
                    revealed = reveal_letter(word, revealed)
                    hints_allowed -= 1
                    print("A letter was revealed for you!")
                    consecutive_wrongs = 0
                else:
                    print("No hints left.")
                # next player's turn
                current_idx = (current_idx + 1) % len(players)
                continue
            # whole-word guess
            if len(s) > 1:
                if s == word:
                    print(f"{players[current_idx]} guessed the whole word and wins!")
                    return players[current_idx], True
                else:
                    print("Wrong whole-word guess.")
                    guesses_left -= 1
                    consecutive_wrongs += 1
            else:
                # letter guess
                letter = s
                if letter in word:
                    print("Good guess! Letter present.")
                    new_revealed = list(revealed)
                    for i,ch in enumerate(word):
                        if ch == letter:
                            new_revealed[i] = letter
                    revealed = "".join(new_revealed)
                    consecutive_wrongs = 0
                    if '_' not in revealed:
                        print(f"Word fully revealed! {players[current_idx]} wins!")
                        return players[current_idx], True
                else:
                    print("Letter not in word.")
                    wrong_guesses.add(letter)
                    guesses_left -= 1
                    consecutive_wrongs += 1

        # fun dare after 3 consecutive wrongs
        if fun_dares and consecutive_wrongs >= 3:
            print("--- Fun challenge triggered for failing 3 consecutive times! ---")
            print(random_dare())
            consecutive_wrongs = 0
            # small penalty: remove one guess
            guesses_left = max(0, guesses_left-1)

        if guesses_left <= 0:
            print(f"No guesses left. Word was: {word}")
            return None, False

        # next player
        current_idx = (current_idx + 1) % len(players)

def single_player(args):
    player = input("Enter your name: ").strip() or "Player1"
    total_points = 0
    while True:
        diff = input("Select difficulty (easy/medium/hard): ").strip().lower() or "medium"
        word = pick_word(diff)
        winner, won = play_round_word(word, [player], 0, timer_per_turn=args.timer, hints_allowed=2)
        if won:
            print(f"{player} earned 10 points!")
            total_points += 10
            add_score(player, 10)
        else:
            print("Round lost.")
        print(f"Your total points: {total_points}")
        if input("Play again? (y/n): ").strip().lower() != 'y':
            break


def local_pass_and_play(args):
    p1 = input("Enter Player 1 name: ").strip() or "Player1"
    p2 = input("Enter Player 2 name: ").strip() or "Player2"
    players = [p1, p2]
    total_points = {p1:0, p2:0}

    while True:
        diff = input("Select difficulty (easy/medium/hard): ").strip().lower() or "medium"
        word = pick_word(diff)
        winner, won = play_round_word(word, players, 0, timer_per_turn=args.timer, hints_allowed=1)
        if winner:
            print(f"{winner} earned 10 points!")
            total_points[winner] += 10
            add_score(winner, 10)
        else:
            print("No one won this round.")
        print("Scores:", total_points)
        if input("Play again? (y/n): ").strip().lower() != 'y':
            break

# --- Simple server / client for remote 2-player ---
def run_host(args):
    host = '0.0.0.0'
    port = int(args.port)
    print(f"Hosting on {host}:{port}. Waiting for one player to join...")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, port))
        s.listen(1)
        conn, addr = s.accept()
        print('Connected by', addr)
        with conn:
            # handshake: get remote name
            data = conn.recv(4096)
            try:
                obj = json.loads(data.decode('utf-8'))
                remote_name = obj.get('name','Remote')
            except Exception:
                remote_name = 'Remote'

            local_name = input("Your name (host): ").strip() or "Host"
            # send host info
            conn.sendall(json.dumps({'name': local_name}).encode('utf-8'))
            players = [local_name, remote_name]
            difficulty = input("Select difficulty (easy/medium/hard): ").strip().lower() or 'medium'
            word = pick_word(difficulty)
            # send start info
            conn.sendall(json.dumps({'action':'start','difficulty':difficulty}).encode('utf-8'))
            print("Game starting. Server manages the word. Turns alternate.")
            starting_idx = 0
            # play locally with remote using simple protocol
            winner, won = play_networked_word_server(word, conn, players, starting_idx, args.timer)
            if winner:
                print(f"Winner: {winner}")
                add_score(winner, 10)
            else:
                print("Round ended. No winner.")

def play_networked_word_server(word, conn, players, starting_idx, timer_per_turn):
    # This function will alternate turns: server is player 0, client player 1
    word = word.lower()
    revealed = "".join([c if not c.isalpha() else '_' for c in word])
    wrong_guesses = set()
    guesses_left = 6
    current_idx = starting_idx
    consecutive_wrongs = 0
    player_names = players

    while True:
        # send state to client
        state = {
            'type':'state',
            'revealed': revealed,
            'wrong_guesses': list(wrong_guesses),
            'guesses_left': guesses_left,
            'current_idx': current_idx,
            'players': player_names
        }
        conn.sendall(json.dumps(state).encode('utf-8'))

        # if it's server's turn, read input locally
        if current_idx == 0:
            print()
            print('Your turn (server).')
            display_local = lambda: print('Word:', ' '.join(revealed))
            display_local()
            try:
                if timer_per_turn and INPUT_TIMEOUT_AVAILABLE:
                    guess = inputimeout(prompt='Your guess: ', timeout=timer_per_turn).strip()
                else:
                    guess = input('Your guess: ').strip()
            except Exception:
                print('Timed out. counted as wrong.')
                guess = ''
            # send action to client for transparency
            conn.sendall(json.dumps({'type':'action','from':0,'guess':guess}).encode('utf-8'))
        else:
            # wait for client's action message
            print('Waiting for remote player to act...')
            data = conn.recv(8192)
            if not data:
                print('Client disconnected.')
                return None, False
            try:
                msg = json.loads(data.decode('utf-8'))
                if msg.get('type') == 'action':
                    guess = msg.get('guess','')
                else:
                    guess = ''
            except Exception:
                guess = ''

        # process guess
        if not guess:
            guesses_left -= 1
            consecutive_wrongs += 1
        else:
            g = guess.lower().strip()
            if g == 'hint':
                revealed = reveal_letter(word, revealed)
                consecutive_wrongs = 0
                # notify client
                conn.sendall(json.dumps({'type':'hint','revealed':revealed}).encode('utf-8'))
                current_idx = (current_idx+1)%2
                continue
            if len(g) > 1:
                if g == word:
                    # broadcast win
                    conn.sendall(json.dumps({'type':'result','winner':player_names[current_idx]}).encode('utf-8'))
                    return player_names[current_idx], True
                else:
                    guesses_left -= 1
                    consecutive_wrongs += 1
            else:
                if g in word:
                    new_revealed = list(revealed)
                    for i,ch in enumerate(word):
                        if ch == g:
                            new_revealed[i] = g
                    revealed = ''.join(new_revealed)
                    consecutive_wrongs = 0
                    if '_' not in revealed:
                        conn.sendall(json.dumps({'type':'result','winner':player_names[current_idx]}).encode('utf-8'))
                        return player_names[current_idx], True
                else:
                    wrong_guesses.add(g)
                    guesses_left -= 1
                    consecutive_wrongs += 1

        if consecutive_wrongs >= 3:
            # send dare to client
            d = random_dare()
            conn.sendall(json.dumps({'type':'dare','text':d}).encode('utf-8'))
            consecutive_wrongs = 0
            guesses_left = max(0, guesses_left-1)

        if guesses_left <= 0:
            conn.sendall(json.dumps({'type':'end','word':word}).encode('utf-8'))
            return None, False

        current_idx = (current_idx+1)%2

def run_join(args):
    host = args.host or '127.0.0.1'
    port = int(args.port)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host,port))
        myname = input('Your name (client): ').strip() or 'Client'
        # send name
        s.sendall(json.dumps({'name': myname}).encode('utf-8'))
        data = s.recv(4096)
        try:
            obj = json.loads(data.decode('utf-8'))
            host_name = obj.get('name','Host')
        except Exception:
            host_name = 'Host'
        # wait for start
        data = s.recv(4096)
        try:
            start = json.loads(data.decode('utf-8'))
        except Exception:
            start = {}
        print('Game will start. Waiting for server states...')

        # play client side loop
        while True:
            data = s.recv(8192)
            if not data:
                print('Server disconnected.')
                break
            try:
                msg = json.loads(data.decode('utf-8'))
            except Exception:
                continue

            mtype = msg.get('type')
            if mtype == 'state':
                print('\n--- Game state ---')
                print('Word:', ' '.join(msg.get('revealed','')))
                print('Wrong guesses:', msg.get('wrong_guesses'))
                cl = msg.get('current_idx')
                players = msg.get('players', [host_name, myname])
                print('Current player:', players[cl])
                if cl == 1:
                    guess = input('Your guess (or type hint): ').strip()
                    s.sendall(json.dumps({'type':'action','from':1,'guess':guess}).encode('utf-8'))
            elif mtype == 'hint':
                print('Hint used. Revealed now:', msg.get('revealed'))
            elif mtype == 'dare':
                print('--- Fun dare triggered by server ---')
                print(msg.get('text'))
            elif mtype == 'result':
                print('Result: winner ->', msg.get('winner'))
                break
            elif mtype == 'end':
                print('Round ended. Word was:', msg.get('word'))
                break
            elif mtype == 'action':
                # server mirrored its action; ignore
                pass

# -------------------------
# --- Menu / CLI wrapper ---
# -------------------------
def clear_screen():
    try:
        os.system('cls' if os.name == 'nt' else 'clear')
    except Exception:
        pass

def show_leaderboard():
    clear_screen()
    print("=== Leaderboard ===")
    board = read_leaderboard()
    if not board:
        print("No scores yet.")
    else:
        # board may be {name: {"score": int, ...}} or {name: int}
        # create sorted list by score desc
        try:
            items = []
            for name, val in board.items():
                if isinstance(val, dict):
                    score = val.get("score", 0)
                else:
                    try:
                        score = int(val)
                    except Exception:
                        score = 0
                items.append((name, score))
            items.sort(key=lambda x: x[1], reverse=True)
            for i, (name, score) in enumerate(items, start=1):
                print(f"{i}. {name} - {score} pts")
        except Exception:
            # fallback simple print
            for name, val in board.items():
                print(f"{name}: {val}")
    input("\nPress Enter to return to menu...")

def main():
    parser = argparse.ArgumentParser(description="Word Guess Game")
    parser.add_argument("--mode", choices=["menu", "local", "host", "join"], default="menu",
                        help="Game mode: menu (default), local, host, join")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host IP for join mode")
    parser.add_argument("--port", type=int, default=5000, help="Port for host/join")
    parser.add_argument("--timer", type=int, default=0, help="Seconds per turn (0 disables)")
    args = parser.parse_args()

    # If user chose a direct mode via CLI, call directly (preserve old behavior)
    if args.mode == "local":
        local_pass_and_play(args)
        return
    if args.mode == "host":
        run_host(args)
        return
    if args.mode == "join":
        run_join(args)
        return

    # Interactive menu mode (default)
    while True:
        clear_screen()
        print("\n===== WORD GUESS GAME =====")
        print("1. Single Player")
        print("2. Local Pass-and-Play")
        print("3. Two Player - Host Game")
        print("4. Two Player - Join Game")
        print("5. Leaderboard")
        print("6. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            single_player(args)
            input("\nPress Enter to return to menu...")
        elif choice == "2":
            # Use parsed timer value from CLI if provided; else ask
            try:
                t = int(input(f"Enter timer per turn in seconds (0 = none) [current default {args.timer}]: ") or args.timer)
            except Exception:
                t = args.timer
            cli_args = argparse.Namespace(timer=t, port=args.port, host=args.host)
            local_pass_and_play(cli_args)
            input("\nPress Enter to return to menu...")
        elif choice == "3":
            # Host a game
            port_in = input(f"Enter port to host on (default {args.port}): ").strip()
            try:
                port_val = int(port_in) if port_in else args.port
            except Exception:
                port_val = args.port
            timer_in = input(f"Enter timer per turn in seconds (0 = none) [default {args.timer}]: ").strip()
            try:
                timer_val = int(timer_in) if timer_in else args.timer
            except Exception:
                timer_val = args.timer
            host_args = argparse.Namespace(port=port_val, timer=timer_val, host=None)
            run_host(host_args)
            input("\nPress Enter to return to menu...")
        elif choice == "4":
            # Join a game
            host_ip = input("Enter host IP to connect to: ").strip() or args.host
            port_in = input(f"Enter host port (default {args.port}): ").strip()
            try:
                port_val = int(port_in) if port_in else args.port
            except Exception:
                port_val = args.port
            join_args = argparse.Namespace(host=host_ip, port=port_val, timer=args.timer)
            run_join(join_args)
            input("\nPress Enter to return to menu...")
        elif choice == "5":
            show_leaderboard()
        elif choice == "6":
            print("Exiting game. Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")
            time.sleep(0.8)

if __name__ == '__main__':
    main()

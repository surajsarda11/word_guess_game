# Simple wrapper to run join mode directly
from main import run_join, argparse
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', default=5000)
    parser.add_argument('--timer', type=int, default=0)
    args = parser.parse_args()
    run_join(args)

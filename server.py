# Simple wrapper to run host mode directly
from main import run_host, argparse
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', default=5000)
    parser.add_argument('--timer', type=int, default=0)
    args = parser.parse_args()
    run_host(args)

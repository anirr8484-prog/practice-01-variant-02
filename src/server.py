import logging
import sys

from src.rpc import Server


def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    with Server() as server:
        server.serve_forever()


if __name__ == "__main__":
    main()

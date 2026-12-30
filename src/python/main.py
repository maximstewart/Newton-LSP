# Python imports
import argparse
import asyncio
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "libs"))

# Lib imports
from websockets.asyncio.server import serve

# Application imports
from __builtins__ import *
from bridge import handle_connection



PORT             = 9999
MAX_MESSAGE_SIZE = 100 * 1024 * 1024


def parse_arguments():
    parser = argparse.ArgumentParser(description = "Newton LSP Server Bridge")
    parser.add_argument("--verbose", action = "store_true", help = "Log all messages")

    return parser.parse_args()

async def run_server():
    async with serve(
        handle_connection, port = PORT, max_size = MAX_MESSAGE_SIZE
    ) as server:
        logger.info(f"Started websocket server on port: {PORT}")
        await server.serve_forever()

def main():
    arguments = parse_arguments()
    if arguments.verbose:
        logger.setLevel(logging.DEBUG)

    try:
        asyncio.run(run_server())
    except KeyboardInterrupt:
        logger.info("Stopped websocket server...")



if __name__ == "__main__":
    main()

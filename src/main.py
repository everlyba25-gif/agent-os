import asyncio
import threading
import uvicorn
import os
import argparse
from dotenv import load_dotenv
import time

from src.api.main import app
from src.ui.cli import run_cli
from src.setup import run_setup

load_dotenv()

def start_api():
    host = os.getenv("API_HOST", "127.0.0.1")
    port = int(os.getenv("API_PORT", 8000))
    # Run uvicorn programmatically in a separate thread
    uvicorn.run(app, host=host, port=port, log_level="error")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Agent-First AI OS")
    parser.add_argument("command", nargs="?", default="run", choices=["setup", "run"], help="Command to execute")
    parser.add_argument("--port", "-p", type=int, help="Override API port")
    parser.add_argument("--host", "-H", type=str, help="Override API host")
    parser.add_argument("--language", "-l", choices=["vi", "en"], help="Override display language")
    parser.add_argument("--db-path", type=str, help="Override SQLite database path")
    parser.add_argument("--api-only", action="store_true", help="Start only the API backend")
    parser.add_argument("--cli-only", action="store_true", help="Start only the CLI frontend")
    args = parser.parse_args()

    # Override environment variables if arguments are provided
    if args.port:
        os.environ["API_PORT"] = str(args.port)
    if args.host:
        os.environ["API_HOST"] = args.host
    if args.language:
        os.environ["LANGUAGE"] = args.language
    if args.db_path:
        os.environ["DB_PATH"] = args.db_path

    if args.command == "setup":
        run_setup()
    else:
        # Determine what to run based on flags
        run_api = not args.cli_only
        run_frontend = not args.api_only
        
        if run_api:
            # Start the API backend in a background thread if CLI is also running,
            # or in the main thread if only API is running
            if run_frontend:
                api_thread = threading.Thread(target=start_api, daemon=True)
                api_thread.start()
                # Wait a moment for the server to start
                time.sleep(1)
            else:
                start_api()
        
        if run_frontend:
            # Start the CLI UI in the main thread
            asyncio.run(run_cli())

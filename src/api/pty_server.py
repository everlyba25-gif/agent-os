import os
import pty
import shlex
import asyncio
import logging
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status

from src.safety.auth import decode_access_token

logger = logging.getLogger(__name__)

pty_router = APIRouter()


@pty_router.websocket("/pty")
async def pty_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None)
):
    # 1. Extract and validate authentication token
    auth_token = token
    if not auth_token:
        # Check authorization header if query param not provided
        auth_header = websocket.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            auth_token = auth_header[7:].strip()

    if not auth_token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing authentication token")
        return

    payload = decode_access_token(auth_token)
    if not payload or not payload.get("sub"):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid or expired token")
        return

    # Enforce admin privilege for root shell execution
    user_role = payload.get("role", "viewer")
    if user_role != "admin":
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Admin privileges required for PTY access")
        return

    # Accept authenticated connection
    await websocket.accept()

    # 2. Resolve project root dynamically (eliminating machine-specific hardcoded paths)
    project_root = Path(__file__).resolve().parent.parent.parent

    # Create PTY
    (child_pid, fd) = pty.fork()

    if child_pid == 0:
        # Child process: run bash inside dynamic project root
        os.environ["TERM"] = "xterm-256color"
        try:
            os.chdir(str(project_root))
        except OSError as e:
            # Child process pre-exec fallback
            pass
        cmd = shlex.split("/bin/bash")
        os.execvp(cmd[0], cmd)
    else:
        # Parent process: bridge WebSocket and PTY using non-blocking asyncio executor
        loop = asyncio.get_running_loop()

        async def read_from_pty():
            try:
                while True:
                    data = await loop.run_in_executor(None, lambda: os.read(fd, 4096))
                    if not data:
                        break
                    await websocket.send_bytes(data)
            except Exception as pty_err:
                logger.debug(f"PTY read stream ended: {pty_err}")

        read_task = asyncio.create_task(read_from_pty())

        try:
            while True:
                data = await websocket.receive_text()
                await loop.run_in_executor(None, lambda: os.write(fd, data.encode()))
        except WebSocketDisconnect:
            logger.info("PTY WebSocket disconnected cleanly")
        except Exception as ws_err:
            logger.warning(f"PTY WebSocket connection error: {ws_err}")
        finally:
            read_task.cancel()
            try:
                os.kill(child_pid, 9)
            except ProcessLookupError:
                pass
            except OSError as kill_err:
                logger.debug(f"PTY kill error for pid {child_pid}: {kill_err}")
            try:
                os.waitpid(child_pid, 0)
            except ChildProcessError:
                pass
            except OSError as wait_err:
                logger.debug(f"PTY waitpid error for pid {child_pid}: {wait_err}")
            try:
                os.close(fd)
            except OSError:
                pass

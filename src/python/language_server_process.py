# Python imports
import asyncio
import os
from asyncio.subprocess import DEVNULL
from asyncio.subprocess import PIPE

# Lib imports

# Application imports



CONNECT_RETRIES = 5
CONNECT_DELAY   = 1
STOP_TIMEOUT    = 5


async def start_language_server(server, workspace):
    """Returns the running connection or None if the server could not be started."""
    check_server_config(server)

    args = build_server_args(server, workspace)

    try:
        process = await start_process(args, server["connectionType"])
    except OSError as error:
        logger.error(f"Failed to start {args[0]}: {error}")
        return None

    connection = {
        "process": process,
        "reader": process.stdout,
        "writer": process.stdin,
        "tasks": [
            asyncio.create_task(log_process_errors(process, args[0])),
            asyncio.create_task(watch_process_exit(process, args[0]))
        ]
    }

    if server["connectionType"] == "tcp":
        try:
            connection["reader"], connection["writer"] = await connect_with_retry(server["port"])
        except OSError as error:
            logger.error(f"Failed to connect to {args[0]}: {error}")
            await stop_language_server(connection)
            return None

    return connection

def check_server_config(server):
    if server["connectionType"] not in ("stdio", "tcp"):
        raise ValueError(f"Unknown connection type: {server['connectionType']}")

    if server["connectionType"] == "tcp" and not server.get("port"):
        raise ValueError(f"Language Server Config for {server['endpointName']} must have 'port' value...")

def build_server_args(server, workspace):
    args = [arg.replace("{workspace.path}", workspace) for arg in flatten_args(server["args"])]

    return [arg for arg in args if arg]

def flatten_args(args):
    flat_args = []
    for arg in args:
        if isinstance(arg, list):
            flat_args.extend(arg)
        else:
            flat_args.append(arg)

    return flat_args

async def start_process(args, connection_type):
    stdout = PIPE if connection_type == "stdio" else DEVNULL

    return await asyncio.create_subprocess_exec(*args, stdin = PIPE, stdout = stdout, stderr = PIPE)

async def connect_with_retry(port, host = "localhost"):
    for attempt in range(1, CONNECT_RETRIES + 1):
        try:
            reader, writer = await asyncio.open_connection(host, port)
            logger.info(f"Connected on attempt {attempt}...")

            return reader, writer
        except OSError:
            logger.error(f"Attempt {attempt} failed")

        if attempt < CONNECT_RETRIES:
            await asyncio.sleep(CONNECT_DELAY * attempt)

    raise ConnectionError(f"Failed to connect after {CONNECT_RETRIES} retries...")

async def log_process_errors(process, name):
    while data := await process.stderr.read(4096):
        logger.error(f"{name} error: {data.decode('utf-8', errors = 'replace')}")

async def watch_process_exit(process, name):
    code = await process.wait()

    clear_temp_files()
    logger.info(f"{name} exited with code {code}")

def clear_temp_files():
    if not os.path.isdir(TEMP_PATH): return

    for entry in os.scandir(TEMP_PATH):
        if not entry.is_file(): continue
        os.unlink(entry.path)

async def stop_language_server(connection):
    process = connection["process"]
    tasks   = connection["tasks"]

    connection["writer"].close()

    if process.returncode is None:
        process.terminate()
        await asyncio.wait(tasks, timeout = STOP_TIMEOUT)

    if process.returncode is None:
        process.kill()
        await asyncio.wait(tasks, timeout = STOP_TIMEOUT)

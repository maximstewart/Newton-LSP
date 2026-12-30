# Python imports
import asyncio
import hashlib
import os
import re
import signal
from asyncio.subprocess import DEVNULL
from asyncio.subprocess import PIPE

# Lib imports

# Application imports



CONNECT_RETRIES = 5
CONNECT_DELAY   = 1
STOP_TIMEOUT    = 5
ENV_VARIABLE    = re.compile(r"\$\{(\w+)\}")


class LanguageServerError(Exception):
    """Says why a server could not be started."""


async def start_language_server(server, workspace):
    """Returns the running connection. Raises LanguageServerError if the server could not be started."""
    check_server_config(server)

    args = build_server_args(server, workspace)

    try:
        process = await start_process(args, server["connectionType"])
    except OSError as error:
        raise LanguageServerError(f"Failed to start {args[0]}: {error}") from error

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
            await stop_language_server(connection)
            raise LanguageServerError(f"Failed to connect to {args[0]}: {error}") from error

    return connection

def check_server_config(server):
    if server["connectionType"] not in ("stdio", "tcp"):
        raise LanguageServerError(f"Unknown connection type: {server['connectionType']}")

    if server["connectionType"] == "tcp" and not server.get("port"):
        raise LanguageServerError(f"Language Server Config for {server['endpointName']} must have 'port' value...")

def build_server_args(server, workspace):
    args = []
    for arg in server["args"]:
        group   = arg if isinstance(arg, list) else [arg]
        missing = find_missing_variables(group)

        # NOTE: An option is of no use without its value, so the whole group is left out.
        if missing:
            logger.error(f"Skipping args {group}, not set: {', '.join(missing)}")
            continue

        args.extend(expand_arg(arg, workspace) for arg in group)

    return [arg for arg in args if arg]

def find_missing_variables(args):
    names = [name for arg in args for name in ENV_VARIABLE.findall(arg)]

    return [name for name in names if not os.environ.get(name)]

def expand_arg(arg, workspace):
    arg = ENV_VARIABLE.sub(lambda match: os.environ[match[1]], arg)
    arg = arg.replace("{workspace.id}", make_workspace_id(workspace))

    return arg.replace("{workspace.path}", workspace)

def make_workspace_id(workspace):
    """Returns a folder name that is readable and differs for projects with the same name."""
    path = os.path.normpath(workspace)
    name = re.sub(r"[^\w.-]", "_", os.path.basename(path))
    code = hashlib.sha1(path.encode("utf-8")).hexdigest()[:10]

    return f"{name}-{code}"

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

async def get_stop_reason(connection):
    """Says why a server that closed its output did so."""
    try:
        code = await asyncio.wait_for(connection["process"].wait(), STOP_TIMEOUT)
    except TimeoutError:
        return "closed its output"

    if code < 0:
        return f"ended by {signal.Signals(-code).name}"

    return f"exited with code {code}"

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

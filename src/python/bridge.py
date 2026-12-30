# Python imports
import asyncio
import json
import os
from urllib.parse import parse_qs
from urllib.parse import urlsplit

# Lib imports
from websockets.exceptions import ConnectionClosed

# Application imports
from language_server_process import LanguageServerError
from language_server_process import get_stop_reason
from language_server_process import start_language_server
from language_server_process import stop_language_server
from message_stream import read_message
from message_stream import write_message
from paths_utility import format_path
from paths_utility import make_client_path
from paths_utility import make_server_path



MAX_ERROR_LENGTH      = 500
LANGUAGE_SERVERS_PATH = os.path.join(BASE_PATH, "languageServers.json")


def load_language_servers():
    with open(LANGUAGE_SERVERS_PATH, encoding = "utf-8") as file:
        return json.load(file)

servers = load_language_servers()


async def handle_connection(websocket):
    endpoint_name, \
    workspace  = parse_request_path(websocket.request.path)
    server     = find_language_server(endpoint_name)
    connection = None

    try:
        if not server:
            raise LanguageServerError(f"No server is set up for '{endpoint_name}'")

        connection = await start_language_server(server, workspace)

        await send_connected_message(websocket, endpoint_name)
        await forward_messages(websocket, server, connection)
    except LanguageServerError as error:
        logger.error(str(error))
        await reject_client(websocket, endpoint_name, str(error))
    except ConnectionClosed:
        logger.debug(f"Client disconnected from: {endpoint_name}")
    finally:
        if connection:
            await stop_language_server(connection)

def parse_request_path(request_path):
    address       = urlsplit(request_path)
    endpoint_name = address.path[1:]
    workspace     = parse_qs(address.query).get("workspace", [""])[0]

    return endpoint_name, workspace

def find_language_server(endpoint_name):
    for server in servers:
        if server["endpointName"] == endpoint_name:
            return server

    return None

async def send_connected_message(websocket, endpoint_name):
    await websocket.send(
        json.dumps(
            {
                "type": "connected",
                "lang_id": endpoint_name,
                "message": "LSP Server connection established..."
            }
        )
    )

async def send_stopped_message(websocket, endpoint_name, reason):
    await websocket.send(
        json.dumps(
            {
                "type": "server-stopped",
                "lang_id": endpoint_name,
                "message": reason
            }
        )
    )

async def reject_client(websocket, endpoint_name, reason):
    try:
        await send_stopped_message(websocket, endpoint_name, reason)

        # NOTE: Closing on the client would have it reconnect, over and over.
        async for _ in websocket: pass
    except ConnectionClosed:
        logger.debug(f"Client disconnected from: {endpoint_name}")

async def forward_messages(websocket, server, connection):
    server_task = asyncio.create_task(
        forward_server_messages(connection, websocket, server)
    )

    try:
        await forward_client_messages(
            websocket, connection["writer"], server
        )
    finally:
        server_task.cancel()

async def forward_server_messages(connection, websocket, server):
    name   = server["endpointName"]
    reader = connection["reader"]

    while True:
        try:
            message = await read_message(reader, name)
        except ValueError as error:
            logger.error(f"Unreadable output from server({name}), message dropped: ")
            logger.error(str(error)[:MAX_ERROR_LENGTH])
            continue
        except (EOFError, ConnectionError):
            logger.info(f"Server({name}) closed its output...")
            await report_stopped_server(connection, websocket, name)
            return

        if message.get("error"):
            logger.error(f"{server['nameEndsWith']}:")
            logger.error(message["error"])

        logger.debug(f"From server({name}): ")
        logger.debug(message)

        translate_server_message(message, server)

        try:
            await websocket.send(json.dumps(message, ensure_ascii = False))
        except ConnectionClosed:
            return

async def report_stopped_server(connection, websocket, name):
    reason = await get_stop_reason(connection)

    try:
        await send_stopped_message(websocket, name, reason)
    except ConnectionClosed:
        logger.debug(f"Client disconnected from: {name}")

async def forward_client_messages(websocket, writer, server):
    async for text in websocket:
        try:
            message = json.loads(text)
        except ValueError as error:
            logger.error(f"Unreadable message from client, message dropped: {error}")
            continue

        logger.debug("From client: ")
        logger.debug(message)

        translate_client_message(message, server)

        try:
            await write_message(writer, message)
        except ConnectionError as error:
            logger.error(f"Failed to write to server({server['endpointName']}): {error}")

def translate_server_message(message, server):
    params = message.get("params")
    if not isinstance(params, dict): return

    replacement   = server.get("clientFileNameReplacePattern")
    text_document = params.get("textDocument")

    if text_document and text_document.get("uri"):
        text_document["uri"] = make_client_path(
            text_document["uri"], replacement
        )
    elif params.get("uri"):
        params["uri"] = make_client_path(params["uri"], replacement)

def translate_client_message(message, server):
    if message.get("method") == "initialize":
        set_default_root(message)

    params = message.get("params")
    if not isinstance(params, dict): return

    text_document = params.get("textDocument")
    if text_document and text_document.get("uri"):
        text_document["uri"] = make_document_uri(
            text_document["uri"], server
        )

def set_default_root(message):
    params = message.get("params") or {}
    if params.get("rootUri") or params.get("rootPath") or params.get("workspaceFolders"): return

    os.makedirs(TEMP_PATH, exist_ok = True)

    params["rootUri"]  = format_path(TEMP_PATH)
    params["rootPath"] = TEMP_PATH
    message["params"]  = params

def make_document_uri(uri, server):
    server_uri = make_server_path(
        uri, server.get("serverFileNameReplacePattern")
    )

    if server.get("relativePath"):
        return server_uri.replace(BASE_PATH + os.sep, "", 1)

    return server_uri

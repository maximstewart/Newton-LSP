# Python imports
import asyncio
import json

# Lib imports

# Application imports



PARTIAL_MESSAGE_TIMEOUT = 10


async def read_message(reader, server_name):
    """Returns the next message. Raises ValueError if unreadable and EOFError if the stream ended."""
    content_length = await read_content_length(reader)
    body           = await read_body(reader, content_length, server_name)

    return json.loads(body)

async def read_content_length(reader):
    content_length = None

    while True:
        line = await reader.readline()
        if not line:
            raise EOFError("Stream ended...")

        line = line.decode("ascii", errors = "replace").strip()
        if not line: break

        name, _, value = line.partition(":")
        if name.lower() == "content-length":
            content_length = int(value)

    if content_length is None:
        raise ValueError("Header must provide a Content-Length property...")

    return content_length

async def read_body(reader, content_length, server_name):
    waited = 0

    while True:
        try:
            # NOTE: On timeout, the data received so far stays in the reader's buffer.
            return await asyncio.wait_for(reader.readexactly(content_length), PARTIAL_MESSAGE_TIMEOUT)
        except TimeoutError:
            waited += PARTIAL_MESSAGE_TIMEOUT
            logger.error(f"Incomplete message from server({server_name}), waited {waited}s for the rest...")

async def write_message(writer, message):
    body   = json.dumps(message, ensure_ascii = False, separators = (",", ":")).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")

    writer.write(header + body)
    await writer.drain()

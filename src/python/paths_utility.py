# Python imports
import os
import re
from urllib.parse import quote

# Lib imports

# Application imports



def format_path(file_path):
    return "file://" + quote(file_path)

def replace_file_name(file_path, replacement):
    if not replacement:
        return file_path

    return re.sub(replacement["from"], replacement["to"], file_path, count = 1)

def make_server_path(file_name, replacement):
    if file_name.startswith("file:"):
        return file_name

    server_path = format_path(os.path.join(TEMP_PATH, file_name))

    return replace_file_name(server_path, replacement)

def make_client_path(file_path, replacement):
    if re.match(r"(file|https?):", file_path):
        return file_path

    client_path = re.split(r"[/\\]", file_path)[-1]

    return replace_file_name(client_path, replacement)

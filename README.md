# Newton LSP Server Bridge

## Credit
* https://github.com/mkslanc/websockets-ls
* https://github.com/lspcontainers/dockerfiles/

## Overview
This repo provides a WebSocket bridge that connects clients to multiple Language Servers, plus the files to build and run it in a container.
There are two versions of the bridge that work the same way for clients:

| Version | Code          | Build and scripts | Server list                        |
|---------|---------------|-------------------|------------------------------------|
| Python  | `src/python/` | `Docker_python/`  | `src/python/languageServers.json`  |
| JS      | `src/js/`     | `Docker_js/`      | `src/js/languageServers.js`        |

The JS version comes from `websockets-ls` and has been cleaned up and formatted to my style/asthetics as well as modified.
LSP Docker files under `reference-servers` are from the `lspcontainers` project that packages a number of LSPs. They are seperate in form and structure but useful for reference.

## Features
- Supports multiple language servers concurrently.
- Support for stdio and TCP communication with language servers. The JS version also supports IPC.
- Easy language server configuration.
- Error handling and logging for language server processes.
- Automatic file URI translation between server and client paths.

## Usage
##### Option 1 (container):

Use `Docker_python/` or `Docker_js/`. Both build the image `newton-lsp:latest`, so the last one built is the one that runs.

1. Install Podman.
1. Create base image from [itdominator-base-image](https://code.itdominator.com/itdominator/Podman/src/branch/main/itdominator-base-image)
1. Create `opt/` folder in `Newton-LSP/` and add any additional programs there. The Dockerfiles expect `jdk`, `jdtls`, `maven`, `jextract`, and `java-language-server`.
1. Add any additional Python packages, such as `pylsp` plugins, to `requirements.txt`.
1. Configure the desired language servers in the version's server list.
1. Configure `scripts/start.sh` with any additional env args or mount points.
1. Build from inside of the version's folder: `cd Docker_python/ && ./build.sh`
1. Start from inside of its `scripts/` folder: `cd scripts/ && ./start.sh`
1. Connect to the WebSocket server on `ws://localhost:9999/<language_endpoint>?workspace=<workspace_path>`.
1. Transmit LSP messages via the WebSocket connection.

`start.sh` mounts these from the host:

| Host                      | Use                                                      |
|---------------------------|----------------------------------------------------------|
| `~/Coding`                | Projects. The path is the same inside of the container.  |
| `~/.config/lsps`          | Server config. `jdtls/` in it is `JDTLS_CONFIG_PATH`, and `jdtls/data/` is `JDTLS_DATA_PATH`. |

Other scripts in `scripts/`:
- `stop.sh` and `interactive-shell.sh` work with the running container.
- `clean-image.sh` removes this project's stopped containers and old images. It can also shrink the podman machine's disk.
- `clean.sh` prunes the containers and images of **all** projects.

##### Option 2 (Python, no container):

1. Install Python 3.11 or newer. The `websockets` library is included in `src/python/libs/`.
1. Install the desired language servers and configure them in `src/python/languageServers.json`.
1. Run `python src/python/main.py`. Add `--verbose` to log all messages.

##### Option 3 (JS, no container):

1. Install Node.js.
1. Run `npm install`.
1. Install the desired language servers and configure them in `src/js/languageServers.js`.
1. Create a `temp/` folder where you run it from, as the bridge expects one.
1. Run `node src/js/index.js`. Add `--verbose` to log all messages.

## Configuration

Add or modify language server configurations in `src/python/languageServers.json`:

```json
[
    {
        "endpointName": "language_endpoint",
        "args": ["executable_path", ["arg1", "{workspace.path}"]],
        "nameEndsWith": ".ext",
        "connectionType": "stdio",
        "relativePath": false,
        "serverFileNameReplacePattern": {
            "from": "pattern",
            "to": "replacement"
        },
        "clientFileNameReplacePattern": {
            "from": "pattern",
            "to": "replacement"
        }
    }
]
```

| Key                            | Use                                                              |
|--------------------------------|------------------------------------------------------------------|
| `endpointName`                 | WebSocket endpoint name                                          |
| `args`                         | Command and its args. See below for what gets replaced.          |
| `nameEndsWith`                 | Label for the server's errors in the log                         |
| `connectionType`               | `stdio` or `tcp`. The JS version also has `ipc`.                 |
| `port`                         | Port to connect to. Required for `tcp`.                          |
| `relativePath`                 | Whether to use relative paths                                    |
| `serverFileNameReplacePattern` | Optional file name regex replacement for the server              |
| `clientFileNameReplacePattern` | Optional file name regex replacement for the client              |

These get replaced in `args`:

| Text               | Becomes                                                                 |
|--------------------|-------------------------------------------------------------------------|
| `{workspace.path}` | Path of the client's workspace                                          |
| `{workspace.id}`   | Folder name that is unique to the workspace. Python version only.       |
| `${NAME}`          | Environment variable. Python version only. If it isn't set, the list of args it is in is left out. |

The Python version uses these to keep `jdtls` data in `JDTLS_DATA_PATH`, with a folder per project. The JS version leaves it in the container's temp folder.

`src/js/languageServers.js` has the same keys, but is JavaScript and uses regex literals such as `/pattern/`.

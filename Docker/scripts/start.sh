#!/bin/bash

# . CONFIG.sh

# set -o xtrace       ## To debug scripts
# set -o errexit      ## To exit on error
# set -o errunset     ## To exit if a variable is referenced but not set


function main() {
    SCRIPTPATH="$( cd "$(dirname "")" >/dev/null 2>&1 ; pwd -P )"
    cd "${SCRIPTPATH}"
    echo "Working Dir: " $(pwd)

    ID=$(podman ps --filter "ancestor=localhost/newton-lsp:latest" --format "{{.ID}}")
    if [ "${ID}" != "" ]; then
        echo "Is up..."
        exit 1
    fi

    podman run \
        -p 9999:9999 \
        -e HOME="${HOME}" \
        -e MAVEN_OPTS="-Duser.home=${HOME}" \
        -e JAVA_TOOL_OPTIONS="-Duser.home=${HOME}" \
        -e JDTLS_CONFIG_PATH="${HOME}/.config/lsps/jdtls" \
        -e JDTLS_DATA_PATH="${JDTLS_CONFIG_PATH}/data" \
        -v "${HOME}":"${HOME}" \
        newton-lsp:latest
}
main $@;

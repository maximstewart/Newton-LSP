#!/bin/bash

# . CONFIG.sh

# set -o xtrace       ## To debug scripts
# set -o errexit      ## To exit on error
# set -o errunset     ## To exit if a variable is referenced but not set


function main() {
    SCRIPTPATH="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
    cd "${SCRIPTPATH}"
    echo "Working Dir: " $(pwd)

    # Setup config paths and copy needed files over.
    mkdir temp
    mkdir -p "${JDTLS_DATA_PATH}"
    mkdir -p "${JDTLS_CONFIG_PATH}/m2/logging"
    mkdir -p "${JDTLS_CONFIG_PATH}/m2/repository"
    mkdir -p "${JDTLS_CONFIG_PATH}/m2/conf/logging"
    mkdir -p "${JDTLS_CONFIG_PATH}/m2/lib/ext"

    cp    -r "${MAVEN_PATH}/conf/settings.xml" "${JDTLS_CONFIG_PATH}"
    cp    -r "${JDTLS_PATH}/config_linux" "${JDTLS_CONFIG_PATH}"

    python main.py --verbose
}
main $@;

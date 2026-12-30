#!/bin/bash

. CONFIG.sh

# set -o xtrace       ## To debug scripts
# set -o errexit      ## To exit on error
# set -o errunset     ## To exit if a variable is referenced but not set


# NOTE: Only cleans this project. Images get the label in build.sh and containers inherit it.
#       clean.sh prunes the containers and images of ALL projects.
#   sudo pacman -S guestfs-tools lvm2 xfsprogs

LABEL="project=${CONTAINER}"
MACHINE="podman-machine-default"
MACHINE_DISK="${HOME}/.local/share/containers/podman/machine/qemu/${MACHINE}-amd64.qcow2"


function remove_stopped_containers() {
    echo "Removing stopped ${CONTAINER} containers..."
    podman container prune --force --filter "label=${LABEL}"
}

function remove_old_images() {
    echo "Removing old ${CONTAINER} images (the current one is kept)..."
    podman image prune --force --filter "label=${LABEL}"
}

function confirm_shrink() {
    echo
    echo "Shrinking gives the freed space back to the host."
    echo "It stops the podman machine and ALL running containers:"
    podman ps --format "    {{.Names}} ({{.Image}})"

    read -r -p "Shrink the podman machine disk? [y/N] " ANSWER
    [ "${ANSWER}" == "y" ] || [ "${ANSWER}" == "Y" ]
}

function check_shrink_requirements() {
    if ! command -v virt-sparsify > /dev/null; then
        echo "virt-sparsify is missing. Install the 'guestfs-tools' package..."
        return 1
    fi

    if ! guestfish -a /dev/null run : available "lvm2 xfs"; then
        echo "libguestfs is missing features. Install the 'lvm2' and 'xfsprogs' packages..."
        return 1
    fi

    if [ ! -f "${MACHINE_DISK}" ]; then
        echo "Machine disk not found: ${MACHINE_DISK}"
        return 1
    fi
}

function shrink_machine_disk() {
    RUNNING=$(podman ps --quiet)

    if ! podman machine stop "${MACHINE}"; then
        echo "Could not stop the podman machine. Not shrinking..."
        return 1
    fi

    echo "Size before: $(du -h "${MACHINE_DISK}" | cut -f1)"
    echo "Do not interrupt this step..."
    virt-sparsify --in-place "${MACHINE_DISK}"
    STATUS=$?
    echo "Size after: $(du -h "${MACHINE_DISK}" | cut -f1)"

    podman machine start "${MACHINE}" || return 1

    # if [ "${RUNNING}" != "" ]; then
    #     echo "Restarting containers that were running..."
    #     podman start ${RUNNING}
    # fi

    return "${STATUS}"
}

function main() {
    SCRIPTPATH="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
    cd "${SCRIPTPATH}"
    echo "Working Dir: " $(pwd)

    remove_stopped_containers
    remove_old_images

    if confirm_shrink; then
        check_shrink_requirements && shrink_machine_disk
    fi
}
main $@;

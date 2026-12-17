#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

case ${1:-} in
    --compacto) export COMPACTO=1 ;;
    --build|"") export COMPACTO=0 ;;
    *) echo "Uso: ./gravar.sh [--compacto|--build]" >&2; exit 2 ;;
esac

if [[ ! -f G7/outros/docker/oem7_driver.sh ]]; then
    git submodule update --init --depth 1 --filter=blob:none G7
fi

if ! docker image inspect va/atlascar2-percecao:latest >/dev/null 2>&1; then
    docker compose build velodyne_driver
fi
if [[ ${1:-} == --build ]] || ! docker image inspect va/atlascar2-gps:latest >/dev/null 2>&1; then
    docker compose build gps
fi
if [[ ${1:-} == --build ]]; then
    exit 0
fi

if [[ -n ${OEM7_IP:-} ]]; then
    export OEM7_DEVICE=/dev/null
else
    OEM7_DEVICE=${OEM7_DEVICE:-$(sed -n 's/^OEM7_DEVICE=//p' G7/.env)}
    if [[ ! -c "$OEM7_DEVICE" ]]; then
        echo "NovAtel não encontrado em $OEM7_DEVICE. Verifica a ligação USB." >&2
        echo "Indica a porta, por exemplo OEM7_DEVICE=/dev/ttyUSB0 ./gravar.sh" >&2
        exit 1
    fi
    export OEM7_DEVICE
fi

exec docker compose -p atlascar2-recolha up --no-build --abort-on-container-exit \
    velodyne_driver velodyne_transform velodyne_tf gps gravador_gps

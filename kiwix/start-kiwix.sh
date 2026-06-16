#!/bin/sh
set -eu

set -- /data/*.zim

if [ "$1" = "/data/*.zim" ]; then
  echo "No hay archivos .zim en /data."
  echo "Copia o descarga Wikipedia ZIM en data/zim/ y reinicia con: docker compose up --build"
  sleep infinity
fi

echo "Iniciando Kiwix con:"
printf '  %s\n' "$@"

exec kiwix-serve --port=8080 "$@"

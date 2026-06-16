#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path


DEFAULT_URL = "https://download.kiwix.org/zim/wikipedia/wikipedia_es_all_nopic_2026-05.zim"


def main() -> int:
    parser = argparse.ArgumentParser(description="Descarga Wikipedia en espanol sin imagenes para Kiwix.")
    parser.add_argument("--url", default=DEFAULT_URL, help="URL del archivo .zim")
    parser.add_argument("--out-dir", default="data/zim", help="Carpeta destino")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / Path(args.url).name

    if target.exists() and target.stat().st_size > 0:
        print(f"Ya existe: {target} ({target.stat().st_size / (1024**3):.2f} GB)")
        return 0

    print(f"Descargando {args.url}")
    print(f"Destino: {target}")
    print("La descarga puede tardar bastante; el archivo pesa alrededor de 11 GB.")

    try:
        urllib.request.urlretrieve(args.url, target, reporthook=progress)
    except KeyboardInterrupt:
        print("\nDescarga interrumpida.", file=sys.stderr)
        return 130

    print(f"\nListo: {target}")
    return 0


def progress(block_count: int, block_size: int, total_size: int) -> None:
    if total_size <= 0:
        return
    downloaded = block_count * block_size
    percent = min(downloaded / total_size, 1) * 100
    gb_done = downloaded / (1024**3)
    gb_total = total_size / (1024**3)
    print(f"\r{percent:6.2f}%  {gb_done:.2f}/{gb_total:.2f} GB", end="")


if __name__ == "__main__":
    raise SystemExit(main())

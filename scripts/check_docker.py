#!/usr/bin/env python3
from __future__ import annotations

import shutil
import subprocess
import sys


def main() -> int:
    docker = shutil.which("docker")
    if not docker:
        print("No se encontro el comando docker en el PATH.")
        print("En macOS instala Docker Desktop con:")
        print("  brew install --cask docker")
        print("Luego abre la app Docker Desktop una vez.")
        return 1

    print(f"Docker CLI: {docker}")
    if not run(["docker", "--version"]):
        return 1

    if not run(["docker", "info"]):
        print("El cliente Docker existe, pero el daemon no esta corriendo.")
        print("Abre Docker Desktop y espera a que diga 'Docker is running'.")
        return 2

    if run(["docker", "compose", "version"]):
        print("Docker Compose v2 listo. Usa:")
        print("  docker compose up --build")
        return 0

    docker_compose = shutil.which("docker-compose")
    if docker_compose and run(["docker-compose", "--version"]):
        print("Encontrado Docker Compose clasico. Usa:")
        print("  docker-compose up --build")
        return 0

    print("Docker funciona, pero falta Docker Compose.")
    print("Recomendado en macOS: instala/abre Docker Desktop:")
    print("  brew install --cask docker")
    print("Alternativa Homebrew:")
    print("  brew install docker-compose")
    return 3


def run(command: list[str]) -> bool:
    try:
        completed = subprocess.run(command, check=False, text=True, capture_output=True)
    except OSError as exc:
        print(f"{' '.join(command)} fallo: {exc}")
        return False

    output = (completed.stdout or completed.stderr).strip()
    if output:
        print(output)
    return completed.returncode == 0


if __name__ == "__main__":
    raise SystemExit(main())

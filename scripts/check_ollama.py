#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


def main() -> int:
    configured_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    base_urls = unique([configured_url, "http://localhost:11434", "http://127.0.0.1:11434"])

    last_error = ""
    data = None
    working_url = ""
    for base_url in base_urls:
        try:
            with urllib.request.urlopen(f"{base_url}/api/tags", timeout=5) as response:
                data = json.loads(response.read().decode("utf-8"))
            working_url = base_url
            break
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = f"{base_url}: {exc}"

    if data is None:
        print(f"No se pudo conectar con Ollama. Ultimo intento: {last_error}", file=sys.stderr)
        print("Si 'ollama serve' dice 'address already in use', Ollama ya esta corriendo.")
        print("Verifica localmente con:")
        print("  curl http://localhost:11434/api/tags")
        print("Y descarga el modelo si falta:")
        print(f"  ollama pull {model}")
        return 1

    models = {item.get("name") for item in data.get("models", [])}
    if model not in models:
        print(f"Ollama responde en {working_url}, pero falta el modelo {model}.")
        print(f"Ejecuta: ollama pull {model}")
        return 2

    print(f"Ollama listo en {working_url} con modelo {model}.")
    if configured_url != working_url:
        print(f"Nota: .env usa {configured_url} para Docker; la verificacion local uso {working_url}.")
    return 0


def unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            result.append(value)
            seen.add(value)
    return result


if __name__ == "__main__":
    raise SystemExit(main())

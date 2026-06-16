#!/usr/bin/env python3
from __future__ import annotations

import socket


def main() -> int:
    ip = detect_lan_ip()
    if not ip:
        print("No se detecto automaticamente una IP LAN.")
        print("Busca la IP Wi-Fi/Ethernet del equipo y abre desde otros dispositivos:")
        print("  http://IP-DEL-EQUIPO:8080")
        return 0

    print("URL para otros dispositivos en la misma red:")
    print(f"  http://{ip}:8080")
    return 0


def detect_lan_ip() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        pass

    try:
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if not ip.startswith("127."):
                return ip
    except OSError:
        pass

    return None


if __name__ == "__main__":
    raise SystemExit(main())

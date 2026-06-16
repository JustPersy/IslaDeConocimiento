# Perfil Linux para AP, DHCP y DNS local

Este documento describe como extender el prototipo de Windows/macOS a un servidor de borde Linux que cumpla la capa fisica/enlace y la capa de red del proyecto.

## Objetivo

Convertir un mini PC Linux en punto de acceso educativo:

- SSID local para estudiantes.
- DHCP automatico para al menos 15 dispositivos.
- DNS local para abrir `escuela.local` sin escribir IPs.
- Portal en `http://escuela.local`.

## Servicios recomendados

- `hostapd`: crea el punto de acceso Wi-Fi.
- `dnsmasq`: entrega DHCP y resuelve DNS local.
- `docker compose`: corre Kiwix, backend y frontend.

## Esquema de red

- Interfaz Wi-Fi AP: `wlan0`
- IP del servidor en LAN educativa: `10.10.0.1`
- Rango DHCP: `10.10.0.20` a `10.10.0.200`
- Dominio local: `escuela.local`

## Ejemplo dnsmasq

```ini
interface=wlan0
bind-interfaces
domain-needed
bogus-priv
dhcp-range=10.10.0.20,10.10.0.200,12h
dhcp-option=3,10.10.0.1
dhcp-option=6,10.10.0.1
address=/escuela.local/10.10.0.1
```

## Ejemplo hostapd

```ini
interface=wlan0
driver=nl80211
ssid=Escuela-Offline
hw_mode=g
channel=6
wmm_enabled=1
auth_algs=1
wpa=2
wpa_passphrase=conocimiento-local
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
```

## Adaptacion de Docker Compose

En Linux, publica el frontend en el puerto 80 para que `http://escuela.local` abra el portal sin puerto:

```env
FRONTEND_PORT=80
BACKEND_PORT=8000
KIWIX_PORT=8090
OLLAMA_BASE_URL=http://127.0.0.1:11434
```

Si Ollama tambien corre en contenedor o en el mismo host Linux, ajusta `OLLAMA_BASE_URL` segun la red usada.

## Validacion

- Conectar 15 dispositivos al SSID `Escuela-Offline`.
- Verificar que cada dispositivo reciba IP `10.10.0.x`.
- Abrir `http://escuela.local`.
- Buscar articulos en Wikipedia local con internet desconectado.
- Preguntar al chatbot y revisar que cite fuentes locales.

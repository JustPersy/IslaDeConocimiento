# Isla de Conocimiento

Prototipo de servidor de borde educativo offline para el proyecto **Servidor de Borde de Bajo Costo para Mitigar la Brecha de Acceso a Contenidos Educativos en Entornos Rurales de Colombia**.

La implementacion corre en Windows y macOS con Docker Desktop, sirve Wikipedia offline con Kiwix y ofrece un chatbot local con Ollama. Despues de descargar el archivo ZIM y el modelo, la consulta funciona sin internet.

## Arquitectura

- **Frontend**: portal web estatico en Nginx, disponible en `http://localhost:8080`.
- **Backend**: API FastAPI en `http://localhost:8000`.
- **Kiwix**: servidor local para archivos `.zim`, expuesto en `http://localhost:8090`.
- **Ollama**: motor LLM instalado en el sistema anfitrion, consultado desde Docker por `host.docker.internal:11434`.
- **Datos locales**:
  - `data/zim/`: Wikipedia ZIM sin imagenes.
  - `data/cache/`: cache de articulos extraidos para el RAG bajo demanda.

## Requisitos

- Docker Desktop en Windows/macOS. En macOS, `brew install docker` instala solo el cliente; usa `brew install --cask docker` y abre la app Docker Desktop para tener daemon y Compose.
- Python 3.10+ para los scripts auxiliares.
- Ollama instalado en Windows/macOS.
- Al menos 15 GB libres para Wikipedia sin imagenes; mas si se agrega contenido extra.

## Preparacion

1. Copia o revisa la configuracion:

   ```bash
   cp .env.example .env
   ```

   En este workspace ya se incluye un `.env` con valores por defecto.

2. Descarga Wikipedia en espanol sin imagenes:

   ```bash
   python scripts/download_wikipedia_zim.py
   ```

   El archivo se guarda en `data/zim/wikipedia_es_all_nopic_2026-05.zim`.

3. Instala y prepara Ollama:

   ```bash
   ollama pull llama3.2:3b
   python scripts/check_ollama.py
   ```

   Si `ollama serve` muestra `bind: address already in use`, no es un error: significa que Ollama ya esta corriendo en segundo plano. El backend dentro de Docker usa `host.docker.internal`, mientras que la verificacion ejecutada desde macOS/Windows prueba tambien `localhost`.

   Si el equipo tiene poca memoria, cambia `OLLAMA_MODEL` en `.env` por un modelo mas pequeno disponible en Ollama.

## Ejecucion

Verifica primero Docker:

```bash
python scripts/check_docker.py
```

Levanta el prototipo:

```bash
docker compose up --build
```

Si tu instalacion solo tiene Docker Compose clasico, usa:

```bash
docker-compose up --build
```

Abre:

- Portal: <http://localhost:8080>
- Kiwix directo: <http://localhost:8090>
- Backend health: <http://localhost:8000/health>

Para detener:

```bash
docker compose down
```

Si algun contenedor queda reiniciando despues de cambiar configuracion, limpia los contenedores anteriores y vuelve a levantar:

```bash
docker compose down
docker compose up --build
```

## Demostracion en LAN

1. Conecta el computador anfitrion y los otros dispositivos a la misma red Wi-Fi.
2. Ejecuta:

   ```bash
   python scripts/print_lan_url.py
   ```

3. Desde celulares, tablets o computadores de la misma red, abre la URL `http://IP-DEL-EQUIPO:8080`.

Este modo cubre la demostracion en Windows/macOS. Para una escuela real, el mismo portal puede correr en Linux junto a punto de acceso, DHCP y DNS local.

## API

- `GET /health`: estado de Kiwix y Ollama.
- `GET /search?q=texto`: busqueda en Wikipedia local.
- `GET /article?url=/ruta`: extraccion de articulo y cache local.
- `POST /chat`:

  ```json
  {
    "question": "Explica que es DHCP",
    "top_k": 5
  }
  ```

## Pruebas sugeridas

- Buscar `Cumbal`, `redes de computadores` y `energia solar`.
- Abrir el primer articulo en el lector y en Kiwix directo.
- Preguntar al chat: `Explica que es DHCP para estudiantes de colegio`.
- Desconectar internet despues de descargar ZIM/modelo y repetir busqueda/chat.
- Probar desde otro dispositivo usando la IP LAN del computador.

## Relacion con las capas del proyecto

- **Capa de aplicacion**: portal, CMS offline por Kiwix, lector y chatbot con fuentes.
- **Capa de red**: demo por LAN en Windows/macOS; perfil Linux documentado para DHCP/DNS local.
- **Capa fisica/enlace**: en prototipo se usa la red Wi-Fi existente; en despliegue Linux se puede activar AP propio.

## Limitaciones realistas

- El primer arranque de Kiwix requiere que exista al menos un `.zim` en `data/zim/`.
- El chatbot no indexa toda Wikipedia; recupera articulos bajo demanda para mantener viable el prototipo en laptop.
- La calidad y velocidad del chat dependen del modelo Ollama y de la memoria disponible.

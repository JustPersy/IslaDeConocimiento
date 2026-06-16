# Alineacion con el PDF

El PDF propone una solucion offline-first y descentralizada para escuelas rurales con conectividad intermitente. Este prototipo implementa una version ejecutable en computador personal y deja documentado el salto a servidor Linux de borde.

## Problema atendido

La continuidad educativa no debe depender de que la conexion WAN este activa. El portal permite consultar Wikipedia local, abrir recursos desde una red local y usar un asistente offline despues de descargar el contenido.

## Objetivos especificos

### Capa fisica y de enlace

En Windows/macOS se reutiliza la red Wi-Fi disponible para demostracion. En Linux, `docs/linux-edge-profile.md` define el perfil de punto de acceso con `hostapd` para conectar multiples dispositivos.

### Capa de aplicacion

La aplicacion incluye:

- Kiwix como CMS offline de Wikipedia.
- Portal web educativo.
- Chatbot local con Ollama.
- Cache local de articulos para mejorar consultas repetidas.

### Capa de red

El prototipo expone servicios por puertos locales y permite acceso LAN por IP. Para el despliegue tipo escuela, el perfil Linux agrega DHCP y DNS local con `escuela.local`.

## Resultado esperado

El sistema funciona como una isla de conocimiento: estudiantes y docentes pueden acceder a contenidos educativos desde computadores, tablets o celulares conectados a la red local, incluso sin internet externo.

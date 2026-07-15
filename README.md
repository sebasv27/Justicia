# La Balanza de la Justicia

Juego web de dilemas sobre justicia. Cada persona entra con su nombre, responde los dilemas, completa una sopa de letras y juega memoria de conceptos. El ranking general se actualiza al instante e incluye puntos, decisiones justas e intentos. No hay salas ni códigos de acceso.

## Ejecutarlo con Docker

1. Instala Docker Desktop y ábrelo.
2. Desde esta carpeta ejecuta `docker compose up --build`.
3. Abre `http://localhost:5000` en el computador anfitrión.
4. Para que los participantes en la misma red entren desde sus dispositivos, comparte `http://IP-DEL-ANFITRION:5000`.

El anfitrión crea la sala y comparte el código de seis caracteres. Las respuestas correctas agregan 10 puntos inmediatamente a la clasificación.

Para detenerlo, usa `docker compose down`.

## Publicarlo en internet con Render

1. Sube esta carpeta a un repositorio de GitHub.
2. En [Render](https://render.com), crea un **Blueprint** y conecta ese repositorio.
3. Render detectará `render.yaml`, construirá el Dockerfile y entregará una dirección pública segura (`https://...onrender.com`).

Usa esa dirección para que las personas entren desde cualquier red. Para una actividad con varias personas conectadas a la vez, elige un servicio que no se suspenda durante la sesión.
"# Justicia" 

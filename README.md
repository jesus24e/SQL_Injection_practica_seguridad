# Laboratorio de SQL injection — sqli-lab-v2

Laboratorio local de SQL injection con Docker: aplicación de registro de clientes vulnerable a propósito, para practicar explotación y hardening con fines educativos.

Todo el laboratorio queda aislado en `127.0.0.1`, sin acceso desde otras máquinas ni salida a internet salvo para descargar las imágenes la primera vez.

## Descargar el repositorio

Clónalo con Git:

```bash
git clone https://github.com/jesus24e/SQL_Injection_practica_seguridad.git
cd SQL_Injection_practica_seguridad
```

O, si no tienes Git, descárgalo como ZIP desde GitHub (botón **Code → Download ZIP**) y descomprímelo.

## Requisitos

- Docker Desktop (Windows o macOS) o Docker Engine + plugin de Compose (Linux).
- En Windows, WSL2 activado.
- Burp Suite Community Edition (ver más abajo).

## 1. Levantar el laboratorio

Dentro de la carpeta `sqli-lab-v2`:

```bash
docker compose up --build
```

La primera vez tarda unos minutos porque descarga las imágenes de MySQL y Python. Es el único momento en que se usa internet. El laboratorio está listo cuando aparece una línea de Flask con `Running on` y el puerto 5000.

Si el puerto 5000 ya está en uso en tu máquina (en macOS suele ocuparlo AirPlay Receiver), cambia en `docker-compose.yml` la línea `127.0.0.1:5000:5000` por `127.0.0.1:5001:5000` y usa el puerto 5001 en el navegador.

## 2. Entrar a la aplicación

Abre `http://127.0.0.1:5000`.

- Usuario: `admin`
- Contraseña: `admin123`

Deberías ver una lista de cinco registros.

## 3. Ver las consultas SQL en vivo

En una segunda terminal, dentro de la misma carpeta:

```bash
docker compose logs -f app
```

Cada acción en la aplicación genera una línea que empieza con `[SQL]`: es la consulta exacta que llegó a la base de datos. Esa línea es la evidencia que se documenta en los informes.

## 4. Apagar o reiniciar

- Apagar: `Ctrl+C` en la terminal donde corre y luego `docker compose down`.
- Volver todo al estado inicial, incluida la base de datos: `docker compose down -v` y de nuevo `docker compose up --build`.
- Solo reiniciar los datos de ejemplo sin tocar Docker: usa el botón **Restablecer datos de ejemplo** en la lista de registros de la aplicación.

---

## Burp Suite Community Edition

### Descarga e instalación

Se descarga únicamente del sitio oficial: https://portswigger.net/burp/communitydownload

Durante la instalación, cuando pregunte qué edición usar, elige **Community Edition** (es gratuita, no pide tarjeta).

### Primeros pasos para familiarizarse

1. Al abrir Burp, elige **Temporary project** → *Next*. En Community es la única opción, porque guardar proyectos es función de pago.
2. Deja marcado **Use Burp defaults** y pulsa **Start Burp**.
3. Ve a la pestaña **Proxy** → **Intercept**, y pulsa **Open browser**. Se abre un navegador ya configurado para pasar por Burp, sin tener que ajustar nada a mano.
4. Con ese navegador, entra a `http://127.0.0.1:5000` y navega la aplicación con normalidad (inicia sesión, busca un registro, abre un detalle).
5. Ve a **Proxy → HTTP history** y revisa las peticiones capturadas. Haz clic en una para ver los datos que viajaron (por ejemplo, usuario y contraseña del login).
6. Prueba activar y desactivar **Intercept**: con Intercept activado, Burp retiene cada petición antes de enviarla, y puedes verla o modificarla antes de dejarla pasar.
7. Cuando encuentres una petición interesante, puedes mandarla a **Repeater** (clic derecho → *Send to Repeater*) para reenviarla cambiando el contenido las veces que quieras, sin volver a usar el formulario cada vez.

Como el proyecto es temporal, todo se pierde al cerrar Burp. Antes de cerrar, copia a tus notas o capturas de pantalla lo que vayas a necesitar para el informe.

### Puntos de entrada para explorar en la aplicación

- Formulario de login (`/login`)
- Buscador de registros (`/registros?q=...`)
- Parámetro `id` del detalle (`/registro?id=...`)
- Parámetro `id` de la consulta de existencia (`/existe?id=...`)
- Formularios de alta y edición de registros
- Eliminación de un registro
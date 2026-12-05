# SQL Injection Practice — Secure Edition

Versión endurecida del laboratorio Flask/MySQL utilizado en el proyecto académico **“Mitigación y Prevención de Ataques de Inyección SQL”**. Esta versión conserva los endpoints y las funciones principales, pero incorpora controles para impedir la inyección SQL y reducir riesgos adicionales.

> **Importante:** el ZIP original debe conservarse por separado como laboratorio vulnerable de referencia. Esta carpeta contiene la edición corregida. Los usuarios y contraseñas de demostración son ficticios y conocidos; no reutilices estas credenciales ni despliegues esta configuración tal cual en producción.

## 1. Controles incorporados

- Consultas parametrizadas en login, búsqueda, detalle, existencia, alta, edición y eliminación.
- Identificadores numéricos validados como enteros positivos antes de consultar MySQL.
- Contraseñas almacenadas como hashes scrypt con sal individual (N=32768, r=8, p=3), no en texto plano.
- Usuario MySQL exclusivo para la aplicación, sin privilegios `root` ni permisos DDL.
- Secretos configurados mediante variables de entorno en `.env`, excluido del repositorio.
- Cookies de sesión `HttpOnly`, `SameSite=Lax`, duración limitada y opción `Secure` para HTTPS.
- Protección CSRF para formularios que modifican estado.
- Regeneración de sesión al iniciar sesión y cierre por POST.
- Mensajes genéricos al usuario y detalles técnicos únicamente en los logs del servidor.
- No se registran consultas SQL ni parámetros, evitando exponer credenciales y datos personales.
- Cabeceras HTTP de seguridad, límite de tamaño de petición y control de acceso administrativo al restablecimiento de datos.
- Contenedor de aplicación no privilegiado, sistema de archivos de solo lectura y capacidades Linux eliminadas.
- Red de base de datos interna y publicación de la aplicación únicamente en `127.0.0.1`.
- Versiones de dependencias Python fijadas en `app/requirements.txt`.

## 2. Preparar secretos

En la carpeta raíz del proyecto, copia `.env.example` como `.env`. Genera valores aleatorios diferentes para `MYSQL_ROOT_PASSWORD`, `APP_DB_PASSWORD` y `FLASK_SECRET_KEY`.

En Python puedes generar cada secreto con:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

No publiques ni compartas el archivo `.env`. Para este laboratorio local por HTTP deja `SESSION_COOKIE_SECURE=false`. En un entorno HTTPS configura `SESSION_COOKIE_SECURE=true`.

## 3. Iniciar la edición endurecida

Con Docker Desktop o Docker Engine y Docker Compose instalados:

```bash
docker compose up --build -d
```

Abre `http://127.0.0.1:5000`.

Cuentas ficticias iniciales:

| Usuario | Contraseña | Rol |
|---|---|---|
| `admin` | `admin123` | administrador |
| `maria` | `maria2024` | usuario |
| `carlos` | `carlos456` | usuario |

Las contraseñas se guardan como hashes scrypt; las contraseñas anteriores se conservan únicamente como datos de demostración para que puedan probar el laboratorio. Cámbialas por valores únicos antes de cualquier uso real. En esta edición solo el administrador puede restablecer los datos de ejemplo.

## 4. Migración de una base de datos del laboratorio anterior

La inicialización de MySQL solo ejecuta los scripts de `db/init/` cuando el directorio de datos está vacío. Si necesitas conservar registros de la versión anterior, no uses `docker compose down -v` ni elimines el volumen.

1. Desde la carpeta de la versión anterior, genera un respaldo lógico de la base de datos ficticia:

   ```bash
   docker compose exec -T db sh -c 'exec mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --databases registros' > respaldo_registros.sql
   ```

2. Detén la versión anterior sin borrar sus volúmenes (`docker compose down`, sin `-v`). Configura esta edición con un archivo `.env` nuevo y secretos distintos.
3. Inicia únicamente MySQL de esta edición para que cree el esquema y la cuenta restringida:

   ```bash
   docker compose up -d db
   ```

4. Importa el respaldo anterior sobre la base nueva:

   ```bash
   docker compose exec -T db sh -c 'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < respaldo_registros.sql
   ```

5. Ejecuta la migración administrativa. Convierte las contraseñas en texto plano a hashes scrypt, elimina la columna `password` heredada y crea/actualiza la cuenta restringida de la aplicación:

   ```bash
   docker compose --profile migration run --rm migrate
   ```

6. Inicia la aplicación:

   ```bash
   docker compose up --build -d app
   ```

Haz el respaldo antes de continuar y verifica que la importación y la migración terminaron correctamente. Si el esquema antiguo contiene nombres de usuario duplicados, resuelve esos duplicados antes de crear el índice único. La migración no debe ejecutarse sobre una base sin respaldo.

Si no necesitas conservar los datos ficticios de la versión anterior, puedes iniciar una base nueva. **Esto elimina los datos del volumen asociado si usas `down -v`:**

```bash
docker compose down -v
docker compose up --build -d
```

No ejecutes `down -v` si necesitas conservar registros o evidencias.

## 5. Comprobaciones

Estado de los servicios:

```bash
docker compose ps
```

Comprobación de salud de Flask:

```bash
curl -i http://127.0.0.1:5000/health
```

Logs de la aplicación:

```bash
docker compose logs -f app
```

La aplicación ya no imprime consultas SQL completas ni parámetros. Los errores internos quedan en los logs del servicio y no se devuelven al navegador.

Ejecutar pruebas unitarias desde la carpeta raíz:

```bash
python -m pip install -r app/requirements.txt
python -m unittest discover -s tests -v
```

## 6. Pruebas de seguridad sugeridas para el informe

Realiza estas pruebas únicamente contra este laboratorio local:

1. Intentar iniciar sesión con una cadena que antes permitía un bypass. Debe responder “Credenciales incorrectas” y no crear una sesión.
2. Introducir una cadena SQL en el buscador. Debe tratarse como texto de búsqueda y no modificar la estructura de la consulta.
3. Enviar un identificador con caracteres SQL a `/registro`, `/existe` y a las operaciones de edición/eliminación. Debe rechazarse con HTTP 400 antes de acceder a MySQL.
4. Enviar formularios POST sin token CSRF. Deben rechazarse con HTTP 400.
5. Iniciar sesión como usuario normal e intentar `POST /reset`. Debe responder HTTP 403.
6. Revisar la tabla `users`: debe existir `password_hash` y no debe existir la columna de contraseña en texto plano.
7. Revisar los permisos de la cuenta de aplicación con `SHOW GRANTS`. No debe tener privilegios administrativos ni permisos DDL.
8. Revisar los logs: no deben contener contraseñas, valores de formularios ni consultas completas con información del usuario.

Conserva capturas de Burp, salidas de pruebas y reportes de Semgrep como evidencia. Una prueba manual o un conjunto de pruebas unitarias no sustituyen una evaluación de penetración completa.

## 7. Límites y recomendaciones antes de producción

Esta versión está preparada para un laboratorio local y demostración académica; no equivale a una certificación de seguridad ni a una puesta en producción. Antes de publicar el sistema en Internet se requiere, como mínimo, HTTPS correctamente configurado, secretos administrados fuera de variables visibles del contenedor, política de contraseñas y cambio de claves de demostración, limitación de intentos de autenticación, monitoreo centralizado, copias de seguridad verificadas, revisión de dependencias e imágenes y pruebas de penetración independientes.

La parametrización es el control principal contra SQLi. La validación complementa este control, pero nunca lo sustituye.

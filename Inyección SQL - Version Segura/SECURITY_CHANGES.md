# Registro de correcciones de seguridad

**Proyecto:** Mitigación y Prevención de Ataques de Inyección SQL  
**Aplicación:** Registro de clientes (Flask + MySQL)  
**Versión:** Secure Edition  
**Alcance:** Remediación del código y de la configuración local del laboratorio. No constituye una auditoría independiente ni una certificación de seguridad.

## 1. Corrección de los ocho puntos reportados

| Punto reportado en la auditoría | Cambio aplicado |
|---|---|
| Login, `app.py` líneas originales 103–104 | La búsqueda de usuario usa `WHERE username = %s`; la contraseña se verifica en Python contra el hash almacenado. |
| Listado/buscador, línea original 129 | Los criterios `LIKE` se envían como parámetros separados. |
| Detalle, líneas originales 142–143 | El ID se valida como entero positivo y se consulta con `WHERE id = %s`. |
| Existencia, línea original 156 | El ID se valida y se consulta mediante parámetro, con `LIMIT 1`. |
| Alta, líneas originales 171–173 | El `INSERT` utiliza cuatro marcadores de parámetro. |
| Edición POST, líneas originales 193–195 | El `UPDATE` utiliza parámetros para todos los campos y para el ID. |
| Edición GET, líneas originales 206–207 | El `SELECT` de edición utiliza `WHERE id = %s`. |
| Eliminación, línea original 221 | El `DELETE` utiliza `WHERE id = %s`. |

Los identificadores se validan antes de llegar a MySQL. La validación de datos complementa la parametrización; no se utiliza como sustituto de ella.

## 2. Controles adicionales incorporados

1. **Contraseñas:** se reemplazó la columna `password` en texto plano por `password_hash`. Se usa scrypt con N=32768, r=8 y p=3, una sal aleatoria individual y comparación resistente a diferencias de tiempo.
2. **Cuenta de base de datos:** la aplicación deja de conectarse como `root`. La cuenta `vertice_app` (configurable) solo puede consultar `users` y realizar SELECT/INSERT/UPDATE/DELETE sobre `registros`.
3. **Secretos:** la clave de Flask y las credenciales de MySQL se reciben mediante variables de entorno. `.env` está excluido de Git y del contexto de construcción Docker.
4. **Sesiones:** se limita su duración, se activa `HttpOnly` y `SameSite=Lax`, y se regenera la sesión al autenticar. `Secure` se activa cuando el despliegue utiliza HTTPS.
5. **CSRF:** todos los formularios POST tienen token CSRF. El cierre de sesión pasa de GET a POST y también requiere token.
6. **Errores y logs:** el navegador recibe mensajes genéricos. Los logs no imprimen consultas SQL ni parámetros introducidos por usuarios.
7. **Validación:** se controlan longitudes, correo e identificadores numéricos. El tamaño máximo de la petición se limita a 16 KiB.
8. **Autorización:** el restablecimiento de datos de ejemplo queda limitado al rol `admin`.
9. **Cabeceras HTTP:** se agregan `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` y `Permissions-Policy`.
10. **Contenedores:** la aplicación se ejecuta con usuario no privilegiado, sistema de archivos de solo lectura, capacidades eliminadas y `no-new-privileges`. MySQL permanece en una red interna y el puerto web se publica solo en `127.0.0.1`.
11. **Dependencias:** se fijaron las versiones Python en `app/requirements.txt`.

## 3. Cambios de comportamiento que deben reflejarse en la documentación

- `/logout` cambia de GET a POST y requiere token CSRF.
- `/reset` requiere una sesión de administrador y token CSRF.
- Los usuarios normales conservan las operaciones de registro que ya existían; la autorización funcional para editar/eliminar registros de otros empleados aún debe definirse por la organización.
- Las contraseñas iniciales del laboratorio siguen siendo credenciales didácticas conocidas, pero ahora se almacenan como hashes. No deben reutilizarse fuera del laboratorio.
- La tabla `facturas` se conserva en el esquema, pero esta aplicación no implementa operaciones web sobre ella.

## 4. Migración de la base de datos anterior

Se incluye `app/migrate_passwords.py`, ejecutado únicamente mediante el perfil `migration`. La herramienta migra las contraseñas de texto plano a hashes, elimina la columna antigua, crea un índice único para `username` y asigna a la cuenta de la aplicación los privilegios mínimos requeridos.

Antes de la migración debe generarse y verificarse un respaldo. La guía paso a paso está en `README.md`. No se debe borrar un volumen de datos que contenga información que se necesite conservar.

## 5. Riesgos y tareas que siguen fuera del alcance de esta versión

- No se implementó ModSecurity/OWASP CRS ni un SIEM/IDS. La detección en menos de 15 minutos debe demostrarse en el entregable de monitoreo.
- No se configuró un sistema automatizado de respaldos ni se midió una restauración inferior a dos horas.
- No hay limitación distribuida de intentos de inicio de sesión, flujo de cambio/recuperación de contraseña ni MFA.
- La aplicación está diseñada para el laboratorio local. Antes de producción requiere HTTPS, secretos administrados adecuadamente, sustitución de las credenciales didácticas, revisión de permisos funcionales, monitoreo, respaldo/restauración, actualización de la imagen MySQL y pruebas de penetración independientes.
- La prueba unitaria y la revisión estática no prueban por sí solas que no existan vulnerabilidades. Se requiere ejecución sobre Docker/MySQL, pruebas manuales autorizadas y re-evaluación con las herramientas del proyecto.

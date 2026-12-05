# Estado de validación — Secure Edition

## Comprobaciones realizadas en el entorno de preparación

| Comprobación | Resultado | Alcance |
|---|---|---|
| Compilación sintáctica de los archivos Python (`py_compile` / AST) | Correcta | No importa ni ejecuta Flask/MySQL. |
| Sintaxis de scripts shell (`bash -n`) | Correcta | No ejecuta los scripts contra el contenedor MySQL. |
| Parseo de `docker-compose.yml` | Correcto | Se verificó YAML, publicación en loopback y red interna; no equivale a `docker compose config`. |
| Revisión estática de llamadas a `run_query` | Correcta | No se encontró una expresión de concatenación SQL pasada directamente como consulta dinámica. |
| Revisión de formularios POST | Correcta | Todos incluyen campo `csrf_token`. |
| Verificación de hashes sembrados | Correcta | Las tres credenciales didácticas verifican contra sus hashes scrypt. |
| Prueba del helper de contraseñas | Correcta | Hash, sal individual, aceptación de contraseña correcta y rechazo de incorrecta. |

## Comprobaciones todavía no ejecutadas

El entorno de preparación no dispone de Docker ni de Flask/MySQL Connector instalados, y no pudo descargar dependencias por falta de conectividad de red. Por tanto, no se ejecutaron aquí:

- `docker compose build` ni `docker compose up`;
- pruebas de integración contra un servidor MySQL;
- la suite `unittest` incluida en `tests/test_app_security.py`;
- análisis Semgrep;
- pruebas con Burp Suite o sqlmap;
- pruebas de restauración de respaldos ni del objetivo de detección de 15 minutos.

No debe reportarse que esas pruebas han pasado hasta ejecutarlas y conservar sus evidencias.

## Comandos para realizar la validación en el equipo del proyecto

Desde la raíz de este repositorio, una vez creado `.env`:

```bash
docker compose config
docker compose up --build -d
docker compose ps
curl -i http://127.0.0.1:5000/health
python -m pip install -r app/requirements.txt
python -m unittest discover -s tests -v
```

Después deben ejecutar las pruebas de los seis casos indicados en la sección 6 del `README.md`, repetir Semgrep y Burp contra la versión corregida, y documentar los resultados reales.

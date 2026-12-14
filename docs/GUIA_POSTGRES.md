# Guía de PostgreSQL: comandos y orden

Base: `bdempresa` · esquemas `mantenimiento` (usuarios) e `inventarios` (productos).
Todos los scripts están en la carpeta `sql/` y se ejecutan **en este orden**.

## Orden de ejecución

| # | Archivo | Se conecta a | Qué hace |
|---|---------|--------------|----------|
| 0 | `00_crear_bd.sql` | `postgres` | `CREATE DATABASE bdempresa` |
| 1 | `01_esquemas_tablas.sql` | `bdempresa` | Esquemas y tablas `usuario` y `producto` |
| 2 | `02_datos_iniciales.sql` | `bdempresa` | Usuario `admin` / `admin123` y 3 productos |
| 3 | `03_rutinas_inventarios.sql` | `bdempresa` | `fn_consultar_productos`, `fn_buscar_producto`, `sp_insertar/modificar/eliminar_producto` |
| 4 | `04_rutinas_login.sql` | `bdempresa` | `mantenimiento.fn_validar_usuario` |
| 5 | `05_pruebas.sql` | `bdempresa` | Pruebas dentro de una transacción con ROLLBACK (no deja datos) |
| – | `99_reiniciar.sql` | `postgres` | **Borra** `bdempresa` para empezar de cero |

> Si el profesor ya te dio las rutinas de inventarios, **no ejecutes el paso 3**
> (no se cambia su lógica sin consultarlo). El resto funciona igual.

## Opción A: todo de un solo comando

Desde la carpeta `sql/`:

```bash
psql -U postgres -h 127.0.0.1 -f instalar_todo.sql
```

En Windows, si `psql` no se reconoce, usa la ruta completa y UTF-8:

```bat
chcp 65001
"C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -h 127.0.0.1 -f instalar_todo.sql
```

Pide la contraseña del usuario `postgres`. Después, las pruebas:

```bash
psql -U postgres -h 127.0.0.1 -d bdempresa -f 05_pruebas.sql
```

## Opción B: paso a paso

```bash
psql -U postgres -h 127.0.0.1 -f 00_crear_bd.sql
psql -U postgres -h 127.0.0.1 -d bdempresa -f 01_esquemas_tablas.sql
psql -U postgres -h 127.0.0.1 -d bdempresa -f 02_datos_iniciales.sql
psql -U postgres -h 127.0.0.1 -d bdempresa -f 03_rutinas_inventarios.sql
psql -U postgres -h 127.0.0.1 -d bdempresa -f 04_rutinas_login.sql
psql -U postgres -h 127.0.0.1 -d bdempresa -f 05_pruebas.sql
```

## Opción C: pgAdmin

1. Clic derecho en *Databases* → *Create* → *Database…* → nombre `bdempresa`.
2. Selecciona `bdempresa` → *Tools* → *Query Tool* (Alt+Shift+Q).
3. Abre cada archivo (`01` a `04`) con el icono de carpeta y ejecuta con F5, **en orden**.
4. Refresca (F5 en el árbol) y verifica en *Schemas* → `inventarios` / `mantenimiento`.

## Comandos útiles dentro de `psql`

```text
psql -U postgres -h 127.0.0.1 -d bdempresa

\dn                              -- esquemas
\dt inventarios.*                -- tablas de inventarios
\df inventarios.*                -- funciones
\df mantenimiento.*
\df+ inventarios.sp_insertar_producto   -- firma de un procedimiento
\x                               -- vista expandida on/off
\q                               -- salir
```

Verificación rápida:

```sql
SELECT * FROM inventarios.fn_consultar_productos();
SELECT * FROM inventarios.fn_buscar_producto('CAL001');
SELECT * FROM mantenimiento.fn_validar_usuario('admin', 'admin123');   -- 1 fila
SELECT * FROM mantenimiento.fn_validar_usuario('admin', 'mala');       -- 0 filas

CALL inventarios.sp_insertar_producto('ABC123', 'Prueba', 'pieza', 10.50::money, 5);
CALL inventarios.sp_modificar_producto('ABC123', 'Prueba 2', 'caja', 12::money, 8);
CALL inventarios.sp_eliminar_producto('ABC123');
```

Los procedimientos informan con `RAISE NOTICE` (se ven como `NOTICE:` en psql y en la
pestaña *Messages* de pgAdmin). Una clave repetida **sí** lanza error (`unique_violation`).

## Conectar la app (`.env`)

```ini
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=bdempresa
DB_USER=postgres
DB_PASSWORD=tu_password
SECRET_KEY=una-cadena-larga-y-aleatoria
FLASK_DEBUG=0
```

Genera una `SECRET_KEY` con: `python -c "import secrets; print(secrets.token_hex(32))"`.
`.env` está en `.gitignore`; no lo subas a GitHub (usa `.env.example` como plantilla).

## Ejecutar la app

```bash
python -m venv env
env\Scripts\activate          # Windows   (Linux/Mac: source env/bin/activate)
pip install -r requirements.txt
python prueba_dao.py          # prueba de los DAO fuera de Flask
python server.py              # http://127.0.0.1:5050  → login: admin / admin123
```

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---------|-------|----------|
| `password authentication failed` | `DB_PASSWORD` incorrecta | Revisa `.env` |
| `connection refused` | PostgreSQL apagado o puerto distinto | Inicia el servicio; confirma `DB_PORT` |
| `database "bdempresa" does not exist` | Falta el paso 0 | Ejecuta `00_crear_bd.sql` |
| `function ... does not exist` al guardar | Precio no llega como `money` | El DAO ya usa `%s::money` con `Decimal` |
| Insertar “funciona” pero no cambia nada | Falta `commit` | `ConexionBD.ejecutar_procedimiento` ya confirma |
| `cannot change return type of existing function` | Ya tienes la rutina con otra firma | No ejecutes el paso 3; usa la del profesor |
| Acentos raros en la consola de Windows | Codificación | `chcp 65001` antes de `psql` |
| Reiniciar todo | — | `psql -U postgres -f 99_reiniciar.sql` y repite desde el paso 0 |

# AppWeb02 · Login y CRUD de productos (Flask + PostgreSQL)

Tienda "Día de Muertos" con login y CRUD de `inventarios.producto`.
Solo usa **Python (Flask, psycopg 3) y HTML (Jinja2 + Bootstrap 4.6 por CDN)**.
Todo el SQL (esquemas, tablas, funciones y procedimientos) se crea desde pgAdmin.

## Estructura

```text
AppWeb02/
├── server.py                       rutas, login_required, validaciones, CSRF
├── prueba_dao.py                   prueba de los DAO fuera de Flask (Fase 2C)
├── requirements.txt
├── .env / .env.example             conexión a PostgreSQL y SECRET_KEY
├── modelo/
│   ├── conexion/conexionbd.py      clase ConexionBD (único acceso a la BD)
│   └── dao/{producto_dao,usuario_dao}.py
├── templates/                      base, index, servicios, contacto, catalogo,
│                                   login, productos, producto_form, errorbd
└── static/                         imágenes
```

## Reglas del proyecto

- Todo acceso a la base pasa por `ConexionBD`.
- Solo se llaman funciones y procedimientos almacenados; nunca SQL directo a las tablas.
- Las rutinas de la base no se modifican sin consultar al profesor.

## Ejecución

```bash
python -m venv venv
venv\Scripts\activate            # Windows  (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # y editar DB_PASSWORD y SECRET_KEY
python server.py                 # http://127.0.0.1:5050/
python prueba_dao.py             # prueba de los DAO (opcional)
```

## Rutas

| Ruta | Método | Acceso |
|---|---|---|
| `/`, `/catalogo`, `/servicios`, `/contacto` | GET | público |
| `/login` | GET, POST | público |
| `/logout` | GET | público |
| `/productos` (`?q=clave` para buscar) | GET | login |
| `/productos/nuevo` | GET, POST | login |
| `/productos/editar/<clave>` | GET, POST | login |
| `/productos/eliminar/<clave>` | solo POST | login |

## Seguridad (Fase 7)

- `SECRET_KEY` y credenciales de la BD viven en `.env` (excluido de git); `debug` apagado por defecto.
- Token CSRF en todos los formularios POST; cookie de sesión `HttpOnly` y `SameSite=Lax`.
- Validación en servidor además de la del navegador; consultas siempre con parámetros.
- Limitación conocida: las contraseñas se guardan y comparan sin cifrar (lo pide la práctica).

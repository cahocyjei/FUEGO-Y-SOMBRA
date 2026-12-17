# FUEGO-Y-SOMBRA

API REST con FastAPI y SQL Server.

## Preparacion en Windows

1. Crea y activa un entorno virtual:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Instala dependencias:

   ```powershell
   pip install -r requirements-dev.txt
   ```

3. Copia `.env.example` a `.env` y completa la configuracion local de SQL Server.
   No subas `.env` al repositorio.

4. Si la base de datos aun no tiene el esquema de la aplicacion, inicializalo
   explicitamente:

   ```powershell
   python -m app.db.init
   ```

   El inicializador crea los roles `SUPER-ADMIN`, `ADMIN` y `USER`, sus permisos,
   asigna el rol `USER` a usuarios existentes sin rol y crea el usuario integrado
   `FStroyka`. El password inicial esta en `SUPER_ADMIN_INITIAL_PASSWORD`
   (`app/core/config.py` y `.env.example`); cambialo antes de inicializar.

5. Inicia el servidor:

   ```powershell
   uvicorn app.main:app --reload
   ```

La documentacion interactiva queda disponible en `/docs`; el estado de la API
se consulta en `/health`.

Para instalar solo las dependencias necesarias en produccion, usa
`pip install -r requirements.txt`. `requirements-dev.txt` tambien incluye
dependencias requeridas para ejecutar las pruebas.

## Rutas principales

Los recursos ofrecen `GET` para listar y consultar por ID, `POST` para crear,
`PUT` para reemplazar y `DELETE` para eliminar:

- `/api/v1/productos`
- `/api/v1/precios`
- `/api/v1/entradas`
- `/api/v1/salidas`
- `/api/v1/inventario`
- `/api/v1/nombres-pizza`
- `/api/v1/tamanos`
- `/api/v1/costos-pizza`
- `/api/v1/pizzas`
- `POST /api/v1/usuarios/registro` registra un usuario; acepta `nombre_usuario`,
  `email`, `password` y opcionalmente `datos_usuario`.
- `POST /api/v1/usuarios/login` valida `nombre_usuario` y `password`.
- `POST /api/v1/usuarios/admin` permite al `SUPER-ADMIN` crear un usuario `ADMIN`.
  Requiere HTTP Basic con las credenciales del SUPER-ADMIN.
- `PUT /api/v1/usuarios/super-admin/password` permite al SUPER-ADMIN cambiar
  solamente su contraseña. Requiere HTTP Basic.

Las contraseñas se almacenan como hashes PBKDF2, nunca en texto plano. El login
devuelve el rol y los permisos públicos del usuario. Las rutas protegidas usan
HTTP Basic con `nombre_usuario` como usuario y contraseña. La API no emite
tokens.

## Roles y permisos

- `SUPER-ADMIN`: todos los permisos del sistema y acceso a todas las rutas.
- `ADMIN`: `CREAR`, `LEER`, `ACTUALIZAR` y `ELIMINAR`.
- `USER`: `REGISTRO`, `LOGIN` y `LEER`. Todo usuario registrado recibe
  automaticamente este rol.

El usuario `ADMIN` solo puede ser creado por el `SUPER-ADMIN`. El nombre del
SUPER-ADMIN es `FStroyka`; su nombre no puede cambiarse mediante la API y su
única operación de actualización disponible es la contraseña.

Las tablas de usuario usan una relación uno a uno: cada fila de `DatosUsuario`
pertenece a un único `Usuario`. El inicializador `python -m app.db.init` crea
estas tablas junto con el resto del esquema.

```mermaid
erDiagram
    Usuario ||--o| DatosUsuario : tiene
    Usuario {
        int idUsuario PK
        nvarchar nombre_usuario UK
        nvarchar email UK
        nvarchar password_hash
    }
    DatosUsuario {
        int idUsuario PK, FK
        nvarchar nombre
        nvarchar documento
        nvarchar telefono
        date fecha_nacimiento
        nvarchar direccion
        nvarchar pais
        nvarchar ciudad
        nvarchar departamento
    }
```

Operaciones de negocio adicionales:

- `POST /api/v1/inventario/stock/{product_id}/recalcular` recibe `{"fecha": "AAAA-MM-DD"}` y guarda el stock calculado; se puede incluir `idInventario` para actualizar un registro existente.
- `POST /api/v1/pizzas/calcular` calcula el costo total y precio de venta; `idPizza` opcional indica que se actualice una pizza existente.
- `GET /api/v1/costos-pizza/{cost_id}/ingredientes` devuelve el detalle del ingrediente asociado al costo.

La API no crea ni modifica el esquema de la base de datos al arrancar.

## Probar solicitudes desde VS Code

Los archivos de la carpeta `requests/` contienen ejemplos HTTP para consultar
la API, crear y actualizar registros, y ejecutar los calculos de inventario y
precios de pizza. `05-usuarios.http` contiene solicitudes para registrar usuarios
con o sin datos personales e iniciar sesion. Estas solicitudes pasan por la API;
no son consultas SQL directas.

1. Instala la extension **REST Client** de Huachao Mao (`humao.rest-client`)
   desde Extensions en VS Code.
2. Inicia la API con `uvicorn app.main:app --reload`.
3. Abre un archivo `.http` y selecciona **Send Request** sobre la solicitud.
4. En `01-consultas.http`, reemplaza los IDs de ejemplo por IDs existentes.
   Las solicitudes `POST` y `PUT` escriben en la base de datos; `DELETE`
   elimina registros. Prueba las escrituras y eliminaciones solo con una base
   de datos de desarrollo.

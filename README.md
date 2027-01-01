# FUEGO-Y-SOMBRA

API REST con FastAPI y PostgreSQL alojado en Neon.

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

3. Copia `.env.example` a `.env`, configura `DATABASE_URL` con la cadena de
   conexión de Neon y ajusta los secretos de la API. No subas `.env` al
   repositorio.

4. Configura `SUPER_ADMIN_INITIAL_PASSWORD` con una contraseña segura. Al
   arrancar, la aplicación crea las tablas que falten y aplica una sola vez,
   en orden y dentro de transacciones, las migraciones de `migrations/`;
   registra las versiones aplicadas en `schema_migrations`. Si no existe
   `FStroyka`, lo crea con el rol `admin` y esa contraseña inicial:

   ```powershell
   uvicorn app.main:app --reload
   ```

   Si `FStroyka` ya existe, el arranque conserva su contraseña y asegura que
   tenga únicamente el rol `admin`. La contraseña inicial solo es obligatoria
   cuando el usuario aún no existe. También puedes ejecutar
   `python -m app.db.init` manualmente para inicializar la base de datos.

   La migración de pasta base conserva columnas antiguas que ya no usa la API.
   Si hay recetas existentes sin las referencias requeridas a productos, la
   migración se detiene sin borrar esos datos; primero se deben completar esas
   referencias.

## Iniciar el servidor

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
- `/api/v1/pasta-base`
- `/api/v1/masa-base`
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
- `POST /api/v1/usuarios/login` valida `nombre_usuario` y `password`, y devuelve
  tokens de acceso y renovacion.
- `POST /api/v1/usuarios/refresh` rota el refresh token.
- `POST /api/v1/usuarios/recuperar-password` inicia la recuperacion por correo.
- `POST /api/v1/usuarios/restablecer-password` confirma el restablecimiento con el token recibido.
- `PATCH /api/v1/usuarios/{id}/role` asigna uno de los cuatro roles; solo admin.
- `POST /api/v1/pedidos/` usa el usuario del token y calcula precios en servidor.

Las contraseñas usan Argon2 mediante `pwdlib`. Las rutas protegidas usan
`Authorization: Bearer <access_token>`. Los refresh tokens se almacenan como hash
SHA-256 y se pueden revocar. Para JWT propio se requiere `JWT_SECRET`; el secreto
debe administrarse fuera del repositorio.

## Roles y permisos

Los permisos efectivos se consultan desde `RolPermiso` y `Permiso` en cada
solicitud autenticada. Cada usuario recibe un rol al crearse; sus permisos se
heredan de las asignaciones de ese rol en la base de datos. Actualizar esas
asignaciones se refleja en las siguientes solicitudes, incluso si el usuario
ya tiene un token vigente.

- `admin`: acceso total.
- `staff`: consulta todos los pedidos y avanza estados operativos.
- `delivery`: consulta pedidos de reparto y actualiza entregas.
- `customer`: crea pedidos propios, consulta su historial y su detalle. Todo usuario registrado recibe
  automaticamente este rol.

Las tablas de usuario usan una relación uno a uno: cada fila de `DatosUsuario`
pertenece a un único `Usuario`. El inicializador `python -m app.db.init` crea
estas tablas junto con el resto del esquema.

```mermaid
erDiagram
    Usuario ||--o| DatosUsuario : tiene
    Usuario {
        int idUsuario PK
        varchar nombre_usuario UK
        varchar email UK
        varchar password_hash
    }
    DatosUsuario {
        int idUsuario PK, FK
        varchar nombre
        varchar documento
        varchar telefono
        date fecha_nacimiento
        varchar direccion
        varchar pais
        varchar ciudad
        varchar departamento
    }
```

Operaciones de negocio adicionales:

- `POST /api/v1/inventario/stock/{product_id}/recalcular` recibe `{"fecha": "AAAA-MM-DD"}` y guarda el stock calculado; se puede incluir `idInventario` para actualizar un registro existente.
- `POST` y `PUT /api/v1/pasta-base` reciben `estado` y `list_items`, con los productos `tomate`, `cebolla`, `ajo`, `sal`, `azucar` u `oregano`; cada cantidad debe estar entre 5 y 1000. Se requiere un producto existente con un precio activo por gramo. La documentación interactiva ofrece autenticación Bearer para el token de acceso. La respuesta de creación incluye `idPrecio` y el `total` calculado por item, además de `cantidad_total` y `total` con los acumulados de la lista.
- `PastaBase.list_items` se persiste como JSONB. El `idPrecio` dentro del JSON es una referencia lógica, no una FK relacional.
- `POST` y `PUT /api/v1/masa-base` reciben `estado` y `list_items`, con los productos `harina`, `levadura`, `aceite`, `agua`, `azúcar`/`azucar` o `sal`. Cada cantidad debe estar entre 5 y 1000 gramos.
- Para los productos que existen en `Producto`, la API toma el precio activo por gramo y calcula `total = precio_gramo * cantidad`. El producto `agua` no requiere registro ni precio: se conserva su cantidad con `precio_gramo` y `total` igual a `0`.
- `MasaBase.list_items` se persiste como JSONB. La respuesta incluye `cantidad_total` y el acumulado `total`. Cada item contiene `idPrecio`, `precio_gramo`, `producto`, `cantidad` y `total`.
- Ejemplo de creación:

  ```json
  {
    "estado": true,
    "list_items": [
      {"producto": "harina", "cantidad": 500},
      {"producto": "levadura", "cantidad": 20},
      {"producto": "aceite", "cantidad": 30},
      {"producto": "agua", "cantidad": 300},
      {"producto": "azucar", "cantidad": 25},
      {"producto": "sal", "cantidad": 10}
    ]
  }
  ```

- `POST /api/v1/pizzas/calcular` calcula el costo total y precio de venta; `idPizza` opcional indica que se actualice una pizza existente.
- `GET /api/v1/costos-pizza/{cost_id}/ingredientes` devuelve el detalle del ingrediente asociado al costo.

El arranque de la API crea las tablas que falten y asegura los roles, permisos
y el usuario administrador integrado.

## Probar solicitudes desde VS Code

Los archivos de la carpeta `requests/` contienen ejemplos HTTP para consultar
la API, crear y actualizar registros, y ejecutar los calculos de inventario y
precios de pizza. `01-consultas.http` y `02-escrituras.http` incluyen consultas
y escrituras para pastas base y masas base. Los ingredientes de masa base
excepto `agua` referencian productos existentes con precios activos por gramo.
`05-usuarios.http` contiene solicitudes para registrar usuarios
con o sin datos personales e iniciar sesion. Estas solicitudes pasan por la API;
no son consultas SQL directas.

1. Instala la extension **REST Client** de Huachao Mao (`humao.rest-client`)
   desde Extensions en VS Code.
2. Inicia la API con `uvicorn app.main:app --reload`.
3. Abre un archivo `.http` y selecciona **Send Request** sobre la solicitud.
   Los ejemplos configuran `@apiBase` como `{{baseUrl}}/api/v1`; actualiza
   `@baseUrl` si la API corre en otro host o puerto. En los archivos con rutas
   protegidas, ejecuta primero la solicitud `iniciarSesion` de ese mismo
   archivo para obtener el token.
4. En `01-consultas.http`, reemplaza los IDs de ejemplo por IDs existentes.
   Las solicitudes `POST` y `PUT` escriben en la base de datos; `DELETE`
   elimina registros. Prueba las escrituras y eliminaciones solo con una base
   de datos de desarrollo.

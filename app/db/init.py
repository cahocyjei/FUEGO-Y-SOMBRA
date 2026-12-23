from app.db.connection import get_connection
from app.db.schema import initialize_schema
from app.core.config import (
    SUPER_ADMIN_INITIAL_PASSWORD,
    SUPER_ADMIN_USERNAME,
)
from app.services.passwords import hash_password


def seed_roles_permissions_and_superadmin(connection) -> None:
    cursor = connection.cursor()

    roles = (
        ("customer", "Cliente final"),
        ("staff", "Personal de cocina/caja"),
        ("delivery", "Repartidor"),
        ("admin", "Administrador con acceso total"),
    )
    for name, description in roles:
        cursor.execute(
            """
            INSERT INTO Rol (nombre, descripcion) VALUES (%s, %s)
            ON CONFLICT (nombre) DO NOTHING
            """,
            (name, description),
        )
    permissions = (
        ("REGISTRO", "Registrarse como usuario"),
        ("LOGIN", "Iniciar sesion"),
        ("LEER_MENU", "Consultar menu"),
        ("CREAR_PEDIDO", "Crear pedidos"),
        ("VER_PEDIDOS", "Consultar pedidos"),
        ("ACTUALIZAR_ESTADO", "Actualizar estados"),
        ("GESTIONAR_USUARIOS", "Gestionar usuarios"),
        ("GESTIONAR_MENU", "Gestionar productos y precios"),
    )
    for name, description in permissions:
        cursor.execute(
            """
            INSERT INTO Permiso (nombre, descripcion) VALUES (%s, %s)
            ON CONFLICT (nombre) DO NOTHING
            """,
            (name, description),
        )

    cursor.execute(
        """
        INSERT INTO RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM Rol r
        CROSS JOIN Permiso p
        WHERE r.nombre = 'admin'
        AND NOT EXISTS (
            SELECT 1 FROM RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM Rol r
        JOIN Permiso p ON p.nombre IN ('GESTIONAR_USUARIOS', 'GESTIONAR_MENU', 'VER_PEDIDOS', 'ACTUALIZAR_ESTADO')
        WHERE r.nombre = 'admin'
        AND NOT EXISTS (
            SELECT 1 FROM RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM Rol r
        JOIN Permiso p ON p.nombre IN ('REGISTRO', 'LOGIN', 'LEER_MENU', 'CREAR_PEDIDO', 'VER_PEDIDOS')
        WHERE r.nombre = 'customer'
        AND NOT EXISTS (
            SELECT 1 FROM RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM Rol r
        JOIN Permiso p ON p.nombre IN ('LEER_MENU','VER_PEDIDOS','ACTUALIZAR_ESTADO')
        WHERE r.nombre = 'staff'
        AND NOT EXISTS (
            SELECT 1 FROM RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM Rol r
        JOIN Permiso p ON p.nombre IN ('VER_PEDIDOS','ACTUALIZAR_ESTADO')
        WHERE r.nombre = 'delivery'
        AND NOT EXISTS (
            SELECT 1 FROM RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )

    cursor.execute("SELECT idRol FROM Rol WHERE nombre = 'admin'")
    admin_role = cursor.fetchone()
    if admin_role is None:
        raise RuntimeError("Could not find the admin role")

    cursor.execute(
        "SELECT idUsuario FROM Usuario WHERE nombre_usuario = %s",
        (SUPER_ADMIN_USERNAME,),
    )
    superadmin = cursor.fetchone()
    if superadmin is None:
        if not SUPER_ADMIN_INITIAL_PASSWORD:
            raise RuntimeError(
                "SUPER_ADMIN_INITIAL_PASSWORD must be set to create the administrator user"
            )
        cursor.execute(
            """
            INSERT INTO Usuario (nombre_usuario, email, password_hash)
            VALUES (%s, %s, %s)
            ON CONFLICT (nombre_usuario) DO NOTHING
            RETURNING idUsuario
            """,
            (
                SUPER_ADMIN_USERNAME,
                "superadmin@fuegoysombra.local",
                hash_password(SUPER_ADMIN_INITIAL_PASSWORD),
            ),
        )
        superadmin = cursor.fetchone()
        if superadmin is None:
            cursor.execute(
                "SELECT idUsuario FROM Usuario WHERE nombre_usuario = %s",
                (SUPER_ADMIN_USERNAME,),
            )
            superadmin = cursor.fetchone()
            if superadmin is None:
                raise RuntimeError("Could not create the administrator user")
        superadmin_id = int(superadmin[0])
    else:
        superadmin_id = int(superadmin[0])

    cursor.execute("DELETE FROM UsuarioRol WHERE idUsuario = %s", (superadmin_id,))
    cursor.execute(
        """
        INSERT INTO UsuarioRol (idUsuario, idRol)
        VALUES (%s, %s)
        """,
        (superadmin_id, int(admin_role[0])),
    )

    cursor.execute(
        """
        INSERT INTO UsuarioRol (idUsuario, idRol)
        SELECT u.idUsuario, r.idRol
        FROM Usuario u
        CROSS JOIN Rol r
        WHERE r.nombre = 'customer'
        AND NOT EXISTS (SELECT 1 FROM UsuarioRol ur WHERE ur.idUsuario = u.idUsuario)
        """
    )
    connection.commit()


def initialize_database() -> None:
    connection = get_connection()
    try:
        initialize_schema(connection)
        seed_roles_permissions_and_superadmin(connection)
    finally:
        connection.close()


def main() -> None:
    initialize_database()


if __name__ == "__main__":
    main()

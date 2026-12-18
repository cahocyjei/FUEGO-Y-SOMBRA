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
            IF NOT EXISTS (SELECT 1 FROM dbo.Rol WHERE nombre = ?)
                INSERT INTO dbo.Rol (nombre, descripcion) VALUES (?, ?)
            """,
            (name, name, description),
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
            IF NOT EXISTS (SELECT 1 FROM dbo.Permiso WHERE nombre = ?)
                INSERT INTO dbo.Permiso (nombre, descripcion) VALUES (?, ?)
            """,
            (name, name, description),
        )

    cursor.execute(
        """
        INSERT INTO dbo.RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM dbo.Rol r
        CROSS JOIN dbo.Permiso p
        WHERE r.nombre = 'admin'
        AND NOT EXISTS (
            SELECT 1 FROM dbo.RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO dbo.RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM dbo.Rol r
        JOIN dbo.Permiso p ON p.nombre IN ('GESTIONAR_USUARIOS', 'GESTIONAR_MENU', 'VER_PEDIDOS', 'ACTUALIZAR_ESTADO')
        WHERE r.nombre = 'admin'
        AND NOT EXISTS (
            SELECT 1 FROM dbo.RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO dbo.RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM dbo.Rol r
        JOIN dbo.Permiso p ON p.nombre IN ('REGISTRO', 'LOGIN', 'LEER_MENU', 'CREAR_PEDIDO', 'VER_PEDIDOS')
        WHERE r.nombre = 'customer'
        AND NOT EXISTS (
            SELECT 1 FROM dbo.RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO dbo.RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM dbo.Rol r
        JOIN dbo.Permiso p ON p.nombre IN ('LEER_MENU','VER_PEDIDOS','ACTUALIZAR_ESTADO')
        WHERE r.nombre = 'staff'
        AND NOT EXISTS (
            SELECT 1 FROM dbo.RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO dbo.RolPermiso (idRol, idPermiso)
        SELECT r.idRol, p.idPermiso
        FROM dbo.Rol r
        JOIN dbo.Permiso p ON p.nombre IN ('VER_PEDIDOS','ACTUALIZAR_ESTADO')
        WHERE r.nombre = 'delivery'
        AND NOT EXISTS (
            SELECT 1 FROM dbo.RolPermiso rp
            WHERE rp.idRol = r.idRol AND rp.idPermiso = p.idPermiso
        )
        """
    )

    cursor.execute(
        "SELECT idUsuario FROM dbo.Usuario WHERE nombre_usuario = ?",
        (SUPER_ADMIN_USERNAME,),
    )
    superadmin = cursor.fetchone()
    if superadmin is None:
        cursor.execute(
            """
            INSERT INTO dbo.Usuario (nombre_usuario, email, password_hash)
            OUTPUT INSERTED.idUsuario
            VALUES (?, ?, ?)
            """,
            (
                SUPER_ADMIN_USERNAME,
                "superadmin@fuegoysombra.local",
                hash_password(SUPER_ADMIN_INITIAL_PASSWORD),
            ),
        )
        superadmin = cursor.fetchone()
        if superadmin is None:
            raise RuntimeError("Could not create the administrator user")
        superadmin_id = int(superadmin[0])
    else:
        superadmin_id = int(superadmin[0])
        cursor.execute(
            """
            UPDATE dbo.Usuario
            SET password_hash = ?
            WHERE idUsuario = ?
            """,
            (hash_password(SUPER_ADMIN_INITIAL_PASSWORD), superadmin_id),
        )

    cursor.execute(
        """
        INSERT INTO dbo.UsuarioRol (idUsuario, idRol)
        SELECT ?, r.idRol
        FROM dbo.Rol r
        WHERE r.nombre = 'admin'
        AND NOT EXISTS (
            SELECT 1 FROM dbo.UsuarioRol ur
            WHERE ur.idUsuario = ? AND ur.idRol = r.idRol
        )
        """,
        (superadmin_id, superadmin_id),
    )

    cursor.execute(
        """
        INSERT INTO dbo.UsuarioRol (idUsuario, idRol)
        SELECT u.idUsuario, r.idRol
        FROM dbo.Usuario u
        CROSS JOIN dbo.Rol r
        WHERE r.nombre = 'customer'
        AND NOT EXISTS (SELECT 1 FROM dbo.UsuarioRol ur WHERE ur.idUsuario = u.idUsuario)
        """
    )
    connection.commit()


def main() -> None:
    connection = get_connection()
    try:
        initialize_schema(connection)
        seed_roles_permissions_and_superadmin(connection)
    finally:
        connection.close()


if __name__ == "__main__":
    main()

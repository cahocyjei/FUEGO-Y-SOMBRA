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
        ("SUPER-ADMIN", "Acceso total al sistema"),
        ("ADMIN", "Crear, leer, actualizar y eliminar recursos"),
        ("USER", "Registro, login y lectura"),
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
        ("LEER", "Consultar recursos"),
        ("CREAR", "Crear recursos"),
        ("ACTUALIZAR", "Actualizar recursos"),
        ("ELIMINAR", "Eliminar recursos"),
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
        WHERE r.nombre = 'SUPER-ADMIN'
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
        JOIN dbo.Permiso p ON p.nombre IN ('LEER', 'CREAR', 'ACTUALIZAR', 'ELIMINAR')
        WHERE r.nombre = 'ADMIN'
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
        JOIN dbo.Permiso p ON p.nombre IN ('REGISTRO', 'LOGIN', 'LEER')
        WHERE r.nombre = 'USER'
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
            raise RuntimeError("Could not create the SUPER-ADMIN user")
        superadmin_id = int(superadmin[0])
    else:
        superadmin_id = int(superadmin[0])

    cursor.execute(
        """
        INSERT INTO dbo.UsuarioRol (idUsuario, idRol)
        SELECT ?, r.idRol
        FROM dbo.Rol r
        WHERE r.nombre = 'SUPER-ADMIN'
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
        WHERE r.nombre = 'USER'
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

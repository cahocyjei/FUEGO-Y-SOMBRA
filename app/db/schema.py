import pyodbc


SCHEMA_SQL = """
IF OBJECT_ID('dbo.Pizza', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Pizza (
        idPizza INT IDENTITY(1,1) PRIMARY KEY,
        idNombreP INT NOT NULL,
        idTamano INT NOT NULL,
        idProducto INT NOT NULL,
        cantidad_gramos FLOAT NOT NULL,
        idGramaje INT NOT NULL,
        total FLOAT NOT NULL,
        porcentajeVentCosto FLOAT NOT NULL,
        precioVenta FLOAT NOT NULL
    );
END;

IF OBJECT_ID('dbo.CostoPizza', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.CostoPizza (
        idCostoPizza INT IDENTITY(1,1) PRIMARY KEY,
        idNombreP INT NOT NULL,
        idTamano INT NOT NULL,
        idProducto INT NOT NULL,
        cantidad_gramos FLOAT NOT NULL,
        idGramaje INT NOT NULL,
        total FLOAT NOT NULL
    );
END;

IF OBJECT_ID('dbo.Producto', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Producto (
        idProducto INT IDENTITY(1,1) PRIMARY KEY,
        nombre NVARCHAR(150) NOT NULL,
        marca NVARCHAR(100) NOT NULL,
        empaque NVARCHAR(100) NOT NULL,
        unixEmpaque INT NOT NULL,
        pesoGr INT NOT NULL
    );
END;

IF OBJECT_ID('dbo.Precio', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Precio (
        idPrecio INT IDENTITY(1,1) PRIMARY KEY,
        fecha DATE NOT NULL,
        idProducto INT NOT NULL,
        precioUnid FLOAT NOT NULL,
        precioGr FLOAT NOT NULL,
        estado BIT NOT NULL
    );
END;

IF OBJECT_ID('dbo.SalidaP', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.SalidaP (
        idSalidaP INT IDENTITY(1,1) PRIMARY KEY,
        fecha DATE NOT NULL,
        idProducto INT NOT NULL,
        salida FLOAT NOT NULL,
        empaque NVARCHAR(100) NOT NULL
    );
END;

IF OBJECT_ID('dbo.Inventario', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Inventario (
        idInventario INT IDENTITY(1,1) PRIMARY KEY,
        fecha DATE NOT NULL,
        idProducto INT NOT NULL,
        stock FLOAT NOT NULL
    );
END;

IF OBJECT_ID('dbo.EntradaP', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.EntradaP (
        idEntradaP INT IDENTITY(1,1) PRIMARY KEY,
        fecha DATE NOT NULL,
        idProducto INT NOT NULL,
        entrada FLOAT NOT NULL,
        empaque NVARCHAR(100) NOT NULL
    );
END;

IF OBJECT_ID('dbo.NombrePizza', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.NombrePizza (
        idNombreP INT IDENTITY(1,1) PRIMARY KEY,
        nombre NVARCHAR(150) NOT NULL
    );
END;

IF OBJECT_ID('dbo.Tamano', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Tamano (
        idTamano INT IDENTITY(1,1) PRIMARY KEY,
        tamano NVARCHAR(100) NOT NULL UNIQUE,
        porciones INT NOT NULL
    );
END;

IF OBJECT_ID('dbo.Usuario', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Usuario (
        idUsuario INT IDENTITY(1,1) PRIMARY KEY,
        nombre_usuario NVARCHAR(50) NOT NULL UNIQUE,
        email NVARCHAR(254) NOT NULL UNIQUE,
        password_hash NVARCHAR(256) NOT NULL
    );
END;

IF OBJECT_ID('dbo.DatosUsuario', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.DatosUsuario (
        idUsuario INT NOT NULL PRIMARY KEY,
        nombre NVARCHAR(150) NOT NULL,
        documento NVARCHAR(50) NOT NULL,
        telefono NVARCHAR(30) NOT NULL,
        fecha_nacimiento DATE NOT NULL,
        direccion NVARCHAR(250) NOT NULL,
        pais NVARCHAR(100) NOT NULL,
        ciudad NVARCHAR(100) NOT NULL,
        departamento NVARCHAR(100) NOT NULL,
        CONSTRAINT FK_DatosUsuario_Usuario
            FOREIGN KEY (idUsuario) REFERENCES dbo.Usuario(idUsuario)
            ON DELETE CASCADE
    );
END;

IF OBJECT_ID('dbo.Rol', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Rol (
        idRol INT IDENTITY(1,1) PRIMARY KEY,
        nombre NVARCHAR(50) NOT NULL UNIQUE,
        descripcion NVARCHAR(250) NULL
    );
END;

IF OBJECT_ID('dbo.Permiso', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Permiso (
        idPermiso INT IDENTITY(1,1) PRIMARY KEY,
        nombre NVARCHAR(50) NOT NULL UNIQUE,
        descripcion NVARCHAR(250) NULL
    );
END;

IF OBJECT_ID('dbo.RolPermiso', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.RolPermiso (
        idRol INT NOT NULL,
        idPermiso INT NOT NULL,
        PRIMARY KEY (idRol, idPermiso),
        CONSTRAINT FK_RolPermiso_Rol
            FOREIGN KEY (idRol) REFERENCES dbo.Rol(idRol)
            ON DELETE CASCADE,
        CONSTRAINT FK_RolPermiso_Permiso
            FOREIGN KEY (idPermiso) REFERENCES dbo.Permiso(idPermiso)
            ON DELETE CASCADE
    );
END;

IF OBJECT_ID('dbo.UsuarioRol', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.UsuarioRol (
        idUsuario INT NOT NULL,
        idRol INT NOT NULL,
        PRIMARY KEY (idUsuario, idRol),
        CONSTRAINT FK_UsuarioRol_Usuario
            FOREIGN KEY (idUsuario) REFERENCES dbo.Usuario(idUsuario)
            ON DELETE CASCADE,
        CONSTRAINT FK_UsuarioRol_Rol
            FOREIGN KEY (idRol) REFERENCES dbo.Rol(idRol)
            ON DELETE CASCADE
    );
END;

IF COL_LENGTH('dbo.Pizza', 'idNombreP') IS NULL
    ALTER TABLE dbo.Pizza ADD idNombreP INT NULL;

IF COL_LENGTH('dbo.Pizza', 'idTamano') IS NULL
    ALTER TABLE dbo.Pizza ADD idTamano INT NULL;

IF COL_LENGTH('dbo.Pizza', 'idProducto') IS NULL
    ALTER TABLE dbo.Pizza ADD idProducto INT NULL;

IF COL_LENGTH('dbo.Pizza', 'cantidad_gramos') IS NULL
    ALTER TABLE dbo.Pizza ADD cantidad_gramos FLOAT NULL;

IF COL_LENGTH('dbo.Pizza', 'idGramaje') IS NULL
    ALTER TABLE dbo.Pizza ADD idGramaje INT NULL;

IF COL_LENGTH('dbo.Pizza', 'total') IS NULL
    ALTER TABLE dbo.Pizza ADD total FLOAT NULL;

IF COL_LENGTH('dbo.SalidaP', 'idSalidaP') IS NULL
    ALTER TABLE dbo.SalidaP ADD idSalidaP INT IDENTITY(1,1) NOT NULL;

IF COL_LENGTH('dbo.EntradaP', 'idEntradaP') IS NULL
    ALTER TABLE dbo.EntradaP ADD idEntradaP INT IDENTITY(1,1) NOT NULL;

IF COL_LENGTH('dbo.Inventario', 'idInventario') IS NULL
    ALTER TABLE dbo.Inventario ADD idInventario INT IDENTITY(1,1) NOT NULL;

IF COL_LENGTH('dbo.CostoPizza', 'idCostoPizza') IS NULL
    ALTER TABLE dbo.CostoPizza ADD idCostoPizza INT IDENTITY(1,1) NOT NULL;

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Precio_Producto'
)
    ALTER TABLE dbo.Precio ADD CONSTRAINT FK_Precio_Producto
    FOREIGN KEY (idProducto) REFERENCES dbo.Producto(idProducto);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_SalidaP_Producto'
)
    ALTER TABLE dbo.SalidaP ADD CONSTRAINT FK_SalidaP_Producto
    FOREIGN KEY (idProducto) REFERENCES dbo.Producto(idProducto);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Inventario_Producto'
)
    ALTER TABLE dbo.Inventario ADD CONSTRAINT FK_Inventario_Producto
    FOREIGN KEY (idProducto) REFERENCES dbo.Producto(idProducto);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_EntradaP_Producto'
)
    ALTER TABLE dbo.EntradaP ADD CONSTRAINT FK_EntradaP_Producto
    FOREIGN KEY (idProducto) REFERENCES dbo.Producto(idProducto);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_CostoPizza_NombrePizza'
)
    ALTER TABLE dbo.CostoPizza ADD CONSTRAINT FK_CostoPizza_NombrePizza
    FOREIGN KEY (idNombreP) REFERENCES dbo.NombrePizza(idNombreP);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_CostoPizza_Tamano'
)
    ALTER TABLE dbo.CostoPizza ADD CONSTRAINT FK_CostoPizza_Tamano
    FOREIGN KEY (idTamano) REFERENCES dbo.Tamano(idTamano);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_CostoPizza_Producto'
)
    ALTER TABLE dbo.CostoPizza ADD CONSTRAINT FK_CostoPizza_Producto
    FOREIGN KEY (idProducto) REFERENCES dbo.Producto(idProducto);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Pizza_NombrePizza'
)
    ALTER TABLE dbo.Pizza ADD CONSTRAINT FK_Pizza_NombrePizza
    FOREIGN KEY (idNombreP) REFERENCES dbo.NombrePizza(idNombreP);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Pizza_Tamano'
)
    ALTER TABLE dbo.Pizza ADD CONSTRAINT FK_Pizza_Tamano
    FOREIGN KEY (idTamano) REFERENCES dbo.Tamano(idTamano);

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Pizza_Producto'
)
    ALTER TABLE dbo.Pizza ADD CONSTRAINT FK_Pizza_Producto
    FOREIGN KEY (idProducto) REFERENCES dbo.Producto(idProducto);
"""


def initialize_schema(connection: pyodbc.Connection) -> None:
    cursor = connection.cursor()
    cursor.execute(SCHEMA_SQL)
    connection.commit()

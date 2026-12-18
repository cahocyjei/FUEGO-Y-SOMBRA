SET XACT_ABORT ON;
BEGIN TRANSACTION;

UPDATE dbo.Rol SET nombre = 'admin'
WHERE nombre IN ('SUPER-ADMIN', 'ADMIN');
UPDATE dbo.Rol SET nombre = 'customer'
WHERE nombre = 'USER';

MERGE dbo.Rol AS target
USING (VALUES
    ('customer', 'Cliente final'),
    ('staff', 'Personal de cocina/caja'),
    ('delivery', 'Repartidor'),
    ('admin', 'Administrador con acceso total')
) AS source(nombre, descripcion)
ON target.nombre = source.nombre
WHEN MATCHED THEN UPDATE SET descripcion = source.descripcion
WHEN NOT MATCHED THEN INSERT (nombre, descripcion) VALUES (source.nombre, source.descripcion);

DELETE FROM dbo.Rol
WHERE nombre NOT IN ('customer','staff','delivery','admin');

IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE name = 'CK_Rol_nombre')
    ALTER TABLE dbo.Rol ADD CONSTRAINT CK_Rol_nombre
    CHECK (nombre IN ('customer','staff','delivery','admin'));

IF OBJECT_ID('dbo.UsuarioRol','U') IS NOT NULL
    CREATE INDEX IX_UsuarioRol_user ON dbo.UsuarioRol(idUsuario);

IF OBJECT_ID('dbo.RefreshToken','U') IS NULL
BEGIN
    CREATE TABLE dbo.RefreshToken (
        idRefreshToken INT IDENTITY(1,1) PRIMARY KEY,
        idUsuario INT NOT NULL,
        token_hash CHAR(64) NOT NULL UNIQUE,
        expires_at DATETIMEOFFSET NOT NULL,
        revoked_at DATETIMEOFFSET NULL,
        created_at DATETIMEOFFSET NOT NULL CONSTRAINT DF_RefreshToken_created_at DEFAULT SYSDATETIMEOFFSET(),
        CONSTRAINT FK_RefreshToken_Usuario FOREIGN KEY (idUsuario) REFERENCES dbo.Usuario(idUsuario) ON DELETE CASCADE
    );
    CREATE INDEX IX_RefreshToken_usuario ON dbo.RefreshToken(idUsuario);
END;

IF OBJECT_ID('dbo.Pedido','U') IS NULL
BEGIN
    CREATE TABLE dbo.Pedido (
        idPedido INT IDENTITY(1,1) PRIMARY KEY,
        idUsuario INT NOT NULL,
        estado NVARCHAR(30) NOT NULL,
        subtotal DECIMAL(18,2) NOT NULL,
        impuesto DECIMAL(18,2) NOT NULL,
        descuento DECIMAL(18,2) NOT NULL,
        total DECIMAL(18,2) NOT NULL,
        created_at DATETIMEOFFSET NOT NULL CONSTRAINT DF_Pedido_created_at DEFAULT SYSDATETIMEOFFSET(),
        CONSTRAINT FK_Pedido_Usuario FOREIGN KEY (idUsuario) REFERENCES dbo.Usuario(idUsuario),
        CONSTRAINT CK_Pedido_estado CHECK (estado IN ('pendiente','preparando','listo','en_camino','entregado','cancelado'))
    );
    CREATE INDEX IX_Pedido_user_estado ON dbo.Pedido(idUsuario, estado);
END;

IF OBJECT_ID('dbo.PedidoDetalle','U') IS NULL
BEGIN
    CREATE TABLE dbo.PedidoDetalle (
        idPedidoDetalle INT IDENTITY(1,1) PRIMARY KEY,
        idPedido INT NOT NULL,
        idPizza INT NOT NULL,
        cantidad INT NOT NULL,
        precio_unitario DECIMAL(18,2) NOT NULL,
        subtotal DECIMAL(18,2) NOT NULL,
        CONSTRAINT FK_PedidoDetalle_Pedido FOREIGN KEY (idPedido) REFERENCES dbo.Pedido(idPedido) ON DELETE CASCADE,
        CONSTRAINT FK_PedidoDetalle_Pizza FOREIGN KEY (idPizza) REFERENCES dbo.Pizza(idPizza)
    );
END;

COMMIT TRANSACTION;

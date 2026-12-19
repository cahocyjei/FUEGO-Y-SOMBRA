SET XACT_ABORT ON;
BEGIN TRANSACTION;

IF OBJECT_ID('dbo.PasswordResetToken', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.PasswordResetToken (
        idPasswordResetToken INT IDENTITY(1,1) PRIMARY KEY,
        idUsuario INT NOT NULL,
        token_hash CHAR(64) NOT NULL UNIQUE,
        expires_at DATETIMEOFFSET NOT NULL,
        used_at DATETIMEOFFSET NULL,
        created_at DATETIMEOFFSET NOT NULL CONSTRAINT DF_PasswordResetToken_created_at DEFAULT SYSDATETIMEOFFSET(),
        CONSTRAINT FK_PasswordResetToken_Usuario
            FOREIGN KEY (idUsuario) REFERENCES dbo.Usuario(idUsuario) ON DELETE CASCADE
    );
    CREATE INDEX IX_PasswordResetToken_usuario ON dbo.PasswordResetToken(idUsuario);
END;

COMMIT TRANSACTION;

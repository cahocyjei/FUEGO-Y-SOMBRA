from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DatosUsuario(APIModel):
    nombre: str = Field(min_length=1, max_length=150)
    documento: str = Field(min_length=1, max_length=50)
    telefono: str = Field(min_length=1, max_length=30)
    fecha_nacimiento: date
    direccion: str = Field(min_length=1, max_length=250)
    pais: str = Field(min_length=1, max_length=100)
    ciudad: str = Field(min_length=1, max_length=100)
    departamento: str = Field(min_length=1, max_length=100)


class UserCreate(APIModel):
    nombre_usuario: str = Field(min_length=3, max_length=50)
    email: str = Field(
        min_length=6,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    password: str = Field(min_length=8, max_length=128)
    datos_usuario: DatosUsuario | None = None


class UserLogin(APIModel):
    nombre_usuario: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)


class UserRead(APIModel):
    idUsuario: int
    nombre_usuario: str
    email: str
    role: Literal["customer", "staff", "delivery", "admin"] = "customer"
    permissions: list[str] = Field(default_factory=list)
    datos_usuario: DatosUsuario | None = None
    access_token: str | None = None
    refresh_token: str | None = None


class AdminCreate(APIModel):
    nombre_usuario: str = Field(min_length=3, max_length=50)
    email: str = Field(
        min_length=6,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    password: str = Field(min_length=8, max_length=128)


class SuperAdminPasswordUpdate(APIModel):
    password: str = Field(min_length=8, max_length=128)


class RefreshTokenRequest(APIModel):
    refresh_token: str = Field(min_length=20)


class PasswordRecoveryRequest(APIModel):
    email: str = Field(
        min_length=6,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )


class PasswordResetRequest(APIModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class UserRoleUpdate(APIModel):
    role: Literal["customer", "staff", "delivery", "admin"]


class ProductoCreate(APIModel):
    nombre: str
    marca: str
    empaque: str
    unixEmpaque: int
    pesoGr: int


class ProductoRead(ProductoCreate):
    idProducto: int


class PastaBaseFields(APIModel):
    tomate: int = Field(gt=0)
    aceite: int = Field(gt=0)
    azucar: int = Field(gt=0)
    sal: int = Field(gt=0)
    oregano: int = Field(gt=0)
    ajo: int = Field(gt=0)
    estado: Literal[True] = True


class PastaBaseCreate(PastaBaseFields):
    cantidad_tomate: int = Field(ge=0)
    cantidad_aceite: int = Field(ge=0)
    cantidad_azucar: int = Field(ge=0)
    cantidad_sal: int = Field(ge=0)
    cantidad_oregano: int = Field(ge=0)
    cantidad_ajo: int = Field(ge=0)


class PastaBaseRead(PastaBaseFields):
    idPastaBase: int
    cantidad_tomate: int = Field(ge=0)
    cantidad_aceite: int = Field(ge=0)
    cantidad_azucar: int = Field(ge=0)
    cantidad_sal: int = Field(ge=0)
    cantidad_oregano: int = Field(ge=0)
    cantidad_ajo: int = Field(ge=0)
    peso_total: int = Field(ge=0)
    precio_total: float = Field(ge=0)


class PastaBaseUpdate(PastaBaseFields):
    cantidad_tomate: int | None = Field(default=None, ge=0)
    cantidad_aceite: int | None = Field(default=None, ge=0)
    cantidad_azucar: int | None = Field(default=None, ge=0)
    cantidad_sal: int | None = Field(default=None, ge=0)
    cantidad_oregano: int | None = Field(default=None, ge=0)
    cantidad_ajo: int | None = Field(default=None, ge=0)


class PastaBaseCreated(PastaBaseRead):
    peso_total: int
    precio_total: float


class PrecioCreate(APIModel):
    fecha: date
    idProducto: int
    precioUnid: float
    precioGr: float
    estado: bool


class PrecioRead(PrecioCreate):
    idPrecio: int


class EntradaCreate(APIModel):
    fecha: date
    idProducto: int
    entrada: float
    empaque: str


class EntradaRead(EntradaCreate):
    idEntradaP: int


class SalidaCreate(APIModel):
    fecha: date
    idProducto: int
    salida: float
    empaque: str


class SalidaRead(SalidaCreate):
    idSalidaP: int


class InventarioCreate(APIModel):
    fecha: date
    idProducto: int
    stock: float


class InventarioRead(InventarioCreate):
    idInventario: int


class NombrePizzaCreate(APIModel):
    nombre: str


class NombrePizzaRead(NombrePizzaCreate):
    idNombreP: int


class TamanoCreate(APIModel):
    tamano: str
    porciones: int


class TamanoRead(TamanoCreate):
    idTamano: int


class CostoPizzaCreate(APIModel):
    idNombreP: int
    idTamano: int
    idProducto: int
    cantidad_gramos: float
    idGramaje: int
    total: float


class CostoPizzaRead(CostoPizzaCreate):
    idCostoPizza: int


class PizzaCreate(APIModel):
    idNombreP: int
    idTamano: int
    idProducto: int
    cantidad_gramos: float
    idGramaje: int
    total: float
    porcentajeVentCosto: float
    precioVenta: float


class PizzaRead(PizzaCreate):
    idPizza: int


class PizzaCalculation(APIModel):
    idPizza: int | None = None
    idNombreP: int
    idTamano: int
    idProducto: int
    cantidad_gramos: float
    idGramaje: int
    porcentajeVentCosto: float


class StockRecalculation(APIModel):
    fecha: date
    idInventario: int | None = None


class PedidoItem(APIModel):
    idPizza: int = Field(gt=0)
    cantidad: int = Field(gt=0)


class PedidoCreate(APIModel):
    items: list[PedidoItem] = Field(min_length=1)


class PedidoEstadoUpdate(APIModel):
    estado: Literal["pendiente", "preparando", "listo", "en_camino", "entregado", "cancelado"]

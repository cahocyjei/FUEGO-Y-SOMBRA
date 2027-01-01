from datetime import date

from app.schemas.base import APIModel


class ProductoCreate(APIModel):
    nombre: str
    marca: str
    empaque: str
    unixEmpaque: int
    pesoGr: int


class ProductoRead(ProductoCreate):
    idProducto: int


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


class StockRecalculation(APIModel):
    fecha: date
    idInventario: int | None = None

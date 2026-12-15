from datetime import date

from pydantic import BaseModel, ConfigDict


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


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

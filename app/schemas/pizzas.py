from app.schemas.base import APIModel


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

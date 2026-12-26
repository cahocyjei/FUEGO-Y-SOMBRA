from app.repositories.base import Resource


PRODUCTOS = Resource(
    "Producto",
    "idProducto",
    ("nombre", "marca", "empaque", "unixEmpaque", "pesoGr"),
)
PASTA_BASE = Resource(
    "PastaBase",
    "idPastaBase",
    (
        "tomate",
        "aceite",
        "azucar",
        "sal",
        "oregano",
        "ajo",
        "estado",
        "cantidad_tomate",
        "cantidad_aceite",
        "cantidad_azucar",
        "cantidad_sal",
        "cantidad_oregano",
        "cantidad_ajo",
        "peso_total",
        "precio_total",
    ),
)
PRECIOS = Resource(
    "Precio",
    "idPrecio",
    ("fecha", "idProducto", "precioUnid", "precioGr", "estado"),
)
ENTRADAS = Resource(
    "EntradaP",
    "idEntradaP",
    ("fecha", "idProducto", "entrada", "empaque"),
)
SALIDAS = Resource(
    "SalidaP",
    "idSalidaP",
    ("fecha", "idProducto", "salida", "empaque"),
)
INVENTARIO = Resource(
    "Inventario",
    "idInventario",
    ("fecha", "idProducto", "stock"),
)
NOMBRES_PIZZA = Resource("NombrePizza", "idNombreP", ("nombre",))
TAMANOS = Resource("Tamano", "idTamano", ("tamano", "porciones"))
COSTOS_PIZZA = Resource(
    "CostoPizza",
    "idCostoPizza",
    (
        "idNombreP",
        "idTamano",
        "idProducto",
        "cantidad_gramos",
        "idGramaje",
        "total",
    ),
)
PIZZAS = Resource(
    "Pizza",
    "idPizza",
    (
        "idNombreP",
        "idTamano",
        "idProducto",
        "cantidad_gramos",
        "idGramaje",
        "total",
        "porcentajeVentCosto",
        "precioVenta",
    ),
)

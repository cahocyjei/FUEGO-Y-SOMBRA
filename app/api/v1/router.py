from fastapi import APIRouter

from app.api.v1.endpoints.crud import CrudDefinition, build_crud_router
from app.api.v1.endpoints.costos_pizza import router as pizza_costs_router
from app.api.v1.endpoints.inventario import router as inventory_router
from app.api.v1.endpoints.pizzas import router as pizza_pricing_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints.pedidos import router as pedidos_router
from app.api.v1.endpoints.password_recovery import router as password_recovery_router
from app.repositories.resources import (
    COSTOS_PIZZA,
    ENTRADAS,
    INVENTARIO,
    NOMBRES_PIZZA,
    PASTA_BASE,
    PIZZAS,
    PRECIOS,
    PRODUCTOS,
    SALIDAS,
    TAMANOS,
)
from app.schemas.resources import (
    CostoPizzaCreate,
    CostoPizzaRead,
    EntradaCreate,
    EntradaRead,
    InventarioCreate,
    InventarioRead,
    NombrePizzaCreate,
    NombrePizzaRead,
    PastaBaseCreate,
    PastaBaseCreated,
    PastaBaseFields,
    PastaBaseRead,
    PastaBaseUpdate,
    PizzaCreate,
    PizzaRead,
    PrecioCreate,
    PrecioRead,
    ProductoCreate,
    ProductoRead,
    SalidaCreate,
    SalidaRead,
    TamanoCreate,
    TamanoRead,
)
from app.services.pasta_base import (
    create_pasta_base_record,
    update_pasta_base_record,
)


router = APIRouter()

router.include_router(users_router)
router.include_router(password_recovery_router)
router.include_router(pedidos_router)
router.include_router(pizza_pricing_router)
router.include_router(pizza_costs_router)

definitions = (
    CrudDefinition("productos", "Productos", PRODUCTOS, ProductoCreate, ProductoRead),
    CrudDefinition(
        "pasta-base",
        "Pasta base",
        PASTA_BASE,
        PastaBaseCreate,
        PastaBaseRead,
        create_handler=create_pasta_base_record,
        create_response_schema=PastaBaseCreated,
        update_schema=PastaBaseUpdate,
        update_handler=update_pasta_base_record,
    ),
    CrudDefinition("precios", "Precios", PRECIOS, PrecioCreate, PrecioRead),
    CrudDefinition("entradas", "Entradas", ENTRADAS, EntradaCreate, EntradaRead),
    CrudDefinition("salidas", "Salidas", SALIDAS, SalidaCreate, SalidaRead),
    CrudDefinition(
        "inventario", "Inventario", INVENTARIO, InventarioCreate, InventarioRead
    ),
    CrudDefinition(
        "nombres-pizza",
        "Nombres de pizza",
        NOMBRES_PIZZA,
        NombrePizzaCreate,
        NombrePizzaRead,
    ),
    CrudDefinition("tamanos", "Tamanos", TAMANOS, TamanoCreate, TamanoRead),
    CrudDefinition(
        "costos-pizza",
        "Costos de pizza",
        COSTOS_PIZZA,
        CostoPizzaCreate,
        CostoPizzaRead,
    ),
    CrudDefinition("pizzas", "Pizzas", PIZZAS, PizzaCreate, PizzaRead),
)

for definition in definitions:
    router.include_router(build_crud_router(definition))

router.include_router(inventory_router)

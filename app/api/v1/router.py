from typing import Any

import psycopg
from fastapi import APIRouter, Depends, status

from app.api.v1.endpoints.crud import (
    CrudDefinition,
    EndpointDefinition,
    build_crud_router,
    register_endpoints,
)
from app.core.security import AuthenticatedUser
from app.db.dependencies import authenticate, get_db, require_permission
from app.repositories.resources import (
    COSTOS_PIZZA,
    ENTRADAS,
    INVENTARIO,
    MASA_BASE,
    NOMBRES_PIZZA,
    PASTA_BASE,
    PIZZAS,
    PRECIOS,
    PRODUCTOS,
    SALIDAS,
    TAMANOS,
)
from app.schemas.inventory import (
    EntradaCreate,
    EntradaRead,
    InventarioCreate,
    InventarioRead,
    PrecioCreate,
    PrecioRead,
    ProductoCreate,
    ProductoRead,
    SalidaCreate,
    SalidaRead,
    StockRecalculation,
)
from app.schemas.masa_base import (
    MasaBaseCreate,
    MasaBaseCreated,
    MasaBaseRead,
    MasaBaseUpdate,
)
from app.schemas.pasta_base import (
    PastaBaseCreate,
    PastaBaseCreated,
    PastaBaseRead,
    PastaBaseUpdate,
)
from app.schemas.pizzas import (
    CostoPizzaCreate,
    CostoPizzaRead,
    NombrePizzaCreate,
    NombrePizzaRead,
    PizzaCalculation,
    PizzaCreate,
    PizzaRead,
    TamanoCreate,
    TamanoRead,
)
from app.schemas.orders import PedidoCreate, PedidoEstadoUpdate
from app.schemas.password_recovery import (
    PasswordRecoveryRequest,
    PasswordResetRequest,
)
from app.schemas.users import (
    AdminCreate,
    DatosUsuario,
    RefreshTokenRequest,
    SuperAdminPasswordUpdate,
    UserCreate,
    UserLogin,
    UserRead,
    UserRoleUpdate,
)
from app.services.inventory import InventoryService
from app.services.masa_base import (
    create_masa_base_record,
    update_masa_base_record,
)
from app.services.orders import OrderService
from app.services.password_recovery import PasswordRecoveryService
from app.services.pasta_base import create_pasta_base_record, update_pasta_base_record
from app.services.pizza_costs import PizzaCostService
from app.services.pizza_pricing import PizzaPricingService
from app.services.users import UserService


router = APIRouter()


def register_user(
    payload: UserCreate,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    return UserService(connection).register(payload)


def login_user(
    payload: UserLogin,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    return UserService(connection).login(payload)


def refresh_user_token(
    payload: RefreshTokenRequest,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, str]:
    return UserService(connection).refresh(payload.refresh_token)


def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("GESTIONAR_USUARIOS"),
) -> dict[str, Any]:
    return UserService(connection).update_role(user_id, payload)


def update_user_data(
    user_id: int,
    payload: DatosUsuario,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = Depends(authenticate),
) -> dict[str, Any]:
    return UserService(connection).update_profile(user_id, payload, principal)


def create_admin(
    payload: AdminCreate,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("GESTIONAR_USUARIOS"),
) -> dict[str, Any]:
    return UserService(connection).create_admin(payload)


def update_superadmin_password(
    payload: SuperAdminPasswordUpdate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    return UserService(connection).update_admin_password(payload, principal)


def create_order(
    payload: PedidoCreate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("CREAR_PEDIDO"),
) -> dict[str, Any]:
    return OrderService(connection).create(principal.idUsuario, payload)


def list_orders(
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("VER_PEDIDOS"),
) -> list[dict[str, Any]]:
    return OrderService(connection).list_for_user(
        role=principal.role,
        user_id=principal.idUsuario,
    )


def get_order(
    order_id: int,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("VER_PEDIDOS"),
) -> dict[str, Any]:
    return OrderService(connection).get_for_user(
        order_id,
        role=principal.role,
        user_id=principal.idUsuario,
    )


def update_order_state(
    order_id: int,
    payload: PedidoEstadoUpdate,
    connection: psycopg.Connection = Depends(get_db),
    principal: AuthenticatedUser = require_permission("ACTUALIZAR_ESTADO"),
) -> dict[str, Any]:
    return OrderService(connection).update_state(
        order_id,
        role=principal.role,
        new_state=payload.estado,
    )


def request_password_recovery(
    payload: PasswordRecoveryRequest,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, Any]:
    return PasswordRecoveryService(connection).request(payload.email)


def reset_password(
    payload: PasswordResetRequest,
    connection: psycopg.Connection = Depends(get_db),
) -> dict[str, str]:
    return PasswordRecoveryService(connection).reset(
        payload.token,
        payload.new_password,
    )


def recalculate_stock(
    product_id: int,
    data: StockRecalculation,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    return InventoryService(connection).recalculate_stock(
        product_id, data.fecha, data.idInventario
    )


def calculate_pizza_price(
    data: PizzaCalculation,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("ACTUALIZAR"),
) -> dict[str, Any]:
    return PizzaPricingService(connection).calculate(data)


def get_cost_ingredients(
    cost_id: int,
    connection: psycopg.Connection = Depends(get_db),
    _principal: AuthenticatedUser = require_permission("LEER"),
) -> dict[str, Any]:
    return PizzaCostService(connection).get_ingredients(cost_id)


action_definitions = (
    EndpointDefinition(
        "/usuarios/registro",
        ("POST",),
        register_user,
        ("Usuarios",),
        response_model=UserRead,
        status_code=status.HTTP_201_CREATED,
    ),
    EndpointDefinition(
        "/usuarios/login", ("POST",), login_user, ("Usuarios",), response_model=UserRead
    ),
    EndpointDefinition("/usuarios/refresh", ("POST",), refresh_user_token, ("Usuarios",)),
    EndpointDefinition(
        "/usuarios/{user_id}/role",
        ("PATCH",),
        update_user_role,
        ("Usuarios",),
        response_model=UserRead,
    ),
    EndpointDefinition("/usuarios/{user_id}/datos", ("PATCH",), update_user_data, ("Usuarios",)),
    EndpointDefinition(
        "/usuarios/admin",
        ("POST",),
        create_admin,
        ("Usuarios",),
        response_model=UserRead,
        status_code=status.HTTP_201_CREATED,
    ),
    EndpointDefinition(
        "/usuarios/super-admin/password",
        ("PUT",),
        update_superadmin_password,
        ("Usuarios",),
        response_model=UserRead,
    ),
    EndpointDefinition(
        "/pedidos/",
        ("POST",),
        create_order,
        ("Pedidos",),
        status_code=status.HTTP_201_CREATED,
    ),
    EndpointDefinition("/pedidos/", ("GET",), list_orders, ("Pedidos",)),
    EndpointDefinition("/pedidos/{order_id}", ("GET",), get_order, ("Pedidos",)),
    EndpointDefinition(
        "/pedidos/{order_id}/estado",
        ("PATCH",),
        update_order_state,
        ("Pedidos",),
    ),
    EndpointDefinition(
        "/usuarios/recuperar-password",
        ("POST",),
        request_password_recovery,
        ("Recuperacion de contraseña",),
    ),
    EndpointDefinition(
        "/usuarios/password-recovery/request",
        ("POST",),
        request_password_recovery,
        ("Recuperacion de contraseña",),
        name="request_password_recovery_legacy",
    ),
    EndpointDefinition(
        "/usuarios/restablecer-password",
        ("POST",),
        reset_password,
        ("Recuperacion de contraseña",),
    ),
    EndpointDefinition(
        "/usuarios/password-recovery/confirm",
        ("POST",),
        reset_password,
        ("Recuperacion de contraseña",),
        name="reset_password_legacy",
    ),
    EndpointDefinition(
        "/inventario/stock/{product_id}/recalcular",
        ("POST",),
        recalculate_stock,
        ("Inventario",),
        response_model=InventarioRead,
    ),
    EndpointDefinition(
        "/pizzas/calcular",
        ("POST",),
        calculate_pizza_price,
        ("Pizzas",),
        response_model=PizzaRead,
    ),
    EndpointDefinition(
        "/costos-pizza/{cost_id}/ingredientes",
        ("GET",),
        get_cost_ingredients,
        ("Costos de pizza",),
    ),
)

register_endpoints(router, action_definitions)

definitions = (
    CrudDefinition(
        "productos",
        "Productos",
        PRODUCTOS,
        ProductoCreate,
        ProductoRead,
        public_read=True,
    ),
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
    CrudDefinition(
        "masa-base",
        "Masa base",
        MASA_BASE,
        MasaBaseCreate,
        MasaBaseRead,
        create_handler=create_masa_base_record,
        create_response_schema=MasaBaseCreated,
        update_schema=MasaBaseUpdate,
        update_handler=update_masa_base_record,
    ),
    CrudDefinition(
        "precios",
        "Precios",
        PRECIOS,
        PrecioCreate,
        PrecioRead,
        public_read=True,
    ),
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
        public_read=True,
    ),
    CrudDefinition(
        "tamanos",
        "Tamanos",
        TAMANOS,
        TamanoCreate,
        TamanoRead,
        public_read=True,
    ),
    CrudDefinition(
        "costos-pizza",
        "Costos de pizza",
        COSTOS_PIZZA,
        CostoPizzaCreate,
        CostoPizzaRead,
    ),
    CrudDefinition(
        "pizzas",
        "Pizzas",
        PIZZAS,
        PizzaCreate,
        PizzaRead,
        public_read=True,
    ),
)

for definition in definitions:
    router.include_router(build_crud_router(definition))

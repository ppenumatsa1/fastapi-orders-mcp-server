"""HTTP routes for order resources (API v1)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.schemas.orders import (
    OrderCreate,
    OrderListResponse,
    OrderRead,
    OrderUpdate,
)
from app.core.database import get_db
from app.core.logging.logger import get_logger
from app.core.security.dependencies import require_roles
from app.modules.orders.mapper import (
    to_api_list_response,
    to_api_read,
    to_module_create,
    to_module_update,
)
from app.modules.orders.service import OrderService

ORDER_READ_ROLE = "Orders.Read"
ORDER_WRITE_ROLE = "Orders.Write"

router = APIRouter()
logger = get_logger(__name__)


def get_order_service(db: Annotated[AsyncSession, Depends(get_db)]) -> OrderService:
    return OrderService(db)


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]


@router.get(
    "/",
    response_model=OrderListResponse,
    dependencies=[Depends(require_roles(ORDER_READ_ROLE))],
)
async def list_orders(
    service: OrderServiceDep,
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    logger.info(
        "List orders request",
        extra={"path": request.url.path, "limit": limit, "offset": offset},
    )
    orders = await service.list_orders(limit=limit, offset=offset)
    return to_api_list_response(orders)


@router.get(
    "/by-number/{order_number}",
    response_model=OrderRead,
    dependencies=[Depends(require_roles(ORDER_READ_ROLE))],
)
async def get_order_by_number(
    order_number: str,
    service: OrderServiceDep,
    request: Request,
):
    logger.info(
        "Get order by number request",
        extra={"order_number": order_number, "path": request.url.path},
    )
    order = await service.get_order_by_number(order_number)
    return to_api_read(order)


@router.post(
    "/",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(ORDER_WRITE_ROLE))],
)
async def create_order(
    payload: OrderCreate, service: OrderServiceDep, request: Request
):
    logger.info("Create order request", extra={"path": request.url.path})
    order = await service.create_order(to_module_create(payload))
    return to_api_read(order)


@router.put(
    "/{order_id}",
    response_model=OrderRead,
    dependencies=[Depends(require_roles(ORDER_WRITE_ROLE))],
)
async def update_order(
    order_id: int,
    payload: OrderUpdate,
    service: OrderServiceDep,
    request: Request,
):
    logger.info(
        "Update order request",
        extra={"order_id": order_id, "path": request.url.path},
    )
    order = await service.update_order(order_id, to_module_update(payload))
    return to_api_read(order)


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(ORDER_WRITE_ROLE))],
)
async def delete_order(order_id: int, service: OrderServiceDep, request: Request):
    logger.info(
        "Delete order request",
        extra={"order_id": order_id, "path": request.url.path},
    )
    await service.delete_order(order_id)
    return None

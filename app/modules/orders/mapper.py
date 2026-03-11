"""Mapping helpers between internal order models and API v1 contracts."""

from app.api.v1.schemas.orders import OrderCreate as ApiOrderCreate
from app.api.v1.schemas.orders import OrderListResponse as ApiOrderListResponse
from app.api.v1.schemas.orders import OrderRead as ApiOrderRead
from app.api.v1.schemas.orders import OrderUpdate as ApiOrderUpdate
from app.modules.orders.schemas import OrderCreate as ModuleOrderCreate
from app.modules.orders.schemas import OrderRead as ModuleOrderRead
from app.modules.orders.schemas import OrderUpdate as ModuleOrderUpdate


def to_module_create(payload: ApiOrderCreate) -> ModuleOrderCreate:
    return ModuleOrderCreate(**payload.model_dump())


def to_module_update(payload: ApiOrderUpdate) -> ModuleOrderUpdate:
    return ModuleOrderUpdate(**payload.model_dump(exclude_unset=True))


def to_api_read(order: ModuleOrderRead) -> ApiOrderRead:
    return ApiOrderRead.model_validate(order.model_dump())


def to_api_list_response(data: dict) -> ApiOrderListResponse:
    items = [to_api_read(item) for item in data["items"]]
    return ApiOrderListResponse(
        items=items,
        total=data["total"],
        limit=data["limit"],
        offset=data["offset"],
    )

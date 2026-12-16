from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.api.deps import CurrentUser, DbSession
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate
from app.services.item import ItemService


router = APIRouter(prefix="/items", tags=["items"])


def get_item_service(db: DbSession) -> ItemService:
    return ItemService(ItemRepository(db))


ItemServiceDependency = Annotated[ItemService, Depends(get_item_service)]


@router.get("", response_model=list[ItemRead], status_code=200)
def list_items(
    service: ItemServiceDependency,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
) -> list[Item]:
    return service.list_items(
        skip=skip,
        limit=limit,
        q=q,
        disponible=disponible,
    )


@router.get("/{item_id}", response_model=ItemRead, status_code=200)
def get_item(
    service: ItemServiceDependency,
    item_id: int = Path(ge=1),
) -> Item:
    return service.get(item_id)


@router.post("", response_model=ItemRead, status_code=201)
def create_item(
    payload: ItemCreate,
    service: ItemServiceDependency,
    current_user: CurrentUser,
) -> Item:
    return service.create(
        owner_id=current_user.id,
        titre=payload.titre,
        description=payload.description,
        tarif_jour=payload.tarif_jour,
        disponible=payload.disponible,
    )


@router.put(
    "/{item_id}",
    response_model=ItemRead,
    status_code=200,
)
def put_item(
    payload: ItemCreate,
    service: ItemServiceDependency,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
) -> Item:
    data = payload.model_dump()
    return service.replace(
        item_id,
        data,
        current_user_id=current_user.id,
    )


@router.patch("/{item_id}", response_model=ItemRead, status_code=200)
def patch_item(
    payload: ItemUpdate,
    service: ItemServiceDependency,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
) -> Item:
    data = payload.model_dump(exclude_unset=True)
    return service.patch(
        item_id,
        data,
        current_user_id=current_user.id,
    )


@router.delete(
    "/{item_id}",
    status_code=204,
    response_class=Response,
)
def delete_item(
    service: ItemServiceDependency,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
) -> Response:
    service.delete(item_id, current_user_id=current_user.id)
    return Response(status_code=204)
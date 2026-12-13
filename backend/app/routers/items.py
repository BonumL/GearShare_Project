from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.api.deps import DbSession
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
    item_id: int = Path(ge=1),
    service: ItemServiceDependency = None,
) -> Item:
    return service.get(item_id)


@router.post("", response_model=ItemRead, status_code=201)
def create_item(
    payload: ItemCreate,
    service: ItemServiceDependency,
) -> Item:
    return service.create(
        owner_id=payload.owner_id,
        titre=payload.titre,
        description=payload.description,
        tarif_jour=payload.tarif_jour,
        disponible=payload.disponible,
    )


@router.put("/{item_id}", response_model=ItemRead, status_code=200)
def put_item(
    payload: ItemCreate,
    item_id: int = Path(ge=1),
    service: ItemServiceDependency = None,
) -> Item:
    data = payload.model_dump(exclude={"owner_id"})
    return service.replace(item_id, data)


@router.patch("/{item_id}", response_model=ItemRead, status_code=200)
def patch_item(
    payload: ItemUpdate,
    item_id: int = Path(ge=1),
    service: ItemServiceDependency = None,
) -> Item:
    data = payload.model_dump(exclude_unset=True)
    return service.patch(item_id, data)


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    item_id: int = Path(ge=1),
    service: ItemServiceDependency = None,
) -> Response:
    service.delete(item_id)
    return Response(status_code=204)
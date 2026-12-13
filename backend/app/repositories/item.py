from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item
from app.models.user import User


class ItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        stmt = select(Item).where(Item.id == item_id).options(selectinload(Item.owner))
        return self.db.scalar(stmt)

    def owner_exists(self, owner_id: int) -> bool:
        stmt = select(User.id).where(User.id == owner_id)
        return self.db.scalar(stmt) is not None

    def list_items(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[Item]:
        stmt = select(Item).options(selectinload(Item.owner))
        if q:
            stmt = stmt.where(Item.titre.ilike(f"%{q}%"))
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        stmt = stmt.order_by(Item.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def add(
        self,
        *,
        owner_id: int,
        titre: str,
        description: str | None,
        tarif_jour: Decimal,
        disponible: bool,
    ) -> Item:
        item = Item(
            owner_id=owner_id,
            titre=titre,
            description=description,
            tarif_jour=tarif_jour,
            disponible=disponible,
        )
        self.db.add(item)
        self.db.flush()
        self.db.refresh(item)
        return item

    def update(self, item: Item, data: dict[str, object]) -> Item:
        for field, value in data.items():
            setattr(item, field, value)
        self.db.flush()
        self.db.refresh(item)
        return item

    def delete(self, item: Item) -> None:
        self.db.delete(item)
        self.db.flush()

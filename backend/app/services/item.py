from decimal import Decimal

from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.item import Item
from app.repositories.item import ItemRepository


class ItemService:
    def __init__(self, repository: ItemRepository) -> None:
        self.repository = repository

    def get(self, item_id: int) -> Item:
        item = self.repository.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def list_items(
        self,
        *,
        skip: int,
        limit: int,
        q: str | None,
        disponible: bool | None,
    ) -> list[Item]:
        return self.repository.list_items(
            skip=skip,
            limit=limit,
            q=q,
            disponible=disponible,
        )

    def create(
        self,
        *,
        owner_id: int,
        titre: str,
        description: str | None,
        tarif_jour: Decimal,
        disponible: bool,
    ) -> Item:
        if not self.repository.owner_exists(owner_id):
            raise RessourceIntrouvable(f"Utilisateur {owner_id} introuvable")
        return self.repository.add(
            owner_id=owner_id,
            titre=titre,
            description=description,
            tarif_jour=tarif_jour,
            disponible=disponible,
        )

    def replace(
        self,
        item_id: int,
        data: dict[str, object],
        *,
        current_user_id: int,
    ) -> Item:
        item = self.get(item_id)
        self._require_owner(item, current_user_id)
        return self.repository.update(item, data)

    def patch(
        self,
        item_id: int,
        data: dict[str, object],
        *,
        current_user_id: int,
    ) -> Item:
        item = self.get(item_id)
        self._require_owner(item, current_user_id)
        return self.repository.update(item, data)

    def delete(self, item_id: int, *, current_user_id: int) -> None:
        item = self.get(item_id)
        self._require_owner(item, current_user_id)
        self.repository.delete(item)

    @staticmethod
    def _require_owner(item: Item, current_user_id: int) -> None:
        if item.owner_id != current_user_id:
            raise AccesRefuse("Seul le propriétaire peut modifier ou supprimer cet item")

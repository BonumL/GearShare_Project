from datetime import date

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository


class ReservationService:
    def __init__(
        self,
        reservations: ReservationRepository,
        items: ItemRepository,
    ) -> None:
        self.reservations = reservations
        self.items = items

    def create(
        self,
        *,
        item_id: int,
        borrower_id: int,
        debut: date,
        fin: date,
    ) -> Reservation:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if not item.disponible:
            raise ConflitMetier("Cet item n'est pas disponible")
        if self.reservations.find_chevauchements(item_id, debut, fin):
            raise ConflitMetier("Ce créneau est déjà réservé")

        return self.reservations.add(
            Reservation(
                item_id=item_id,
                borrower_id=borrower_id,
                date_debut=debut,
                date_fin=fin,
                statut="active",
            )
        )

    def list_reservations(
        self,
        *,
        item_id: int | None,
        limit: int,
    ) -> list[Reservation]:
        return self.reservations.list_reservations(item_id=item_id, limit=limit)

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(
                f"Réservation {reservation_id} introuvable"
            )
        return reservation

    def cancel(
        self,
        reservation_id: int,
        *,
        current_user_id: int,
    ) -> Reservation:
        reservation = self.get(reservation_id)
        item = self.items.get(reservation.item_id)
        if item is None:
            raise RessourceIntrouvable(
                f"Item {reservation.item_id} introuvable"
            )
        if current_user_id not in (reservation.borrower_id, item.owner_id):
            raise AccesRefuse(
                "Seul l'emprunteur ou le propriétaire peut annuler cette réservation"
            )
        if reservation.statut != "active":
            raise ConflitMetier(
                f"Réservation {reservation_id} déjà annulée ou terminée"
            )
        reservation.statut = "annulee"
        return self.reservations.update(reservation)

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CurrentUser, DbSession, get_current_user
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import (
    ReservationCreate,
    ReservationRead,
    ReservationUpdate,
)
from app.services.reservation import ReservationService


router = APIRouter(prefix="/reservations", tags=["reservations"])


def get_reservation_service(db: DbSession) -> ReservationService:
    return ReservationService(
        ReservationRepository(db),
        ItemRepository(db),
    )


ReservationServiceDependency = Annotated[
    ReservationService,
    Depends(get_reservation_service),
]


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(
    payload: ReservationCreate,
    service: ReservationServiceDependency,
    current_user: CurrentUser,
) -> Reservation:
    return service.create(
        item_id=payload.item_id,
        borrower_id=current_user.id,
        debut=payload.date_debut,
        fin=payload.date_fin,
    )


@router.get(
    "",
    response_model=list[ReservationRead],
    status_code=200,
    dependencies=[Depends(get_current_user)],
)
def list_reservations(
    service: ReservationServiceDependency,
    item_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Reservation]:
    return service.list_reservations(item_id=item_id, limit=limit)


@router.get(
    "/{reservation_id}",
    response_model=ReservationRead,
    status_code=200,
    dependencies=[Depends(get_current_user)],
)
def get_reservation(
    service: ReservationServiceDependency,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    return service.get(reservation_id)


@router.patch(
    "/{reservation_id}",
    response_model=ReservationRead,
    status_code=200,
)
def patch_reservation(
    payload: ReservationUpdate,
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    if payload.statut != "annulee":
        raise ValueError("Seul le statut annulee est accepté")
    return service.cancel(
        reservation_id,
        current_user_id=current_user.id,
    )


@router.post(
    "/{reservation_id}/annuler",
    response_model=ReservationRead,
    status_code=200,
)
def cancel_reservation(
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    return service.cancel(
        reservation_id,
        current_user_id=current_user.id,
    )

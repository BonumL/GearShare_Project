from datetime import date

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.items import render_item_detail

router = APIRouter()


@router.post("/items/{item_id}/reservations")
def create_reservation_page(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: date = Form(...),
    date_fin: date = Form(...),
) -> Response:
    try:
        api_client.create_reservation(
            item_id,
            date_debut,
            date_fin,
            token=token,
        )
    except ApiError as exc:
        if exc.status_code not in (422, 409, 404):
            raise
        return render_item_detail(
            request,
            item_id,
            token=token,
            errors=exc.messages(),
            date_debut=date_debut.isoformat(),
            date_fin=date_fin.isoformat(),
            status_code=exc.status_code,
        )

    return RedirectResponse(
        url=f"/items/{item_id}?message=reservation-created",
        status_code=303,
    )


@router.post("/reservations/{reservation_id}")
def cancel_reservation_page(
    token: Token,
    reservation_id: int,
    item_id: int = Form(...),
    statut: str = Form(...),
) -> RedirectResponse:
    try:
        api_client.cancel_reservation(
            reservation_id,
            statut,
            token=token,
        )
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        return RedirectResponse(
            url=f"/items/{item_id}?message=reservation-already-cancelled",
            status_code=303,
        )

    return RedirectResponse(
        url=f"/items/{item_id}?message=reservation-cancelled",
        status_code=303,
    )

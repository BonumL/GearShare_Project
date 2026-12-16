# app/routers/items.py
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


def render_item_detail(
    request: Request,
    item_id: int,
    *,
    token: str | None,
    errors: list[str] | None = None,
    date_debut: str = "",
    date_fin: str = "",
    message: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    item = api_client.get_item(item_id)
    reservations = api_client.list_reservations(item_id, token=token)
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {
            "item": item,
            "reservations": reservations,
            "errors": errors or [],
            "date_debut": date_debut,
            "date_fin": date_fin,
            "message": message,
        },
        status_code=status_code,
    )


@router.get("/items", response_class=HTMLResponse)
def list_items_page(request: Request) -> HTMLResponse:
    items = api_client.list_items()
    return templates.TemplateResponse(request, "items/list.html", {"items": items})


@router.get("/items/new", response_class=HTMLResponse)
def item_new_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "items/form.html",
        {
            "errors": [],
            "titre": "",
            "description": "",
            "tarif_jour": "",
            "disponible": False,
        },
    )


@router.post("/items")
def create_item_page(
    request: Request,
    token: Token,
    titre: str = Form(...),
    description: str = Form(""),
    tarif_jour: float = Form(...),
    disponible: bool = Form(default=False),
) -> Response:
    try:
        item = api_client.create_item(
            titre=titre,
            description=description or None,
            tarif_jour=tarif_jour,
            disponible=disponible,
            token=token,
        )
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {
                "errors": exc.messages(),
                "titre": titre,
                "description": description,
                "tarif_jour": tarif_jour,
                "disponible": disponible,
            },
            status_code=422,
        )

    return RedirectResponse(url=f"/items/{item['id']}", status_code=303)


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(
    request: Request,
    item_id: int,
    token: Token,
    message: str | None = None,
) -> HTMLResponse:
    return render_item_detail(request, item_id, token=token, message=message)


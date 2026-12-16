import os
from typing import Annotated, TypeAlias

from fastapi import Depends, Request

COOKIE_JETON = "access_token"
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() == "true"


def get_token(request: Request) -> str | None:
    return request.cookies.get(COOKIE_JETON)


Token: TypeAlias = Annotated[str | None, Depends(get_token)]

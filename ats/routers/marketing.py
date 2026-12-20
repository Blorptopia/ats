import typing

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..dependencies.templates import get_templates

router = APIRouter()

@router.get("/")
async def render_index(
    request: Request,
    templates: typing.Annotated[Jinja2Templates, Depends(get_templates)]
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.jinja",
        context={
            "active_href": "/"
        }
    )

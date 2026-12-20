from uuid import UUID

from fastapi import APIRouter, Request, Depends, Header
from fastapi.responses import RedirectResponse, HTMLResponse
import asyncpg
import typing

from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from ..accept import get_preferred_mimetype
from ..dependencies.database import get_db_pool
from ..dependencies.templates import get_templates

router = APIRouter()

@router.get("/companies")
async def render_companies(
    request: Request,
    pool: typing.Annotated[asyncpg.Pool, Depends(get_db_pool)],
    templates: typing.Annotated[Jinja2Templates, Depends(get_templates)]
) -> HTMLResponse:
    companies = await pool.fetch(
        """
        select
            id,
            name,
            (
                select count(*) from applications
                where
                    company_id = companies.id
            ) as application_count
        from companies
        order by id desc
        """
    )
    return templates.TemplateResponse(
        request,
        "companies/list.jinja",
        context={
            "companies": companies,
            "active_href": "/companies"
        }
    )
@router.post("/companies", response_model=None)
async def create_company(
    name: str,
    pool: typing.Annotated[asyncpg.Pool, Depends(get_db_pool)],
    templates: typing.Annotated[Jinja2Templates, Depends(get_templates)],
    accept: typing.Annotated[str, Header()] = "text/html",
) -> CreateCompanyResponse | RedirectResponse:
    result = await pool.fetchrow(
        """
        insert into companies
        (name)
        values ($1)
        returning id
        """,
        name
    )
    preferred_mimetype = get_preferred_mimetype(accept, ["text/html", "application/json"])
    if preferred_mimetype == "application/json":
        return CreateCompanyResponse(id=result["id"])
    return RedirectResponse(f"/applications?company_id={result["id"]}")

class CreateCompanyResponse(BaseModel):
    id: UUID

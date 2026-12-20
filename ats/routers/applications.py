from fastapi import APIRouter, Request, Depends, Form, Header, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
import typing
from uuid import UUID 
import asyncpg
from fastapi.templating import Jinja2Templates
import re
from datetime import date
from urllib.parse import urlsplit

from ..dependencies.templates import get_templates
from ..dependencies.database import get_db_connection
from ..accept import get_preferred_mimetype

router = APIRouter()

FINN_URL_REGEX = re.compile("https://(?:www\\.)?finn.no/job/ad/(\\d+)")
ARBEIDSPLASSEN_URL_REGEX = re.compile("https://arbeidsplassen.nav.no/stillinger/stilling/([\\w\\d\\-_]+)")

@router.get("/applications")
async def render_applications(
    request: Request,
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
    templates: typing.Annotated[Jinja2Templates, Depends(get_templates)],
    company_id: UUID | None = None,
) -> HTMLResponse:
    if company_id is None:
        applications = await db.fetch(
            """
            select
                applications.id,
                applied_at,
                finn_ad_id,
                arbeidsplassen_post_id,
                application_platform_url,
                status,
                (
                    select count(*) from interviews 
                    where
                        application_id = applications.id
                ) as interview_count,
                company_id,
                companies.name as company_name
            from applications
            left join companies on companies.id = applications.company_id
            order by applications.id desc
            """
        )
    else:
        applications = await db.fetch(
            """
            select
                applications.id,
                applied_at,
                finn_ad_id,
                arbeidsplassen_post_id,
                application_platform_url,
                status,
                (
                    select count(*) from interviews 
                    where
                        application_id = applications.id
                ) as interview_count,
                company_id,
                companies.name as company_name
            from applications
            left join companies on companies.id = applications.company_id
            where
                company_id = $1
            order by applications.id desc
            """,
            company_id
        )
    return templates.TemplateResponse(
        request,
        "applications/list.jinja",
        context={
            "active_href": "/applications",
            "applications": applications
        }
    )
@router.post("/applications/{application_id}")
async def update_application(
    application_id: UUID,
    status: typing.Annotated[typing.Literal["pending", "rejected", "offer"], Form()],
    tags: typing.Annotated[list[UUID], Form()],
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
    templates: typing.Annotated[Jinja2Templates, Depends(get_templates)],
) -> RedirectResponse:
    async with db.transaction():
        await db.execute(
            """
            update applications
            set
                status = $1
            where
                id = $2
            """,
            status,
            application_id
        )

        await db.execute(
            """
            delete from application_to_tags
                where application_id = $1
            """,
            application_id
        )

        await db.execute(
            """
            insert into application_to_tags (application_id, tag_id)
            select
                $1,
                id
            from unnest($2::uuid[]) as id
            """,
            application_id,
            tags
        )
        await db.execute("commit")
    
    return RedirectResponse(f"/applications/{application_id}", status_code=302)

async def render_create_application_page(
    request,
    finn_ad_id: int | None,
    arbeidsplassen_post_id: UUID | None,
    application_platform_url: str | None,
    db: asyncpg.Connection,
    templates: Jinja2Templates,
) -> HTMLResponse:
    applications = await db.fetch(
        """
            select
                applications.id,
                applied_at,
                companies.name as company_name
            from applications
            left join companies on companies.id = applications.company_id
        """
    )
    companies = await db.fetch(
        """
            select
                id,
                name
            from companies
        """
    )
    return templates.TemplateResponse(
        request,
        "applications/create.jinja",
        context={
            "finn_ad_id": finn_ad_id,
            "arbeidsplassen_post_id": arbeidsplassen_post_id,
            "application_platform_url": application_platform_url,
            "applications": applications,
            "companies": companies
        }
    )

@router.get("/applications/find", response_model=None)
async def find_application_by_id_or_url(
    id_or_url: str,
    request: Request,
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
    templates: typing.Annotated[Jinja2Templates, Depends(get_templates)]
) -> HTMLResponse | RedirectResponse:
    if (parsed := FINN_URL_REGEX.search(id_or_url)) is not None:
        finn_ad_id = int(parsed.group(1))
        application = await db.fetchrow(
            """
                select
                    id
                from applications
                where
                    finn_ad_id = $1
            """,
            finn_ad_id
        )
        if application is not None:
            return RedirectResponse(f"/applications/{application["id"]}")
        else:
            return await render_create_application_page(request, finn_ad_id, None, None, db, templates)
    if (parsed := ARBEIDSPLASSEN_URL_REGEX.search(id_or_url)) is not None:
        arbeidsplassen_post_id = UUID(parsed.group(1))
        application = await db.fetchrow(
            """
                select
                    id
                from applications
                where
                    arbeidsplassen_post_id = $1
            """,
            arbeidsplassen_post_id
        )
        if application is not None:
            return RedirectResponse(f"/applications/{application["id"]}")
        else:
            return await render_create_application_page(request, None, arbeidsplassen_post_id, None, db, templates)
    try:
        finn_ad_id = int(id_or_url)
    except ValueError:
        finn_ad_id = None
    if finn_ad_id is not None:
        application = await db.fetchrow(
            """
                select
                    id
                from applications
                where
                    finn_ad_id = $1
            """,
            finn_ad_id
        )
        if application is not None:
            return RedirectResponse(f"/applications/{application["id"]}")
        else:
            return await render_create_application_page(request, finn_ad_id, None, None, db, templates)
    try:
        arbeidsplassen_post_id = UUID(id_or_url)
    except ValueError:
        arbeidsplassen_post_id = None
    if arbeidsplassen_post_id is not None:
        application = await db.fetchrow(
            """
                select
                    id
                from applications
                where
                    arbeidsplassen_post_id = $1
            """,
            arbeidsplassen_post_id
        )
        if application is not None:
            return RedirectResponse(f"/applications/{application["id"]}")
        else:
            return await render_create_application_page(request, None, arbeidsplassen_post_id, None, db, templates)
    application = await db.fetchrow(
        """
            select
                id
            from applications
            where
                application_platform_url = $1
        """,
        id_or_url
    )
    if application is not None:
        return RedirectResponse(f"/applications/{application["id"]}")
    else:
        return await render_create_application_page(request, None, None, id_or_url, db, templates)
@router.get("/applications/{application_id}")
async def render_application(
    application_id: UUID,
    request: Request,
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
    templates: typing.Annotated[Jinja2Templates, Depends(get_templates)]
) -> HTMLResponse:
    application = await db.fetchrow(
        """
        select
            applications.id,
            finn_ad_id,
            arbeidsplassen_post_id,
            application_platform_url,
            status,
            companies.id as company_id,
            companies.name as company_name
        from applications
        left join companies on companies.id = applications.company_id
        where
            applications.id = $1
        """,
        application_id
    )
    if application is None:
        raise HTTPException(404, "application not found")
    application_tags = await db.fetch(
        """
        select
            id,
            name
        from application_tags
        """
    )
    chosen_application_tags = await db.fetch(
        """
        select
            tag_id as id
        from application_to_tags
        where
            application_id = $1
        """,
        application_id
    )
    chosen_application_tag_ids = [tag["id"] for tag in chosen_application_tags]
    print(application_tags)
    interviews = await db.fetch(
        """
        select
            id,
            date,
            note
        from interviews
        where
            application_id = $1
        """,
        application_id
    )
    return templates.TemplateResponse(
        request,
        "applications/view.jinja",
        context={
            "active_href": f"/applications/{application_id}",
            "application": application,
            "interviews": interviews,
            "application_tags": application_tags,
            "chosen_application_tags": chosen_application_tag_ids,
            "get_hostname": get_hostname
        }
    )
@router.post("/applications", response_model=None)
async def create_application(
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
    accept: typing.Annotated[str, Header()] = "text/html",
    company_id: typing.Annotated[UUID | None, Form()] = None,
    finn_ad_id: typing.Annotated[int | None, Form()] = None,
    application_platform_url: typing.Annotated[str | None, Form()] = None,
    arbeidsplassen_post_id: typing.Annotated[UUID | None, Form()] = None,
    recommended_after_application_id: typing.Annotated[UUID | None, Form()] = None,
) -> JSONResponse | RedirectResponse:
    application = await db.fetchrow(
        """
        insert into applications (company_id, finn_ad_id, arbeidsplassen_post_id, application_platform_url, recommended_after_application_id)
        values ($1, $2, $3, $4, $5)
        returning id
        """,
        company_id,
        finn_ad_id,
        arbeidsplassen_post_id,
        application_platform_url,
        recommended_after_application_id
    )
    preferred_mimetype = get_preferred_mimetype(accept, ["text/html", "application/json"])
    if preferred_mimetype == "application/json":
        return JSONResponse({"id": application["id"]})
    return RedirectResponse(f"/applications/{application["id"]}", status_code=302)

@router.post("/applications/{application_id}/interviews", response_model=None)
async def create_interview(
    application_id: UUID,
    date: typing.Annotated[date, Form()],
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
    accept: typing.Annotated[str, Header()] = "text/html",
) -> JSONResponse | RedirectResponse:
    interview = await db.fetchrow(
        """
        insert into interviews (application_id, date)
        values ($1, $2)
        """,
        application_id,
        date
    )
    preferred_mimetype = get_preferred_mimetype(accept, ["text/html", "application/json"])
    if preferred_mimetype == "application/json":
        return JSONResponse({"id": interview["id"]})
    return RedirectResponse(f"/applications/{application_id}", status_code=302)
@router.post("/interviews/{interview_id}/delete", response_model=None)
async def delete_interview(
    interview_id: UUID,
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
) -> JSONResponse | RedirectResponse:
    interview = await db.fetchrow(
        """
        delete from interviews
        where
            id = $1
        returning application_id
        """,
        interview_id
    )
    return RedirectResponse(f"/applications/{interview["application_id"]}", status_code=302)
@router.post("/interviews/{interview_id}/edit", response_model=None)
async def edit_interview(
    interview_id: UUID,
    note: typing.Annotated[str, Form()],
    db: typing.Annotated[asyncpg.Connection, Depends(get_db_connection)],
) -> JSONResponse | RedirectResponse:
    interview = await db.fetchrow(
        """
        update interviews
        set
            note = $1
        where
            id = $2
        returning application_id
        """,
        note,
        interview_id
    )
    return RedirectResponse(f"/applications/{interview["application_id"]}", status_code=302)
    

def get_hostname(url: str) -> str:
    split = urlsplit(url)
    return split.hostname or "unknown"

import typing
import asyncpg
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import tomllib
from .config import ConfigSchema
from .routers.marketing import router as marketing_router
from .routers.companies import router as companies_router
from .routers.applications import router as applications_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> typing.AsyncGenerator[None]:
    with open("config.toml", "rb") as f:
        raw_config = tomllib.load(f)
    config = ConfigSchema.model_validate(raw_config)
    pool = await asyncpg.create_pool(config.database_url)
    app.state["postgres_pool"] = pool
    yield



app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"))

app.include_router(marketing_router)
app.include_router(companies_router)
app.include_router(applications_router)





import typing
from fastapi import Request
import asyncpg

async def get_db_pool(request: Request) -> typing.AsyncGenerator[asyncpg.Pool]:
    raw_pool = request.app.state["postgres"]
    pool = typing.cast(asyncpg.Pool, raw_pool)
    yield pool

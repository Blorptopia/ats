import typing
from fastapi import Depends, Request
import asyncpg

async def get_db_db(request: Request) -> typing.AsyncGenerator[asyncpg.Pool]:
    raw_db = request.app.state["postgres_pool"]
    db = typing.cast(asyncpg.Pool, raw_db)
    
    yield db

async def get_db_connection(db: typing.Annotated[asyncpg.Pool, Depends(get_db_db)]) -> typing.AsyncGenerator[asyncpg.Connection]:
    async with db.acquire() as raw_connection:
        # Despite the typehint technically being wrong here; PoolConnectionProxy doesn't support type hinting and is... useless as a typehint
        connection = typing.cast(asyncpg.Connection, raw_connection)
        yield connection 

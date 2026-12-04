from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import Engine, event
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp


class QueryCounter:
    def __init__(self) -> None:
        self.count = 0

    def reset(self) -> None:
        self.count = 0

    def _on_execute(
        self,
        conn: Any,
        cursor: Any,
        statement: str,
        parameters: Any,
        context: Any,
        executemany: bool,
    ) -> None:
        self.count += 1

    def attach(self, engine: Engine) -> None:
        event.listen(engine, "before_cursor_execute", self._on_execute)

    def detach(self, engine: Engine) -> None:
        event.remove(engine, "before_cursor_execute", self._on_execute)


class QueryCountMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, counter: QueryCounter) -> None:
        super().__init__(app)
        self._counter = counter

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        self._counter.reset()
        response = await call_next(request)
        request.state.query_count = self._counter.count
        response.headers["X-Query-Count"] = str(self._counter.count)
        return response


@contextmanager
def query_counter_for(engine: AsyncEngine) -> Iterator[QueryCounter]:
    counter = QueryCounter()
    sync_engine = engine.sync_engine
    counter.attach(sync_engine)
    try:
        yield counter
    finally:
        counter.detach(sync_engine)

from app.db.session import get_engine
from fastapi import FastAPI
from httpx import AsyncClient

from tests.support_catalog import InMemoryEbookRepository
from tests.support_order import seed_ebook
from tests.support_queries import QueryCountMiddleware, query_counter_for

PUBLIC_QUERY_BUDGET = 5


async def test_public_catalog_endpoints_stay_within_query_budget(
    app: FastAPI,
    catalog_client: AsyncClient,
    ebook_repository: InMemoryEbookRepository,
) -> None:
    ebook = await seed_ebook(ebook_repository)
    with query_counter_for(get_engine()) as counter:
        app.add_middleware(QueryCountMiddleware, counter=counter)

        list_response = await catalog_client.get("/api/v1/ebooks?page_size=10")
        detail_response = await catalog_client.get(f"/api/v1/ebooks/{ebook.slug}")
        reviews_response = await catalog_client.get(f"/api/v1/ebooks/{ebook.slug}/reviews")

    assert list_response.status_code == 200
    assert detail_response.status_code == 200
    assert reviews_response.status_code == 200
    for response in (list_response, detail_response, reviews_response):
        assert int(response.headers["X-Query-Count"]) <= PUBLIC_QUERY_BUDGET

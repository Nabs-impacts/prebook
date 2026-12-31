from fastapi import APIRouter

from app.api.v1.endpoints import (
    admins,
    auth,
    coupons,
    downloads,
    ebooks,
    health,
    orders,
    settings,
    stats,
    tracking,
    videos,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(admins.router, tags=["admins"])
api_router.include_router(settings.public_router, tags=["settings"])
api_router.include_router(settings.admin_router, tags=["settings"])
api_router.include_router(ebooks.public_router, tags=["ebooks"])
api_router.include_router(ebooks.admin_router, tags=["ebooks"])
api_router.include_router(ebooks.admin_reviews_router, tags=["reviews"])
api_router.include_router(videos.admin_ebooks_router, tags=["videos"])
api_router.include_router(videos.admin_videos_router, tags=["videos"])
api_router.include_router(videos.webhooks_router, tags=["webhooks"])
api_router.include_router(orders.public_router, tags=["orders"])
api_router.include_router(orders.admin_router, tags=["orders"])
api_router.include_router(orders.webhooks_router, tags=["webhooks"])
api_router.include_router(coupons.public_router, tags=["coupons"])
api_router.include_router(coupons.admin_router, tags=["coupons"])
api_router.include_router(downloads.public_router, tags=["downloads"])
api_router.include_router(downloads.admin_router, tags=["downloads"])
api_router.include_router(downloads.watermarks_router, tags=["watermarks"])
api_router.include_router(tracking.public_router, tags=["tracking"])
api_router.include_router(stats.admin_router, tags=["stats"])

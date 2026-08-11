import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import (
    auth,
    book,
    coupon,
    dashboard,
    notification,
    payment,
    review,
    service,
    upload,
    websocket,
)
from app.services.reminders import reminder_loop

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Service booking and appointment management REST API",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
for router in [
    auth.router,
    service.router,
    book.router,
    payment.router,
    review.router,
    notification.router,
    dashboard.router,
    upload.router,
    coupon.router,
    websocket.router,
]:
    app.include_router(router)


@app.on_event("startup")
async def start_reminders():
    asyncio.create_task(reminder_loop())


@app.get("/health", tags=["System"])
def health():
    return {"status": "healthy"}

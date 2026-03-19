import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.api.v1.articles import router as articles_router
from app.api.v1.rewrite import router as rewrite_router
from app.api.v1.publish import router as publish_router
from app.api.v1.proxy import router as proxy_router
from app.api.v1.images import router as images_router
from app.api.v1.processed import router as processed_router
from app.api.v1.settings import router as settings_router
from app.core import runtime_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    runtime_settings.load()
    os.makedirs("uploads", exist_ok=True)
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="公众号文章抓取 · 改写 · 多平台发布系统",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(articles_router, prefix=API_PREFIX)
app.include_router(rewrite_router, prefix=API_PREFIX)
app.include_router(publish_router, prefix=API_PREFIX)
app.include_router(proxy_router, prefix=API_PREFIX)
app.include_router(images_router, prefix=API_PREFIX)
app.include_router(processed_router, prefix=API_PREFIX)
app.include_router(settings_router, prefix=API_PREFIX)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/health")
async def health():
    return {"status": "ok"}

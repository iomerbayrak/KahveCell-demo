from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.core.database import init_db
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.subscriptions import payments_router, router as subscriptions_router
from app.api.v1.endpoints.shops import router as shops_router
from app.api.v1.endpoints.orders import router as orders_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="KahveCell", lifespan=lifespan)
app.include_router(auth_router, prefix="/api/v1")
app.include_router(subscriptions_router, prefix="/api/v1")
app.include_router(payments_router, prefix="/api/v1")
app.include_router(shops_router, prefix="/api/v1")
app.include_router(orders_router, prefix="/api/v1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """
    <!DOCTYPE html>
    <html lang="tr">
      <head>
        <meta charset="utf-8" />
        <title>KahveCell</title>
      </head>
      <body style="font-family: sans-serif; display: grid; place-items: center; min-height: 100vh; margin: 0; background: #fff; color: #111;">
        <h1>çalışıyor</h1>
      </body>
    </html>
    """


@app.get("/health")
def health() -> dict:
    return {"success": True, "data": {"status": "ok"}, "error": None}

from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.config import settings
from app.database.connection import init_db
from app.routes import exams


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
app.include_router(exams.router)


@app.get("/")
def health_check():
    return {"status": "ok", "database": "sqlite"}
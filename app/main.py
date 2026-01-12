from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.database import create_db_and_tables
from app.routes import auth, employee, monitor, api

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth.router)
app.include_router(employee.router)
app.include_router(monitor.router)
app.include_router(api.router)

@app.get("/")
def read_root():
    return RedirectResponse("/dashboard")


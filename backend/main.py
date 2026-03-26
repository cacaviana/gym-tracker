from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routes.exercises import router as exercises_router
from routes.sessions import router as sessions_router
from routes.ai_trainer import router as ai_router
from routes.stats import router as stats_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    init_db()
    yield


app = FastAPI(
    title="Gym Tracker API",
    description="API for tracking gym workouts with AI personal trainer",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(exercises_router)
app.include_router(sessions_router)
app.include_router(ai_router)
app.include_router(stats_router)


@app.get("/")
def root():
    return {"message": "Gym Tracker API is running", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

from fastapi import FastAPI

from app.routers.ask import router as ask_router
from app.routers.catalogue import router as catalogue_router

from app.routers.live_catalogue import igdb_error_response, router as live_catalogue_router
from app.services.igdb import IGDBError

app = FastAPI(title="GameAtlas API")
app.include_router(ask_router)
app.include_router(catalogue_router)
app.include_router(live_catalogue_router)
app.add_exception_handler(IGDBError, igdb_error_response)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

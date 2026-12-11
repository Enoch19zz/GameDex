from fastapi import FastAPI

from app.routers.catalogue import router as catalogue_router

app = FastAPI(title="GameAtlas API")
app.include_router(catalogue_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

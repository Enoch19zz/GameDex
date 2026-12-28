from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles

from app.main import app


class CatalogueFiles(StaticFiles):
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            is_catalogue_page = path.split("/", 1)[0] in {"games", "upcoming", "ask"}
            if error.status_code != 404 or not is_catalogue_page:
                raise
            return await super().get_response("index.html", scope)


frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
app.mount("/", CatalogueFiles(directory=frontend_dist, html=True), name="frontend")

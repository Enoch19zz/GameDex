from typing import Annotated, Literal, Optional

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import Field

from app.schemas.catalogue import GameDetail, GameExtras, GameLink, GamePage, Reference, TitleFacets, UpcomingSample
from app.services import live_catalogue
from app.services.igdb import IGDBError
from app.services.upcoming import upcoming_sample

FilterID = Annotated[int, Field(ge=1, le=2147483647)]

router = APIRouter(prefix="/api/igdb", tags=["live IGDB catalogue"])


def igdb_error_response(_request: Request, _error: IGDBError):
    return JSONResponse(status_code=503, content={"detail": "Live IGDB search is temporarily unavailable."})


@router.get("/games", response_model=GamePage)
def games(
    search: Optional[str] = Query(None, max_length=120),
    platform_id: Optional[list[FilterID]] = Query(None),
    genre_id: Optional[list[FilterID]] = Query(None),
    developer_id: Optional[list[FilterID]] = Query(None),
    publisher_id: Optional[list[FilterID]] = Query(None),
    game_type_id: Optional[list[Annotated[int, Field(ge=0, le=2147483647)]]] = Query(None),
    developer: Optional[str] = Query(None, min_length=2, max_length=120),
    release_year: Optional[int] = Query(None, ge=1, le=9999),
    sort: Literal["title", "rating", "release_date"] = "title",
    order: Literal["asc", "desc"] = "asc",
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
):
    return live_catalogue.game_page(
        search, platform_id, genre_id, release_year, sort, order, page, page_size, developer, developer_id, game_type_id, publisher_id,
    )


@router.get("/games/facets", response_model=TitleFacets)
def facets(search: str = Query(..., min_length=1, max_length=120)):
    return live_catalogue.title_facets(search)


@router.get("/games/upcoming", response_model=UpcomingSample)
def upcoming(response: Response):
    response.headers["Cache-Control"] = "private, max-age=120"
    return upcoming_sample()


@router.get("/games/{game_id}", response_model=GameDetail)
def game_detail(game_id: int = Path(..., ge=1, le=2147483647)):
    game = live_catalogue.game_detail(game_id)
    if game is None:
        raise HTTPException(404, "Game not found.")
    return game


@router.get("/games/{game_id}/extras", response_model=GameExtras)
def game_extras(game_id: int = Path(..., ge=1, le=2147483647)):
    extras = live_catalogue.game_extras(game_id)
    if extras is None:
        raise HTTPException(404, "Game not found.")
    return extras


@router.get("/games/{game_id}/links", response_model=list[GameLink])
def game_links(game_id: int = Path(..., ge=1, le=2147483647)):
    links = live_catalogue.game_links(game_id)
    if links is None:
        raise HTTPException(404, "Game not found.")
    return links


@router.get("/platforms", response_model=list[Reference])
def platforms():
    return live_catalogue.filter_options("platforms")


@router.get("/genres", response_model=list[Reference])
def genres():
    return live_catalogue.filter_options("genres")

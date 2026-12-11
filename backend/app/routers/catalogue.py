from datetime import datetime, timezone
from functools import lru_cache
from typing import Literal, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import and_, case, extract, func, or_, select, true
from sqlalchemy.exc import SQLAlchemyError

from app.database import create_database_engine
from app.models import Company, Game, GameCompany, GameGenre, GamePlatform, Genre, Platform, ReleaseDate, Screenshot
from app.schemas.catalogue import GameDetail, GamePage, Reference, UpcomingPage

router = APIRouter(prefix="/api", tags=["catalogue"])


@lru_cache(maxsize=1)
def catalogue_engine():
    return create_database_engine()


def database_connection():
    try:
        engine = catalogue_engine()
    except (ValueError, SQLAlchemyError):
        raise HTTPException(503, "Catalogue database is unavailable.") from None
    try:
        with engine.connect() as connection:
            # Count and page rows use the same snapshot during an import.
            connection = connection.execution_options(isolation_level="REPEATABLE READ")
            yield connection
    except SQLAlchemyError:
        raise HTTPException(503, "Catalogue database is unavailable.") from None


def image_url(image_id, size):
    if image_id:
        return f"https://images.igdb.com/igdb/image/upload/t_{size}/{quote(image_id, safe='')}.jpg"
    return None


def game_summary(row):
    return {**row, "cover_url": image_url(row["cover_image_id"], "cover_big")}


def page_rows(connection, statement, order, page, page_size):
    count = select(func.count()).select_from(statement.subquery())
    items = connection.execute(
        statement.order_by(*order, Game.id.asc()).limit(page_size).offset((page - 1) * page_size)
    ).mappings()
    return {
        "items": [game_summary(row) for row in items],
        "page": page,
        "page_size": page_size,
        "total": connection.scalar(count),
    }


def on_platform(platform_id):
    return select(1).where(GamePlatform.game_id == Game.id, GamePlatform.platform_id == platform_id).exists()


def today_utc():
    return datetime.now(timezone.utc).date()


@router.get("/games", response_model=GamePage)
def games(
    search: Optional[str] = Query(None, max_length=120),
    platform_id: Optional[int] = Query(None, ge=1, le=2147483647),
    genre_id: Optional[int] = Query(None, ge=1, le=2147483647),
    release_year: Optional[int] = Query(None, ge=1, le=9999),
    sort: Literal["title", "rating", "release_date"] = "title",
    order: Literal["asc", "desc"] = "asc",
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
    connection=Depends(database_connection),
):
    statement = select(Game.__table__)
    if search and search.strip():
        statement = statement.where(Game.name.icontains(search.strip(), autoescape=True))
    if platform_id is not None:
        statement = statement.where(on_platform(platform_id))
    if genre_id is not None:
        statement = statement.where(
            select(1).where(GameGenre.game_id == Game.id, GameGenre.genre_id == genre_id).exists()
        )
    if release_year is not None:
        statement = statement.where(extract("year", Game.first_release_date) == release_year)
    column = {"title": func.lower(Game.name), "rating": Game.rating, "release_date": Game.first_release_date}[sort]
    sorting = column.desc() if order == "desc" else column.asc()
    return page_rows(connection, statement, [sorting.nulls_last()], page, page_size)


@router.get("/games/popular", response_model=GamePage)
def popular_games(
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
    connection=Depends(database_connection),
):
    statement = select(Game.__table__).where(Game.rating_count > 0)
    return page_rows(connection, statement, [Game.rating_count.desc(), Game.rating.desc().nulls_last()], page, page_size)


@router.get("/games/recent", response_model=GamePage)
def recent_games(
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
    connection=Depends(database_connection),
):
    statement = select(Game.__table__).where(Game.first_release_date <= today_utc())
    return page_rows(connection, statement, [Game.first_release_date.desc()], page, page_size)


@router.get("/games/upcoming", response_model=UpcomingPage)
def upcoming_games(
    platform_id: Optional[int] = Query(None, ge=1, le=2147483647),
    include_undated: bool = True,
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
    connection=Depends(database_connection),
):
    today = today_utc()
    release_scope = [ReleaseDate.game_id == Game.id]
    statement = select(Game.__table__)
    fallback = Game.first_release_date > today
    if platform_id is not None:
        release_scope.append(ReleaseDate.platform_id == platform_id)
        any_release = select(1).where(*release_scope).exists()
        statement = statement.where(or_(on_platform(platform_id), any_release))
        fallback = and_(fallback, ~any_release)

    next_release = (
        select(ReleaseDate.release_date, ReleaseDate.date_format, ReleaseDate.label)
        .where(*release_scope, ReleaseDate.release_date > today)
        .order_by(ReleaseDate.release_date, ReleaseDate.id)
        .limit(1)
        .correlate(Game)
        .lateral()
    )
    first_release = case((fallback, Game.first_release_date))
    upcoming_date = func.least(next_release.c.release_date, first_release).label("upcoming_release_date")
    use_release_details = next_release.c.release_date == upcoming_date

    eligible = upcoming_date.is_not(None)
    if include_undated:
        dated_release = select(1).where(*release_scope, ReleaseDate.release_date.is_not(None)).exists()
        undated = and_(~dated_release, or_(Game.first_release_date.is_(None), Game.first_release_date > today))
        eligible = or_(eligible, undated)
    statement = statement.outerjoin(next_release, true()).add_columns(
        upcoming_date,
        case((use_release_details, next_release.c.date_format)).label("upcoming_date_format"),
        case((use_release_details, next_release.c.label)).label("upcoming_date_label"),
    ).where(eligible)
    return page_rows(connection, statement, [upcoming_date.asc().nulls_last()], page, page_size)


def references(connection, model):
    return connection.execute(select(model.id, model.name).order_by(func.lower(model.name), model.id)).mappings().all()


@router.get("/platforms", response_model=list[Reference])
def platforms(connection=Depends(database_connection)):
    return references(connection, Platform)


@router.get("/genres", response_model=list[Reference])
def genres(connection=Depends(database_connection)):
    return references(connection, Genre)


@router.get("/games/{game_id}", response_model=GameDetail)
def game_detail(
    game_id: int = Path(..., ge=1, le=2147483647),
    connection=Depends(database_connection),
):
    row = connection.execute(select(Game.__table__).where(Game.id == game_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Game not found.")

    detail = game_summary(row)
    detail["platforms"] = connection.execute(
        select(Platform.id, Platform.name).join(GamePlatform).where(GamePlatform.game_id == game_id)
        .order_by(Platform.name, Platform.id)
    ).mappings().all()
    detail["genres"] = connection.execute(
        select(Genre.id, Genre.name).join(GameGenre).where(GameGenre.game_id == game_id)
        .order_by(Genre.name, Genre.id)
    ).mappings().all()
    detail["companies"] = connection.execute(
        select(Company.id, Company.name, GameCompany.developer, GameCompany.publisher,
               GameCompany.porting, GameCompany.supporting)
        .join(GameCompany).where(GameCompany.game_id == game_id).order_by(Company.name, Company.id)
    ).mappings().all()
    releases = connection.execute(
        select(ReleaseDate.id, ReleaseDate.release_date, ReleaseDate.date_format, ReleaseDate.label,
               Platform.id.label("platform_id"), Platform.name.label("platform_name"))
        .outerjoin(Platform).where(ReleaseDate.game_id == game_id)
        .order_by(ReleaseDate.release_date.asc().nulls_last(), ReleaseDate.id)
    ).mappings()
    detail["release_dates"] = [
        {**release, "platform": {"id": release["platform_id"], "name": release["platform_name"]}
         if release["platform_id"] is not None else None}
        for release in releases
    ]
    images = connection.scalars(select(Screenshot.image_id).where(Screenshot.game_id == game_id).order_by(Screenshot.id))
    detail["screenshots"] = [image_url(image, "screenshot_big") for image in images]
    return detail

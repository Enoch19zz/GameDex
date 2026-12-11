import argparse
from datetime import datetime, timezone
import os

from sqlalchemy import delete, func, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from app.database import create_database_engine, load_local_settings
from app.models import Company, Game, GameCompany, GameGenre, GamePlatform, Genre, Platform, ReleaseDate, Screenshot
from app.services.igdb import IGDBError, fetch_games


def utc_datetime(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc) if timestamp is not None else None


def utc_date(timestamp):
    value = utc_datetime(timestamp)
    return value.date() if value else None


def upsert(connection, table, keys, values):
    statement = insert(table).values(**values)
    updates = {name: statement.excluded[name] for name in values if name not in keys}
    return connection.execute(statement.on_conflict_do_update(
        index_elements=keys,
        set_={**updates, "updated_at": func.now()},
    ).returning(*table.primary_key.columns)).scalar_one()


def named_record(connection, model, record):
    return upsert(connection, model.__table__, ("igdb_id",), {
        "igdb_id": record["id"],
        "name": record["name"].strip(),
    })


def sync_children(connection, model, game_id, key, rows):
    table = model.__table__
    if rows:
        values = [{"game_id": game_id, key: identifier, **fields} for identifier, fields in rows.items()]
        statement = insert(table).values(values)
        keys = tuple(column.name for column in table.primary_key.columns)
        if key == "igdb_id":
            keys = (key,)
        update_fields = {
            name: statement.excluded[name] for name in values[0] if name not in keys
        }
        connection.execute(statement.on_conflict_do_update(
            index_elements=keys, set_={**update_fields, "updated_at": func.now()},
        ))
    connection.execute(delete(table).where(table.c.game_id == game_id, ~table.c[key].in_(list(rows))))


def save_game(connection, game):
    game_id = upsert(connection, Game.__table__, ("igdb_id",), {
        "igdb_id": game["id"],
        "name": game["name"].strip(),
        "summary": (game.get("summary") or "").strip() or None,
        "cover_image_id": (game.get("cover") or {}).get("image_id"),
        "first_release_date": utc_date(game.get("first_release_date")),
        "rating": game.get("total_rating"),
        "rating_count": game.get("total_rating_count"),
        "igdb_updated_at": utc_datetime(game.get("updated_at")),
    })

    platforms = {
        named_record(connection, Platform, platform): {} for platform in game.get("platforms", [])
    }
    genres = {named_record(connection, Genre, genre): {} for genre in game.get("genres", [])}
    companies = {}
    roles = ("developer", "publisher", "porting", "supporting")
    for involvement in game.get("involved_companies", []):
        company = involvement.get("company")
        if company:
            company_id = named_record(connection, Company, company)
            flags = companies.setdefault(company_id, dict.fromkeys(roles, False))
            for role in roles:
                flags[role] = flags[role] or bool(involvement.get(role))

    dates = {}
    for release in game.get("release_dates", []):
        platform = release.get("platform")
        date_format = (release.get("date_format") or {}).get("format")
        dates[release["id"]] = {
            "platform_id": named_record(connection, Platform, platform) if platform else None,
            "release_date": utc_date(release.get("date")),
            "date_format": date_format,
            "label": release.get("human"),
        }
    screenshots = {
        screenshot["id"]: {"image_id": screenshot["image_id"]}
        for screenshot in game.get("screenshots", []) if screenshot.get("image_id")
    }

    sync_children(connection, GamePlatform, game_id, "platform_id", platforms)
    sync_children(connection, GameGenre, game_id, "genre_id", genres)
    sync_children(connection, GameCompany, game_id, "company_id", companies)
    sync_children(connection, ReleaseDate, game_id, "igdb_id", dates)
    sync_children(connection, Screenshot, game_id, "igdb_id", screenshots)


def import_games(engine, games):
    if not games:
        raise IGDBError("IGDB returned no games.")
    unique_games = {game["id"]: game for game in games}
    with engine.begin() as connection:
        # Keep overlapping imports from modifying the same relationship snapshots.
        connection.execute(text("SELECT pg_advisory_xact_lock(147285314)"))
        for game in unique_games.values():
            save_game(connection, game)
    return len(unique_games)


def main():
    parser = argparse.ArgumentParser(description="Import a sample of games from IGDB.")
    parser.add_argument("--limit", type=int, choices=range(1, 501), metavar="1–500", default=200)
    options = parser.parse_args()

    load_local_settings()
    client_id = os.getenv("IGDB_CLIENT_ID")
    client_secret = os.getenv("IGDB_CLIENT_SECRET")
    if not client_id or not client_secret:
        parser.exit(1, "Set IGDB_CLIENT_ID and IGDB_CLIENT_SECRET in the repository root .env file.\n")

    try:
        engine = create_database_engine()
        games = fetch_games(client_id, client_secret, options.limit)
        count = import_games(engine, games)
    except (IGDBError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    except (SQLAlchemyError, ImportError):
        parser.exit(1, "Database operation failed. Check DATABASE_URL and run alembic upgrade head.\n")
    except (KeyError, TypeError, AttributeError, OverflowError):
        parser.exit(1, "IGDB returned unexpected game data. The import was rolled back.\n")

    print(f"Imported or refreshed {count} games.")


if __name__ == "__main__":
    main()

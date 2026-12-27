from datetime import datetime, timezone
from functools import lru_cache
import os
import re
from threading import Lock
import time
from urllib.parse import urlsplit
from urllib.request import Request

from app.database import load_local_settings
from app.services.igdb import FIELDS, IGDBError, access_token, image_url, request_json, utc_date

SUMMARY_FIELDS = "id,name,game_type.type,cover.image_id,first_release_date,total_rating,total_rating_count"
SORT_FIELDS = {"title": "name", "rating": "total_rating", "release_date": "first_release_date"}
token_lock = Lock()
request_lock = Lock()
next_request_at = 0.0


@lru_cache(maxsize=1)
def cached_token(client_id, client_secret, hour):
    return access_token(client_id, client_secret)


def fetch(endpoint, query):
    global next_request_at
    load_local_settings()
    client_id = os.getenv("IGDB_CLIENT_ID")
    client_secret = os.getenv("IGDB_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise IGDBError("IGDB application credentials are missing.")

    for attempt in range(2):
        with token_lock:
            token = cached_token(client_id, client_secret, int(time.monotonic() // 3600))
        headers = {"Client-ID": client_id, "Authorization": f"Bearer {token}", "Accept": "application/json"}
        request = Request(f"https://api.igdb.com/v4/{endpoint}", data=query.encode(), headers=headers)
        with request_lock:
            time.sleep(max(0, next_request_at - time.monotonic()))
            next_request_at = time.monotonic() + 0.30
        try:
            return request_json("IGDB", request)
        except IGDBError as error:
            if attempt or error.status != 401:
                raise
            with token_lock:
                cached_token.cache_clear()


@lru_cache(maxsize=256)
def cached_response(endpoint, query, window):
    return fetch(endpoint, query)


def live_query(endpoint, query):
    return cached_response(endpoint, query, int(time.monotonic() // 120))


def rows(endpoint, query):
    data = live_query(endpoint, query)
    if not isinstance(data, list):
        raise IGDBError("IGDB did not return a list.")
    return data


def game_summary(game):
    return {
        "id": game["id"],
        "name": game["name"],
        "first_release_date": utc_date(game.get("first_release_date")),
        "rating": game.get("total_rating"),
        "rating_count": game.get("total_rating_count"),
        "game_type": (game.get("game_type") or {}).get("type"),
        "cover_url": image_url((game.get("cover") or {}).get("image_id"), "cover_big"),
    }


def query_text(value):
    # Keep user text inside the APICalypse quoted literal.
    return "".join(
        char if char not in '"\\;*' and char.isprintable() else " " for char in (value or "")
    ).strip()


def title_condition(title):
    # IGDB's sortable title filter treats accented letters as distinct.
    plain = re.sub(r"\bpok[eé]mon\b", "pokemon", title, flags=re.IGNORECASE)
    accented = re.sub(r"\bpokemon\b", "pokémon", plain, flags=re.IGNORECASE)
    if plain != accented:
        return f'(name ~ *"{plain}"* | name ~ *"{accented}"*)'
    return f'name ~ *"{title}"*'


def id_list(ids):
    return ",".join(map(str, sorted(set(ids))))


def credited_game_ids(company_condition, relationship):
    query = f"fields {relationship}; where {company_condition} & {relationship} != null;"
    game_ids = set()
    offset = 0
    while True:
        companies = rows("companies", f"{query} sort id asc; limit 500; offset {offset};")
        for company in companies:
            game_ids.update(company.get(relationship) or [])
        if len(companies) < 500:
            return sorted(game_ids)
        offset += len(companies)


def game_page(search, platform_ids, genre_ids, year, sort, order, page, page_size, developer=None,
              developer_ids=None, game_type_ids=None, publisher_ids=None):
    title = query_text(search)
    developer_name = query_text(developer)
    empty_page = {"items": [], "total": 0, "page": page, "page_size": page_size}
    if search and search.strip() and not title:
        return empty_page

    conditions = ["id > 0"]
    if title:
        conditions.append(title_condition(title))
    for field, ids in (("platforms", platform_ids), ("genres", genre_ids)):
        if ids:
            values = id_list(ids)
            selection = f"({values})" if "," in values else f"[{values}]"
            conditions.append(f"{field} = {selection}")
    if game_type_ids:
        conditions.append(f"game_type = ({id_list(game_type_ids)})")
    if year is not None:
        start = int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp())
        end = int(datetime(year, 12, 31, tzinfo=timezone.utc).timestamp()) + 86400
        conditions.extend((f"first_release_date >= {start}", f"first_release_date < {end}"))

    developer_filters = []
    if developer_ids:
        developer_filters.append(f"id = ({id_list(developer_ids)})")
    if developer and developer.strip():
        if not developer_name:
            return empty_page
        developer_filters.append(f'name ~ *"{developer_name}"*')
    if developer_filters:
        game_ids = credited_game_ids(" & ".join(developer_filters), "developed")
        if not game_ids:
            return empty_page
        conditions.append(f"id = ({id_list(game_ids)})")

    if publisher_ids:
        game_ids = credited_game_ids(f"id = ({id_list(publisher_ids)})", "published")
        if not game_ids:
            return empty_page
        conditions.append(f"id = ({id_list(game_ids)})")

    where = f"where {' & '.join(conditions)};"
    count = live_query("games/count", where)
    if not isinstance(count, dict) or not isinstance(count.get("count"), int):
        raise IGDBError("IGDB did not return a game count.")

    offset = (page - 1) * page_size
    games = []
    if offset < count["count"]:
        games = rows("games", f"fields {SUMMARY_FIELDS}; {where} sort {SORT_FIELDS[sort]} {order}; "
                     f"limit {page_size}; offset {offset};")
    return {
        "items": [game_summary(game) for game in games],
        "total": count["count"],
        "page": page,
        "page_size": page_size,
    }


def reference(record):
    if isinstance(record, dict) and record.get("name"):
        return {"id": record["id"], "name": record["name"]}
    return None


def title_facets(search):
    title = query_text(search)
    options = {"platforms": {}, "genres": {}, "developers": {}, "publishers": {}, "game_types": {}}
    release_years = set()
    last_id = 0
    while title:
        batch = rows(
            "games",
            "fields id,first_release_date,platforms.id,platforms.name,genres.id,genres.name,"
            "game_type.id,game_type.type,involved_companies.developer,involved_companies.publisher,"
            "involved_companies.company.id,involved_companies.company.name; "
            f"where id > {last_id} & {title_condition(title)}; sort id asc; limit 500;",
        )
        for game in batch:
            release_date = utc_date(game.get("first_release_date"))
            if release_date:
                release_years.add(release_date.year)
            game_type = game.get("game_type")
            if isinstance(game_type, dict) and game_type.get("type"):
                options["game_types"][game_type["id"]] = {"id": game_type["id"], "name": game_type["type"]}
            credits = {"developers": [], "publishers": []}
            for credit in game.get("involved_companies") or []:
                if isinstance(credit, dict):
                    if credit.get("developer"):
                        credits["developers"].append(credit.get("company"))
                    if credit.get("publisher"):
                        credits["publishers"].append(credit.get("company"))
            for key, records in (
                ("platforms", game.get("platforms") or []),
                ("genres", game.get("genres") or []),
                *credits.items(),
            ):
                for record in records:
                    item = reference(record)
                    if item:
                        options[key][item["id"]] = item
        if len(batch) < 500:
            break
        last_id = batch[-1]["id"]

    facets = {
        key: sorted(records.values(), key=lambda item: (item["name"].casefold(), item["id"]))
        for key, records in options.items()
    }
    return {**facets, "release_years": sorted(release_years, reverse=True)}


def game_detail(game_id):
    matches = rows("games", f"fields {FIELDS}; where id = {game_id}; limit 1;")
    if not matches:
        return None
    game = matches[0]
    roles = ("developer", "publisher", "porting", "supporting")
    companies = {}
    for involvement in game.get("involved_companies") or []:
        company = reference(involvement.get("company"))
        if company:
            credit = companies.setdefault(company["id"], {**company, **dict.fromkeys(roles, False)})
            for role in roles:
                credit[role] = credit[role] or bool(involvement.get(role))

    return {
        **game_summary(game),
        "igdb_id": game["id"],
        "summary": game.get("summary"),
        "platforms": [item for record in game.get("platforms") or [] if (item := reference(record))],
        "genres": [item for record in game.get("genres") or [] if (item := reference(record))],
        "companies": list(companies.values()),
        "release_dates": [
            {
                "id": release["id"],
                "platform": reference(release.get("platform")),
                "release_date": utc_date(release.get("date")),
                "date_format": (release.get("date_format") or {}).get("format"),
                "label": release.get("human"),
            }
            for release in game.get("release_dates") or []
        ],
        "screenshots": [
            image_url(screenshot["image_id"], "screenshot_big")
            for screenshot in game.get("screenshots") or [] if screenshot.get("image_id")
        ],
    }


def game_links(game_id):
    matches = rows("games", f"fields websites.url,websites.type.type; where id = {game_id}; limit 1;")
    if not matches:
        return None
    return website_links(matches[0])


def game_extras(game_id):
    fields = (
        "game_modes.id,game_modes.name,expansions.id,expansions.name,dlcs.id,dlcs.name,"
        "similar_games.id,similar_games.name,similar_games.cover.image_id,"
        "age_ratings.organization.name,age_ratings.rating_category.rating,"
        "language_supports.language.name,language_supports.language_support_type.name,"
        "videos.name,videos.video_id,websites.url,websites.type.type"
    )
    matches = rows("games", f"fields {fields}; where id = {game_id}; limit 1;")
    if not matches:
        return None
    game = matches[0]
    expansions = {}
    for record in (game.get("expansions") or []) + (game.get("dlcs") or []):
        if (item := reference(record)) and item["id"] != game_id:
            expansions[item["id"]] = item
    trailers = {}
    for video in game.get("videos") or []:
        if not isinstance(video, dict):
            continue
        video_id = video.get("video_id") or ""
        label = video.get("name") or ""
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) and "trailer" in label.casefold():
            trailers[video_id] = {"title": label, "video_id": video_id}
    age_ratings = set()
    for record in game.get("age_ratings") or []:
        organization = (record.get("organization") or {}).get("name")
        rating = (record.get("rating_category") or {}).get("rating")
        if organization and rating:
            age_ratings.add((organization, rating))

    languages = {}
    for entry in game.get("language_supports") or []:
        language = (entry.get("language") or {}).get("name")
        support_type = (entry.get("language_support_type") or {}).get("name")
        if language:
            types = languages.setdefault(language, set())
            if support_type:
                types.add(support_type)

    suggestions = {}
    for record in game.get("similar_games") or []:
        if (item := reference(record)) and item["id"] != game_id:
            image_id = (record.get("cover") or {}).get("image_id")
            suggestions[item["id"]] = {**item, "cover_url": image_url(image_id, "cover_big")}

    return {
        "game_modes": [item for record in game.get("game_modes") or [] if (item := reference(record))],
        "expansions": list(expansions.values()),
        "similar_games": list(suggestions.values()),
        "age_ratings": [
            {"organization": organization, "rating": rating}
            for organization, rating in sorted(age_ratings)
        ],
        "supported_languages": [
            {"language": language, "support_types": sorted(types)}
            for language, types in sorted(languages.items(), key=lambda item: item[0].casefold())
        ],
        "trailers": list(trailers.values()),
        "links": website_links(game),
    }


def website_links(game):
    supported_types = {
        "Official Website": "Official website",
        "Nintendo": "Nintendo Store",
        "Steam": "Steam",
        "Playstation": "PlayStation Store",
        "Xbox": "Xbox Store",
        "GOG": "GOG",
        "Epic": "Epic Games Store",
        "Itch": "itch.io",
        "App Store (iPhone)": "App Store",
        "App Store (iPad)": "App Store",
        "Google Play": "Google Play",
        "Meta": "Meta Store",
        "GameJolt": "Game Jolt",
    }
    links = {}
    for website in game.get("websites") or []:
        label = supported_types.get((website.get("type") or {}).get("type"))
        url = (website.get("url") or "").strip()
        if not label or not url:
            continue
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if (parsed.scheme in {"http", "https"} and parsed.hostname and not parsed.username
                and not parsed.password and "\\" not in url and url.isprintable()):
            links[url] = {"label": label, "url": url}
    return sorted(links.values(), key=lambda link: (link["label"] != "Official website", link["label"], link["url"]))


def filter_options(endpoint):
    page_size = 500
    options = []
    while True:
        batch = rows(endpoint, f"fields id,name; sort id asc; limit {page_size}; offset {len(options)};")
        options.extend(batch)
        if len(batch) < page_size:
            return sorted(options, key=lambda record: (record["name"].casefold(), record["id"]))

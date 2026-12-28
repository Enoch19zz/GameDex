import json
import os
import re
from threading import Lock
from typing import Literal
from unicodedata import combining, normalize
from urllib.error import URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field

from app.database import load_local_settings
from app.services.live_catalogue import SUMMARY_FIELDS, filter_options, game_summary, id_list, query_text, rows, title_condition


class SearchCriteria(BaseModel):
    game_title: str = Field(default="", max_length=120)
    similar_to: str = Field(default="", max_length=120)
    platform_exclusive: bool = False
    platform: str = Field(default="", max_length=80)
    genres: list[str] = Field(default_factory=list, max_length=4)
    language: str = Field(default="", max_length=60)
    language_type: Literal["any", "interface", "audio", "subtitles"] = "any"
    unsupported: list[str] = Field(default_factory=list, max_length=5)


class ModelUnavailable(RuntimeError):
    pass


model_lock = Lock()


def interpret(question):
    load_local_settings()
    model = os.getenv("ASK_GAMEATLAS_MODEL")
    if not model:
        raise ModelUnavailable("Ask GameAtlas needs a local model configured on the server.")
    # A short series lookup has an unambiguous catalogue match without model inference.
    series_request = re.match(
        r"(?:find|show me) (?:a |some )?(.+?) games?(?=\s+(?:that|on|for|with)\b|[.!?]?$)",
        question.strip(), re.IGNORECASE,
    )
    series = find_franchise(series_request[1]) if series_request else None
    if series and not question.strip()[series_request.end():].strip(".!? "):
        return SearchCriteria(game_title=series["name"], similar_to=series["name"])

    payload = {
        "model": model,
        "stream": False,
        "format": SearchCriteria.model_json_schema(),
        "options": {"temperature": 0, "num_predict": 256},
        "messages": [
            {"role": "system", "content": (
                "Convert the final user's game request to JSON. Put the title they want to find in game_title. "
                "Copy the requested platform and the title of any "
                "game they liked. Use IGDB genre names such as Role-playing (RPG) and Turn-based strategy (TBS). "
                "Only use unsupported for explicit requirements we cannot filter, such as price or release year."
            )},
            {"role": "user", "content": "Show me puzzle games on Nintendo Switch."},
            {"role": "assistant", "content": json.dumps({
                "game_title": "", "similar_to": "", "platform": "Nintendo Switch", "genres": ["Puzzle"], "language": "",
                "language_type": "any", "unsupported": [],
            })},
            {"role": "user", "content": "I liked Portal 2. Find an adventure game on PC with French subtitles."},
            {"role": "assistant", "content": json.dumps({
                "game_title": "", "similar_to": "Portal 2", "platform": "PC (Microsoft Windows)", "genres": ["Adventure"],
                "language": "French", "language_type": "subtitles", "unsupported": [],
            })},
            {"role": "user", "content": "I like Mario. Find action adventure games on Nintendo Switch."},
            {"role": "assistant", "content": json.dumps({
                "game_title": "", "similar_to": "Mario", "platform": "Nintendo Switch", "genres": ["Action", "Adventure"],
                "language": "", "language_type": "any", "unsupported": [],
            })},
            {"role": "user", "content": "Find The Legend of Zelda: Tears of the Kingdom."},
            {"role": "assistant", "content": json.dumps({
                "game_title": "The Legend of Zelda: Tears of the Kingdom", "similar_to": "",
                "platform": "", "genres": [], "language": "", "language_type": "any", "unsupported": [],
            })},
            {"role": "user", "content": question.strip()},
        ],
    }
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    if not model_lock.acquire(blocking=False):
        raise ModelUnavailable("The local model is busy. Try again in a moment.")
    try:
        try:
            with urlopen(request, timeout=45) as response:
                result = json.load(response)
            criteria = SearchCriteria.model_validate_json(result["message"]["content"])
            if series:
                criteria = criteria.model_copy(update={"game_title": series["name"], "similar_to": series["name"]})
            return criteria
        except (URLError, TimeoutError, ValueError, KeyError, TypeError):
            raise ModelUnavailable("Could not get a response from the local model. Check that Ollama is running and the model is downloaded.") from None
    finally:
        model_lock.release()


def normalized(text):
    characters = (char for char in normalize("NFKD", text.casefold()) if not combining(char))
    return " ".join("".join(char if char.isalnum() else " " for char in characters).split())


# Recognize common abbreviations without treating related concepts as requested filters.
criterion_aliases = {
    "nintendo switch": ("switch",),
    "nintendo switch 2": ("switch 2",),
    "pc microsoft windows": ("pc", "windows"),
    "playstation 5": ("ps5", "ps 5"),
    "playstation 4": ("ps4", "ps 4"),
    "xbox series x s": ("xbox series x", "xbox series s"),
    "role playing rpg": ("rpg", "rpgs", "role playing"),
    "role playing": ("rpg", "rpgs", "role playing games"),
    "turn based strategy tbs": ("turn based", "tbs"),
    "turn based strategy": ("turn based", "tbs"),
    "platform": ("platformer", "platformers"),
}


def ground_criteria(question, criteria):
    prompt = f" {normalized(question)} "

    def mentioned(value):
        label = normalized(value)
        return bool(label) and any(
            f" {phrase} " in prompt for phrase in (label, *criterion_aliases.get(label, ()))
        )

    language = criteria.language if mentioned(criteria.language) else ""
    support_terms = {
        "interface": ("interface", "ui", "menus"),
        "audio": ("audio", "voice", "voice acting", "dub", "dubbed"),
        "subtitles": ("subtitle", "subtitles"),
    }
    support_types = [
        kind for kind, terms in support_terms.items()
        if any(f" {term} " in prompt for term in terms)
    ]
    language_type = "any"
    if language:
        if len(support_types) == 1:
            language_type = support_types[0]
        elif criteria.language_type in support_types:
            language_type = criteria.language_type

    platform = criteria.platform if mentioned(criteria.platform) else ""
    exclusive = False
    if platform:
        label = normalized(platform)
        names = (label, *criterion_aliases.get(label, ()))
        exclusive = any(
            f" {name} only " in prompt
            or f" {name} alone " in prompt
            or f" only on {name} " in prompt
            or f" exclusive to {name} " in prompt
            or f" {name} exclusive " in prompt
            for name in names
        )

    return SearchCriteria(
        game_title=criteria.game_title if mentioned(criteria.game_title) else "",
        similar_to=criteria.similar_to if mentioned(criteria.similar_to) else "",
        platform=platform,
        platform_exclusive=exclusive,
        genres=[genre for genre in criteria.genres if mentioned(genre)],
        language=language,
        language_type=language_type,
        unsupported=[option for option in criteria.unsupported if mentioned(option)],
    )


def find_franchise(name):
    title = query_text(name)
    if not title:
        return None
    matches = rows("franchises", f"fields name; where {title_condition(title)}; limit 50;")
    return next((item for item in matches if normalized(item["name"]) == normalized(title)), None)


def option_match(name, options):
    value = normalized(name)
    aliases = {
        "switch": "nintendo switch", "pc": "pc microsoft windows", "ps5": "playstation 5",
        "role playing": "role playing rpg", "turn based strategy": "turn based strategy tbs",
    }
    value = aliases.get(value, value)
    labels = [(normalized(option["name"]), option) for option in options]
    for label, option in labels:
        if value == label:
            return option
    matching = [option for label, option in labels if len(value) >= 2 and value in label.split()]
    return matching[0] if len(matching) == 1 else None


def language_match(game, language, support_type):
    target = normalized(language)
    for entry in game.get("language_supports") or []:
        name = (entry.get("language") or {}).get("name") or ""
        value = normalized(name)
        kind = ((entry.get("language_support_type") or {}).get("name") or "").casefold()
        if value == target or value.startswith(f"{target} "):
            if support_type == "any" or support_type == kind or (support_type == "audio" and kind == "full audio"):
                return f"{name} ({kind})" if kind else name
    return None


def find_matches(criteria):
    if not any((criteria.game_title, criteria.similar_to, criteria.platform, criteria.genres, criteria.language)):
        return {"items": [], "message": "Tell us a game title, platform, genre, language, or game you liked."}

    platform = option_match(criteria.platform, filter_options("platforms")) if criteria.platform else None
    genres, themes = [], []
    if criteria.genres:
        options = filter_options("genres")
        for name in criteria.genres:
            genre = option_match(name, options)
            if genre:
                genres.append(genre)
                continue
            theme = option_match(name, filter_options("themes"))
            if not theme:
                return {"items": [], "message": f'Could not find “{name}” as an IGDB genre or theme.'}
            themes.append(theme)
    if criteria.platform and not platform:
        return {"items": [], "message": f'Could not find “{criteria.platform}” as an IGDB platform.'}

    reference = None
    franchise = None
    related_ids = []
    if criteria.similar_to:
        title = query_text(criteria.similar_to)
        if title:
            references = rows(
                "games", f"fields name,similar_games; where {title_condition(title)}; sort total_rating_count desc; limit 20;",
            )
            reference = next((game for game in references if normalized(game["name"]) == normalized(title)), None)
        if reference:
            related_ids = reference.get("similar_games") or []
        elif title:
            franchise = find_franchise(title)
        if not reference and not franchise:
            return {"items": [], "message": "Couldn’t identify that game or series. Try its full name."}

    fields = f"{SUMMARY_FIELDS},platforms,language_supports.language.name,language_supports.language_support_type.name"
    requested_title = query_text(criteria.game_title)
    if criteria.game_title and not requested_title:
        return {"items": [], "message": "Enter a game title to search for."}
    conditions = ["game_type = 0"] if not requested_title or franchise else []
    if requested_title:
        conditions.append(title_condition(requested_title))
    if platform:
        platform_id = platform["id"]
        selection = f"{{{platform_id}}}" if criteria.platform_exclusive else f"[{platform_id}]"
        conditions.append(f"platforms = {selection}")
    if genres:
        conditions.append(f"genres = [{id_list(genre['id'] for genre in genres)}]")
    if themes:
        conditions.append(f"themes = [{id_list(theme['id'] for theme in themes)}]")
    if franchise:
        franchise_id = franchise["id"]
        conditions.append(f"(franchises = [{franchise_id}] | franchise = {franchise_id})")
    where = " & ".join(conditions)
    candidates = {}
    if related_ids:
        matches = rows("games", f"fields {fields}; where {where} & id = ({id_list(related_ids)}); limit 30;")
        candidates.update((game["id"], game) for game in matches if game["id"] != reference["id"])
    if not reference or requested_title or platform or genres or themes or criteria.language:
        exclusion = f" & id != {reference['id']}" if reference else ""
        matches = rows("games", f"fields {fields}; where {where}{exclusion}; sort total_rating_count desc; limit 30;")
        for game in matches:
            candidates.setdefault(game["id"], game)

    items = []
    ranked_games = list(candidates.values())
    if requested_title:
        ranked_games.sort(key=lambda game: normalized(game["name"]) != normalized(requested_title))
    for game in ranked_games:
        if criteria.platform_exclusive and set(game.get("platforms") or []) != {platform_id}:
            continue
        reasons = ["Title match"] if requested_title else []
        if reference and game["id"] in related_ids:
            reasons.append(f"Listed as similar to {reference['name']} on IGDB")
        if franchise:
            reasons.append(f"{franchise['name']} series")
        if platform:
            reasons.append(f"{platform['name']} only" if criteria.platform_exclusive else platform["name"])
        reasons.extend(option["name"] for option in genres + themes)
        if criteria.language:
            language = language_match(game, criteria.language, criteria.language_type)
            if not language:
                continue
            reasons.append(language)
        items.append({**game_summary(game), "reasons": reasons})
        if len(items) == 6:
            break
    return {"items": items, "message": "" if items else "No verified matches in the games checked. Try fewer filters."}

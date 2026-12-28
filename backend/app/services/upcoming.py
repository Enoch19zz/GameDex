from datetime import datetime, time, timezone
from threading import Lock

from app.services.igdb import utc_date
from app.services.live_catalogue import SUMMARY_FIELDS, game_summary, reference, rows

sample_lock = Lock()
SAMPLE_SIZE = 100
BATCH_SIZE = 500


def upcoming_sample():
    today = datetime.now(timezone.utc).date()
    start = int(datetime.combine(today, time.min, timezone.utc).timestamp())
    game_fields = ",".join(f"game.{field}" for field in SUMMARY_FIELDS.split(","))
    platforms, items = {}, {}
    offset = 0

    with sample_lock:
        while len(items) < SAMPLE_SIZE:
            batch = rows("release_dates", (
                f"fields date,human,platform.name,{game_fields}; "
                f'where date >= {start} & date_format.format = "YYYYMMDD" '
                f"& (game.first_release_date >= {start} | game.first_release_date = null); "
                f"sort date asc; limit {BATCH_SIZE}; offset {offset};"
            ))
            for entry in batch:
                game = entry.get("game")
                date = utc_date(entry.get("date"))
                if not isinstance(game, dict) or not game.get("name") or not date:
                    continue

                game_id = game["id"]
                if game_id not in items:
                    if len(items) == SAMPLE_SIZE:
                        continue
                    items[game_id] = {
                        **game_summary(game),
                        "platform_ids": [],
                        "releases": [],
                        "upcoming_release_date": date,
                        "upcoming_date_label": entry.get("human"),
                        "upcoming_date_format": "YYYYMMDD",
                    }
                platform = reference(entry.get("platform"))
                if platform:
                    game_platforms = items[game_id]["platform_ids"]
                    if platform["id"] not in game_platforms:
                        game_platforms.append(platform["id"])
                        platforms[platform["id"]] = platform
                    releases = items[game_id]["releases"]
                    if not any(release["platform_id"] == platform["id"] for release in releases):
                        releases.append({
                            "platform_id": platform["id"],
                            "date": date,
                            "label": entry.get("human"),
                            "format": "YYYYMMDD",
                        })

            if len(batch) < BATCH_SIZE:
                break
            offset += len(batch)

    return {
        "items": list(items.values()),
        "platforms": sorted(platforms.values(), key=lambda item: item["name"].casefold()),
    }

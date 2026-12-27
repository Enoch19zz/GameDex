from datetime import datetime, timezone
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

FIELDS = (
    "id,name,game_type.type,summary,cover.image_id,first_release_date,total_rating,total_rating_count,updated_at,"
    "platforms.id,platforms.name,genres.id,genres.name,involved_companies.company.id,involved_companies.company.name,involved_companies.developer,"
    "involved_companies.publisher,involved_companies.porting,involved_companies.supporting,"
    "release_dates.id,release_dates.date,release_dates.human,release_dates.date_format.format,"
    "release_dates.platform.id,release_dates.platform.name,screenshots.id,screenshots.image_id"
)


class IGDBError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def request_json(service, request):
    for attempt in range(4):
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            status = error.code
            retry_after = error.headers.get("Retry-After", "")
            error.close()
            if status != 429 and not 500 <= status < 600:
                raise IGDBError(f"{service} returned HTTP {status}.", status=status) from None
            failure = f"{service} returned HTTP {status} after retries."
            delay = max(2 ** attempt, int(retry_after)) if retry_after.isdigit() else 2 ** attempt
        except (URLError, TimeoutError):
            failure = f"Could not reach {service} after retries."
            delay = 2 ** attempt
        except (ValueError, UnicodeDecodeError):
            raise IGDBError(f"{service} returned invalid JSON.") from None

        if attempt < 3:
            time.sleep(delay)
    raise IGDBError(failure)


def access_token(client_id, client_secret):
    credentials = urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "client_credentials",
    }).encode()
    auth = request_json("Twitch OAuth", Request("https://id.twitch.tv/oauth2/token", data=credentials))
    token = auth.get("access_token") if isinstance(auth, dict) else None
    if not token:
        raise IGDBError("Twitch OAuth did not return an access token.")

    return token


def image_url(image_id, size):
    if image_id:
        return f"https://images.igdb.com/igdb/image/upload/t_{size}/{quote(image_id, safe='')}.jpg"
    return None


def utc_datetime(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc) if timestamp is not None else None


def utc_date(timestamp):
    value = utc_datetime(timestamp)
    return value.date() if value else None


def fetch_games(client_id, client_secret, limit):
    token = access_token(client_id, client_secret)
    headers = {"Client-ID": client_id, "Authorization": f"Bearer {token}", "Accept": "application/json"}
    endpoint = "https://api.igdb.com/v4/games"
    now = int(time.time())
    upcoming_count = limit // 4
    upcoming = []
    if upcoming_count:
        upcoming = request_json("IGDB", Request(
            endpoint,
            data=(f"fields {FIELDS}; where first_release_date >= {now}; "
                  f"sort first_release_date asc; limit {upcoming_count};").encode(),
            headers=headers,
        ))
        if not isinstance(upcoming, list):
            raise IGDBError("IGDB did not return an upcoming game list.")
        time.sleep(0.3)

    released = request_json("IGDB", Request(
        endpoint,
        data=(f"fields {FIELDS}; where first_release_date < {now} & total_rating_count != null; "
              f"sort total_rating_count desc; limit {limit - len(upcoming)};").encode(),
        headers=headers,
    ))
    if not isinstance(released, list):
        raise IGDBError("IGDB did not return a released game list.")
    return released + upcoming

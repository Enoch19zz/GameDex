import io
import os
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError
from urllib.request import Request

from sqlalchemy import func, select

from app.database import create_database_engine
from app.models import Game, GameCompany, GamePlatform, ReleaseDate, Screenshot
from app.services.igdb import IGDBError, request_json
from app.services.import_games import import_games


class IGDBTests(unittest.TestCase):
    @patch("app.services.igdb.time.sleep")
    @patch("app.services.igdb.urlopen")
    def test_retries_rate_limit(self, urlopen, sleep):
        request = Request("https://api.igdb.com/v4/games")
        limited = HTTPError(request.full_url, 429, "Rate limited", {"Retry-After": "2"}, io.BytesIO())
        success = MagicMock()
        success.__enter__.return_value = io.BytesIO(b'[{"id": 1}]')
        urlopen.side_effect = [limited, success]

        self.assertEqual(request_json("IGDB", request), [{"id": 1}])
        sleep.assert_called_once_with(2)

    @patch("app.services.igdb.urlopen")
    def test_auth_error_is_reported_without_request_details(self, urlopen):
        request = Request("https://id.twitch.tv/oauth2/token", data=b"client_secret=example")
        urlopen.side_effect = HTTPError(request.full_url, 401, "Unauthorized", {}, io.BytesIO())

        with self.assertRaisesRegex(IGDBError, "^Twitch OAuth returned HTTP 401"):
            request_json("Twitch OAuth", request)
        urlopen.assert_called_once()


@unittest.skipUnless(os.getenv("GAMEATLAS_TEST_DATABASE") == "1", "requires disposable PostgreSQL")
class ImportTests(unittest.TestCase):
    def test_repeat_import_refreshes_records_and_rolls_back_bad_batch(self):
        engine = create_database_engine()
        self.addCleanup(engine.dispose)
        game = {
            "id": 101,
            "name": " Sample game ",
            "platforms": [{"id": 201, "name": "PC"}],
            "genres": [{"id": 301, "name": "Adventure"}],
            "involved_companies": [
                {"company": {"id": 401, "name": "Sample studio"}, "developer": True},
                {"company": {"id": 401, "name": "Sample studio"}, "publisher": True},
            ],
            "release_dates": [{"id": 501, "human": "TBD"}],
            "screenshots": [{"id": 601, "image_id": "sample"}],
        }
        self.assertEqual(import_games(engine, [game, game]), 1)
        with engine.connect() as connection:
            first = connection.execute(select(Game.__table__)).one()
            roles = connection.execute(select(GameCompany.__table__)).one()
            release = connection.execute(select(ReleaseDate.__table__)).one()
            self.assertEqual(first.name, "Sample game")
            self.assertTrue(roles.developer and roles.publisher)
            self.assertIsNone(release.release_date)

        game.update(name="Updated game", platforms=[], screenshots=[])
        self.assertEqual(import_games(engine, [game]), 1)
        with self.assertRaises(KeyError):
            import_games(engine, [{**game, "name": "Rolled back"}, {"id": 102}])

        with engine.connect() as connection:
            updated = connection.execute(select(Game.__table__)).one()
            self.assertEqual(updated.name, "Updated game")
            self.assertEqual(updated.id, first.id)
            self.assertEqual(updated.created_at, first.created_at)
            self.assertGreater(updated.updated_at, first.updated_at)
            self.assertEqual(connection.scalar(select(func.count()).select_from(GamePlatform)), 0)
            self.assertEqual(connection.scalar(select(func.count()).select_from(Screenshot)), 0)
            self.assertEqual(connection.scalar(select(func.count()).select_from(ReleaseDate)), 1)

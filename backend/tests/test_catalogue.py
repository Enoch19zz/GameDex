from contextlib import ExitStack
from datetime import date, datetime, time, timedelta, timezone
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.main import app
from app.models import Game
from app.routers.catalogue import catalogue_engine
from app.services.import_games import import_games

TODAY = date(2026, 1, 15)


def timestamp(day):
    return int(datetime.combine(day, time.min, timezone.utc).timestamp())


class RequestTests(unittest.TestCase):
    def test_health_works_without_database(self):
        with TestClient(app) as client, patch(
            "app.routers.catalogue.catalogue_engine", side_effect=ValueError("Missing database URL")
        ):
            self.assertEqual(client.get("/api/health").json(), {"status": "ok"})
            response = client.get("/api/games")
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"detail": "Catalogue database is unavailable."})


@unittest.skipUnless(os.getenv("GAMEATLAS_TEST_DATABASE") == "1", "requires disposable PostgreSQL")
class CatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        engine = catalogue_engine()
        pc = {"id": 802, "name": "Phase 3 PC"}
        console = {"id": 803, "name": "Phase 3 Console"}
        genre = {"id": 804, "name": "Phase 3 Adventure"}
        games = [
            {
                "id": 901, "name": "Alpha 100%", "summary": "Sample description",
                "cover": {"image_id": "sample_cover"}, "total_rating": 90, "total_rating_count": 12,
                "first_release_date": timestamp(TODAY - timedelta(days=10)),
                "platforms": [pc, console], "genres": [genre],
                "release_dates": [{"id": 805, "platform": pc, "date": timestamp(TODAY - timedelta(days=10))},
                                  {"id": 806, "platform": console, "date": timestamp(TODAY + timedelta(days=3)),
                                   "date_format": {"format": "YYYYMM"}, "human": "Jan 2026"},
                                  {"id": 810, "platform": console, "date": timestamp(TODAY + timedelta(days=4)),
                                   "date_format": {"format": "YYYYMMDD"}, "human": "Jan 19, 2026"}],
                "involved_companies": [{"company": {"id": 807, "name": "Sample studio"}, "developer": True}],
                "screenshots": [{"id": 808, "image_id": "sample_screen"}],
            },
            {
                "id": 902, "name": "Beta", "platforms": [pc],
                "first_release_date": timestamp(TODAY + timedelta(days=1)), "total_rating": 75,
            },
            {
                "id": 903, "name": "Gamma", "platforms": [pc],
                "release_dates": [{"id": 809, "platform": pc, "human": "TBD"}],
            },
        ]
        import_games(engine, games)

        def remove_fixtures():
            with engine.begin() as connection:
                connection.execute(delete(Game).where(Game.igdb_id.in_([game["id"] for game in games])))

        cls.addClassCleanup(remove_fixtures)
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        cls.client = stack.enter_context(TestClient(app))
        cls.pc_id = next(row["id"] for row in cls.client.get("/api/platforms").json() if row["name"] == pc["name"])
        cls.console_id = next(
            row["id"] for row in cls.client.get("/api/platforms").json() if row["name"] == console["name"]
        )
        cls.genre_id = next(row["id"] for row in cls.client.get("/api/genres").json() if row["name"] == genre["name"])

    def test_search_filters_and_literal_wildcards(self):
        response = self.client.get("/api/games", params={
            "search": " ALPHA 100% ", "platform_id": self.pc_id, "genre_id": self.genre_id,
            "release_year": TODAY.year,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual([game["name"] for game in response.json()["items"]], ["Alpha 100%"])
        self.assertEqual(self.client.get("/api/games", params={"search": "%"}).json()["total"], 1)
        self.assertEqual(self.client.get("/api/games", params={"search": "_"}).json()["total"], 0)

    def test_sort_pagination_and_validation(self):
        params = {"sort": "rating", "order": "asc", "page_size": 1}
        for page, name in enumerate(("Beta", "Alpha 100%", "Gamma"), start=1):
            result = self.client.get("/api/games", params={**params, "page": page}).json()
            self.assertEqual(result["total"], 3)
            self.assertEqual(result["items"][0]["name"], name)
        self.assertEqual(self.client.get("/api/games?page=999").json()["items"], [])
        for query in ("page=0", "page_size=101", "sort=unknown", "release_year=0", "platform_id=0"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(f"/api/games?{query}").status_code, 422)

    def test_detail_with_metadata_and_missing_game(self):
        game_id = self.client.get("/api/games?search=alpha").json()["items"][0]["id"]
        response = self.client.get(f"/api/games/{game_id}")
        self.assertEqual(response.status_code, 200)
        game = response.json()
        self.assertTrue(game["cover_url"].endswith("/sample_cover.jpg"))
        self.assertTrue(game["screenshots"][0].endswith("/sample_screen.jpg"))
        self.assertTrue(game["companies"][0]["developer"])
        self.assertEqual(len(game["release_dates"]), 3)
        self.assertEqual(game["genres"][0]["id"], self.genre_id)
        self.assertEqual(self.client.get("/api/games/2147483647").status_code, 404)
        self.assertEqual(self.client.get("/api/games/0").status_code, 422)

    @patch("app.routers.catalogue.today_utc", return_value=TODAY)
    def test_popular_recent_and_platform_specific_upcoming(self, _today):
        for path in ("popular", "recent"):
            self.assertEqual(self.client.get(f"/api/games/{path}").json()["items"][0]["name"], "Alpha 100%")
        upcoming = self.client.get("/api/games/upcoming").json()["items"]
        self.assertEqual([game["name"] for game in upcoming], ["Beta", "Alpha 100%", "Gamma"])
        self.assertIsNone(upcoming[-1]["upcoming_release_date"])
        pc = self.client.get("/api/games/upcoming", params={
            "platform_id": self.pc_id, "include_undated": False,
        }).json()["items"]
        self.assertEqual([game["name"] for game in pc], ["Beta"])
        console = self.client.get("/api/games/upcoming", params={"platform_id": self.console_id}).json()["items"]
        self.assertEqual([game["name"] for game in console], ["Alpha 100%"])
        self.assertEqual(console[0]["upcoming_date_format"], "YYYYMM")
        self.assertEqual(console[0]["upcoming_date_label"], "Jan 2026")

    @patch("app.routers.catalogue.today_utc", return_value=TODAY)
    def test_monthly_calendar_lists_specific_dates_and_filters_by_platform(self, _today):
        response = self.client.get("/api/games/upcoming/calendar", params={"month": "2026-01-01"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [(game["name"], game["release_date"]) for game in response.json()],
            [("Beta", "2026-01-16"), ("Alpha 100%", "2026-01-19")],
        )
        console = self.client.get("/api/games/upcoming/calendar", params={
            "month": "2026-01-01", "platform_id": self.console_id,
        })
        self.assertEqual([item["release_date"] for item in console.json()], ["2026-01-19"])
        self.assertEqual(self.client.get("/api/games/upcoming/calendar?month=2026-01-15").status_code, 422)

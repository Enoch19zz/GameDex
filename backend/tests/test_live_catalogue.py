import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.igdb import IGDBError


class LiveCatalogueTests(unittest.TestCase):
    @patch("app.services.live_catalogue.live_query")
    def test_title_platform_genre_year_and_pagination_share_the_same_filter(self, query):
        query.side_effect = [
            {"count": 27},
            [{"id": 123456, "name": "Example game"}],
        ]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games", params={
                "search": 'Example";Game', "platform_id": 130, "genre_id": 31,
                "release_year": 2020, "sort": "rating", "order": "desc", "page": 2,
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 27)
        self.assertEqual(response.json()["items"][0]["id"], 123456)

        (count_endpoint, where), (games_endpoint, body) = [call.args for call in query.call_args_list]
        self.assertEqual(count_endpoint, "games/count")
        self.assertEqual(games_endpoint, "games")
        self.assertIn('name ~ *"Example  Game"*', where)
        self.assertIn("platforms = [130] & genres = [31]", where)
        self.assertIn("first_release_date >= 1577836800 & first_release_date < 1609459200", where)
        self.assertIn(where, body)
        self.assertIn("sort total_rating desc; limit 20; offset 20;", body)

    @patch("app.services.live_catalogue.live_query")
    def test_pokemon_spelling_matches_accented_and_unaccented_titles(self, query):
        with TestClient(app) as client:
            for title in ("Pokemon Scarlet", "Pokémon Scarlet"):
                query.side_effect = [{"count": 1}, [{"id": 191931, "name": "Pokémon Scarlet"}]]
                query.reset_mock()
                response = client.get("/api/igdb/games", params={"search": title, "platform_id": 130})
                self.assertEqual(response.json()["items"][0]["name"], "Pokémon Scarlet")
                where = query.call_args_list[0].args[1]
                self.assertIn(
                    '(name ~ *"pokemon Scarlet"* | name ~ *"pokémon Scarlet"*) & platforms = [130]',
                    where,
                )

    @patch("app.services.live_catalogue.live_query")
    def test_developer_matches_only_games_the_company_developed(self, query):
        query.side_effect = [
            [{"developed": [22, 11]}, {"developed": [22]}],
            {"count": 1},
            [{"id": 22, "name": "Example game"}],
        ]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games", params={
                "search": "Example", "developer": "Example Studio", "platform_id": 130,
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"][0]["id"], 22)
        (endpoint, company_query), (_, filters), (_, results) = [call.args for call in query.call_args_list]
        self.assertEqual(endpoint, "companies")
        self.assertIn('name ~ *"Example Studio"* & developed != null', company_query)
        self.assertIn("platforms = [130] & id = (11,22)", filters)
        self.assertIn(filters, results)

    @patch("app.services.live_catalogue.live_query")
    def test_facets_cover_later_pages_and_separate_publisher_and_developer_credits(self, query):
        game = {
            "first_release_date": 1640995200,
            "platforms": [{"id": 130, "name": "Nintendo Switch"}],
            "game_type": {"id": 0, "type": "Main Game"},
            "genres": [{"id": 31, "name": "Adventure"}],
            "involved_companies": [
                {"company": {"id": 1617, "name": "Game Freak"}, "developer": True},
                {"company": {"id": 2, "name": "Example publisher"}, "publisher": True},
            ],
        }
        query.side_effect = [
            [{"id": number, **game} for number in range(1, 501)],
            [{"id": 501, "first_release_date": 1672531200, "genres": [{"id": 12, "name": "Role-playing (RPG)"}]}],
        ]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games/facets", params={"search": "Pokemon"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "platforms": [{"id": 130, "name": "Nintendo Switch"}],
            "genres": [{"id": 31, "name": "Adventure"}, {"id": 12, "name": "Role-playing (RPG)"}],
            "developers": [{"id": 1617, "name": "Game Freak"}],
            "game_types": [{"id": 0, "name": "Main Game"}],
            "publishers": [{"id": 2, "name": "Example publisher"}],
            "release_years": [2023, 2022],
        })
        self.assertIn("where id > 500", query.call_args_list[1].args[1])

    @patch("app.services.live_catalogue.live_query")
    def test_checkboxes_combine_choices_within_and_across_groups(self, query):
        query.side_effect = [
            [{"developed": [11, 22]}],
            {"count": 0},
        ]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games", params=[
                ("search", "Example"), ("platform_id", 130), ("platform_id", 508),
                ("genre_id", 31), ("developer_id", 1617), ("developer_id", 99), ("game_type_id", 0),
            ])
        self.assertEqual(response.status_code, 200)
        self.assertIn("where id = (99,1617)", query.call_args_list[0].args[1])
        self.assertIn("platforms = (130,508) & genres = [31] & game_type = (0) & id = (11,22)", query.call_args_list[1].args[1])

    @patch("app.services.live_catalogue.live_query")
    def test_selected_publishers_and_year_use_published_games_and_date_bounds(self, query):
        query.side_effect = [
            [{"published": [2, 5]}, {"published": [5, 8]}],
            {"count": 1},
            [{"id": 5, "name": "Example 2022"}],
        ]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games", params=[
                ("search", "Example"), ("publisher_id", 7), ("publisher_id", 8), ("release_year", 2022),
            ])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"][0]["id"], 5)
        (endpoint, companies), (_, filters), (_, games) = [call.args for call in query.call_args_list]
        self.assertEqual(endpoint, "companies")
        self.assertIn("fields published; where id = (7,8)", companies)
        self.assertIn("first_release_date >= 1640995200 & first_release_date < 1672531200 & id = (2,5,8)", filters)
        self.assertIn(filters, games)

    @patch("app.services.live_catalogue.live_query")
    def test_live_detail_handles_missing_optional_fields_and_merges_credits(self, query):
        query.return_value = [{
            "id": 123456,
            "name": "Example game",
            "platforms": [{"id": 130, "name": "Nintendo Switch"}],
            "involved_companies": [
                {"company": {"id": 100, "name": "Studio"}, "developer": True},
                {"company": {"id": 100, "name": "Studio"}, "publisher": True},
            ],
        }]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games/123456")
            self.assertEqual(response.status_code, 200)
            self.assertIsNone(response.json()["cover_url"])
            self.assertEqual(response.json()["platforms"][0]["id"], 130)
            self.assertEqual(len(response.json()["companies"]), 1)
            self.assertTrue(response.json()["companies"][0]["developer"])
            self.assertTrue(response.json()["companies"][0]["publisher"])
            query.return_value = []
            self.assertEqual(client.get("/api/igdb/games/1").status_code, 404)

    @patch("app.services.live_catalogue.live_query")
    def test_game_links_only_include_official_websites_and_storefronts(self, query):
        query.return_value = [{"id": 123456, "websites": [
            {"type": {"type": "Steam"}, "url": "https://store.steampowered.com/app/620"},
            {"type": {"type": "Official Website"}, "url": "http://example.com"},
            {"type": {"type": "Official Website"}, "url": "javascript:bad()"},
            {"type": {"type": "Community Wiki"}, "url": "https://example.org/wiki"},
        ]}]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games/123456/links")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [
            {"label": "Official website", "url": "http://example.com"},
            {"label": "Steam", "url": "https://store.steampowered.com/app/620"},
        ])

    @patch("app.services.live_catalogue.live_query")
    def test_extras_include_modes_related_games_and_valid_trailers(self, query):
        expansion = {"id": 2, "name": "Expansion"}
        query.return_value = [{
            "id": 1, "game_modes": [{"id": 10, "name": "Multiplayer"}],
            "expansions": [expansion], "dlcs": [expansion],
            "similar_games": [{"id": 5, "name": "Similar game", "cover": {"image_id": "cover"}}],
            "age_ratings": [{"organization": {"name": "ESRB"}, "rating_category": {"rating": "E"}}],
            "language_supports": [
                {"language": {"name": "English"}, "language_support_type": {"name": "Interface"}},
                {"language": {"name": "English"}, "language_support_type": {"name": "Subtitles"}},
            ],
            "videos": [
                {"name": "Launch Trailer", "video_id": "abcde123456"},
                {"name": "Trailer", "video_id": "invalid"},
                {"name": "Tutorial", "video_id": "abcde654321"},
            ],
        }]
        with TestClient(app) as client:
            response = client.get("/api/igdb/games/1/extras")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "game_modes": [{"id": 10, "name": "Multiplayer"}],
            "expansions": [expansion],
            "similar_games": [{
                "id": 5, "name": "Similar game",
                "cover_url": "https://images.igdb.com/igdb/image/upload/t_cover_big/cover.jpg",
            }],
            "age_ratings": [{"organization": "ESRB", "rating": "E"}],
            "supported_languages": [{"language": "English", "support_types": ["Interface", "Subtitles"]}],
            "trailers": [{"title": "Launch Trailer", "video_id": "abcde123456"}],
            "links": [],
        })

    @patch("app.services.live_catalogue.live_query", side_effect=IGDBError("Provider credentials failed"))
    def test_igdb_error_has_a_generic_message(self, _query):
        with TestClient(app) as client:
            response = client.get("/api/igdb/games?search=Example")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"detail": "Live IGDB search is temporarily unavailable."})

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.recommendations import ModelUnavailable, SearchCriteria, ground_criteria


class AskTests(unittest.TestCase):
    def test_model_cannot_add_unmentioned_filters(self):
        criteria = SearchCriteria(
            game_title="Pokémon", platform="Nintendo Switch", genres=["Action", "Adventure", "Role-playing"],
            language="French", language_type="audio", unsupported=["price"],
        )
        self.assertEqual(ground_criteria("find pokemon game", criteria), SearchCriteria(game_title="Pokémon"))

    def test_explicit_aliases_and_language_support_are_preserved(self):
        criteria = SearchCriteria(
            similar_to="Pokémon Scarlet", platform="Nintendo Switch",
            genres=["Role-playing (RPG)", "Turn-based strategy (TBS)"],
            language="English", language_type="audio",
        )
        question = "I liked Pokemon Scarlet. Find a turn-based RPG on Switch with an English interface."
        self.assertEqual(
            ground_criteria(question, criteria),
            criteria.model_copy(update={"language_type": "interface"}),
        )

    @patch("app.services.recommendations.rows")
    @patch("app.services.recommendations.filter_options")
    @patch("app.routers.ask.interpret")
    def test_only_verified_interface_matches_are_returned(self, interpret, options, rows):
        interpret.return_value = SearchCriteria(platform="Switch", language="English", language_type="interface")
        options.return_value = [{"id": 130, "name": "Nintendo Switch"}]
        rows.return_value = [
            {"id": 1, "name": "Audio only", "language_supports": [
                {"language": {"name": "English"}, "language_support_type": {"name": "Audio"}},
            ]},
            {"id": 2, "name": "Interface match", "language_supports": [
                {"language": {"name": "English (UK)"}, "language_support_type": {"name": "Interface"}},
            ]},
            {"id": 3, "name": "Unknown languages"},
        ]
        with TestClient(app) as client:
            response = client.post("/api/ask", json={"question": "Switch games with an English interface"})
        self.assertEqual(response.status_code, 200)
        games = response.json()["items"]
        self.assertEqual([game["id"] for game in games], [2])
        self.assertEqual(games[0]["reasons"], ["Nintendo Switch", "English (UK) (interface)"])
        self.assertIn("platforms = [130]", rows.call_args.args[1])
        interpret.assert_called_once()

    @patch("app.routers.ask.interpret", side_effect=ModelUnavailable("Local model unavailable."))
    def test_unavailable_model_returns_an_actionable_error(self, _interpret):
        with TestClient(app) as client:
            response = client.post("/api/ask", json={"question": "Recommend a game"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "Local model unavailable.")

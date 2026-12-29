import json
from pathlib import Path
from typing import Dict, Optional


class EloSystem:
    """Manages persistent Elo ratings and Stockfish difficulty scaling."""

    def __init__(self, storage_path: Optional[Path] = None, default_rating: int = 1200):
        self.storage_path = storage_path or (Path(__file__).resolve().parent / "elo_data.json")
        self.default_rating = default_rating
        self.data: Dict[str, object] = self._load()

    def _default_data(self) -> Dict[str, object]:
        return {
            "player_elo": self.default_rating,
            "ai_elo": 1500,
            "games_played": 0,
            "wins": 0,
            "losses": 0,
            "draws": 0,
        }

    def _load(self) -> Dict[str, object]:
        if not self.storage_path.exists():
            return self._default_data()
        try:
            loaded = json.loads(self.storage_path.read_text(encoding="utf-8"))
            base = self._default_data()
            base.update(loaded)
            return base
        except (OSError, json.JSONDecodeError):
            return self._default_data()

    def save(self) -> None:
        self.storage_path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    @property
    def player_elo(self) -> int:
        return int(self.data["player_elo"])

    @property
    def ai_elo(self) -> int:
        return int(self.data["ai_elo"])

    def expected_score(self, rating_a: float, rating_b: float) -> float:
        return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))

    def _k_factor(self, rating: int, games_played: int) -> int:
        if games_played < 15:
            return 40
        if rating < 2000:
            return 20
        return 10

    def stockfish_skill_for_player(self) -> int:
        scaled = round((self.player_elo - 600) / 90)
        return max(0, min(20, scaled))

    def record_result(
        self,
        player_score: float,
        opponent_elo: int,
        update_ai_elo: bool = False,
    ) -> int:
        player_elo = self.player_elo
        games = int(self.data["games_played"])
        k_player = self._k_factor(player_elo, games)
        expected = self.expected_score(player_elo, opponent_elo)
        delta_player = round(k_player * (player_score - expected))

        self.data["player_elo"] = max(100, player_elo + delta_player)
        self.data["games_played"] = games + 1

        if player_score >= 0.99:
            self.data["wins"] = int(self.data["wins"]) + 1
        elif player_score <= 0.01:
            self.data["losses"] = int(self.data["losses"]) + 1
        else:
            self.data["draws"] = int(self.data["draws"]) + 1

        if update_ai_elo:
            ai_score = 1.0 - player_score
            expected_ai = self.expected_score(opponent_elo, player_elo)
            delta_ai = round(16 * (ai_score - expected_ai))
            self.data["ai_elo"] = max(400, opponent_elo + delta_ai)

        self.save()
        return delta_player
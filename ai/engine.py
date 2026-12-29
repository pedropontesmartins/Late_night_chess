from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

import chess
import chess.engine


@dataclass(frozen=True)
class DifficultyPreset:
    label: str
    skill_level: int
    think_time: float
    description: str


AI_DIFFICULTIES: Dict[str, DifficultyPreset] = {
    "beginner": DifficultyPreset("Beginner", 0, 0.10, "A relaxed first opponent"),
    "easy": DifficultyPreset("Easy", 3, 0.14, "Good for learning the basics"),
    "balanced": DifficultyPreset("Balanced", 7, 0.20, "A fair everyday challenge"),
    "hard": DifficultyPreset("Hard", 13, 0.35, "A sharp, experienced opponent"),
    "expert": DifficultyPreset("Expert", 20, 0.60, "The strongest setting, with more thought"),
}


class StockfishEngine:
    def __init__(
        self,
        engine_path: Optional[Path] = None,
        skill_level: int = 10,
        think_time: float = 0.25,
    ):
        default_path = Path(__file__).resolve().parent / "stockfish.exe"
        if engine_path is None and default_path.is_dir():
            extracted_binaries = sorted(default_path.glob("stockfish*.exe"))
            if len(extracted_binaries) == 1:
                default_path = extracted_binaries[0]
        self.engine_path = Path(engine_path) if engine_path else default_path
        self.skill_level = max(0, min(20, skill_level))
        self.think_time = think_time
        self._engine: Optional[chess.engine.SimpleEngine] = None

    def start(self) -> None:
        if self._engine is not None:
            return
        if not self.engine_path.is_file():
            raise FileNotFoundError(
                f"Stockfish binary not found at: {self.engine_path}\n"
                "Place stockfish.exe inside the ai/ folder."
            )
        if self.engine_path.stat().st_size == 0:
            raise ValueError(
                f"Stockfish binary is empty: {self.engine_path}\n"
                "Replace it with the extracted Windows Stockfish executable."
            )
        self._engine = chess.engine.SimpleEngine.popen_uci(str(self.engine_path))
        if "Skill Level" in self._engine.options:
            self._engine.configure({"Skill Level": self.skill_level})

    def set_skill_level(self, skill_level: int) -> None:
        self.skill_level = max(0, min(20, skill_level))
        if self._engine is not None and "Skill Level" in self._engine.options:
            self._engine.configure({"Skill Level": self.skill_level})

    def get_best_move(self, board: chess.Board) -> Optional[chess.Move]:
        if board.is_game_over():
            return None
        if self._engine is None:
            self.start()
        assert self._engine is not None
        result = self._engine.play(board, chess.engine.Limit(time=self.think_time))
        return result.move

    def close(self) -> None:
        if self._engine is not None:
            try:
                self._engine.quit()
            finally:
                self._engine = None
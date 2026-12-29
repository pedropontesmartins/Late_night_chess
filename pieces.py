from dataclasses import dataclass
from typing import Optional

import chess


PIECE_NAMES = {
    chess.PAWN: "Pawn",
    chess.KNIGHT: "Knight",
    chess.BISHOP: "Bishop",
    chess.ROOK: "Rook",
    chess.QUEEN: "Queen",
    chess.KING: "King",
}

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}

FALLBACK_GLYPHS = {
    (chess.WHITE, chess.KING): "♔",
    (chess.WHITE, chess.QUEEN): "♕",
    (chess.WHITE, chess.ROOK): "♖",
    (chess.WHITE, chess.BISHOP): "♗",
    (chess.WHITE, chess.KNIGHT): "♘",
    (chess.WHITE, chess.PAWN): "♙",
    (chess.BLACK, chess.KING): "♚",
    (chess.BLACK, chess.QUEEN): "♛",
    (chess.BLACK, chess.ROOK): "♜",
    (chess.BLACK, chess.BISHOP): "♝",
    (chess.BLACK, chess.KNIGHT): "♞",
    (chess.BLACK, chess.PAWN): "♟",
}


@dataclass(frozen=True)
class PieceInfo:
    piece_type: chess.PieceType
    color: chess.Color

    @property
    def code(self) -> str:
        color_prefix = "w" if self.color == chess.WHITE else "b"
        symbol = chess.piece_symbol(self.piece_type).upper()
        return f"{color_prefix}{symbol}"

    @property
    def name(self) -> str:
        side = "White" if self.color == chess.WHITE else "Black"
        return f"{side} {PIECE_NAMES[self.piece_type]}"

    @property
    def value(self) -> int:
        return PIECE_VALUES[self.piece_type]

    @property
    def glyph(self) -> str:
        return FALLBACK_GLYPHS[(self.color, self.piece_type)]

    @classmethod
    def from_chess_piece(cls, piece: Optional[chess.Piece]) -> Optional["PieceInfo"]:
        if piece is None:
            return None
        return cls(piece_type=piece.piece_type, color=piece.color)
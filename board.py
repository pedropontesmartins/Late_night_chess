from typing import List, Optional

import chess

from pieces import PieceInfo


class ChessBoard:
    def __init__(self, fen: Optional[str] = None):
        self.board = chess.Board(fen) if fen else chess.Board()

    def reset(self) -> None:
        self.board.reset()

    @property
    def turn(self) -> chess.Color:
        return self.board.turn

    @property
    def fen(self) -> str:
        return self.board.fen()

    @property
    def last_move(self) -> Optional[chess.Move]:
        return self.board.peek() if self.board.move_stack else None

    def get_piece_at(self, square: int) -> Optional[PieceInfo]:
        return PieceInfo.from_chess_piece(self.board.piece_at(square))

    def legal_moves_from(self, square: int) -> List[chess.Move]:
        return [move for move in self.board.legal_moves if move.from_square == square]

    def push_uci(self, uci_str: str) -> Optional[chess.Move]:
        try:
            move = chess.Move.from_uci(uci_str)
        except ValueError:
            return None

        if move not in self.board.legal_moves:
            promo_move = chess.Move(move.from_square, move.to_square, promotion=chess.QUEEN)
            if promo_move in self.board.legal_moves:
                move = promo_move
            else:
                return None

        self.board.push(move)
        return move

    def push_move(self, move: chess.Move) -> bool:
        if move not in self.board.legal_moves:
            promo_move = chess.Move(move.from_square, move.to_square, promotion=chess.QUEEN)
            if promo_move in self.board.legal_moves:
                move = promo_move
            else:
                return False
        self.board.push(move)
        return True

    def undo_move(self) -> bool:
        if not self.board.move_stack:
            return False
        self.board.pop()
        return True

    def is_in_check(self, color: Optional[chess.Color] = None) -> bool:
        target = self.board.turn if color is None else color
        if target == self.board.turn:
            return self.board.is_check()
        king_square = self.board.king(target)
        return king_square is not None and self.board.is_attacked_by(not target, king_square)

    def material_balance(self) -> int:
        total = 0
        for square in chess.SQUARES:
            piece = self.get_piece_at(square)
            if piece is None or piece.piece_type == chess.KING:
                continue
            if piece.color == chess.WHITE:
                total += piece.value
            else:
                total -= piece.value
        return total

    def status_message(self) -> str:
        if self.board.is_checkmate():
            winner = "Black" if self.board.turn == chess.WHITE else "White"
            return f"Checkmate! {winner} wins."
        if self.board.is_stalemate():
            return "Draw by stalemate."
        if self.board.is_insufficient_material():
            return "Draw by insufficient material."
        if self.board.can_claim_threefold_repetition() or self.board.is_repetition(3):
            return "Draw by repetition."
        if self.board.is_game_over():
            return "Game over (draw)."

        side = "White" if self.board.turn == chess.WHITE else "Black"
        check_suffix = " — CHECK!" if self.board.is_check() else ""
        return f"{side} to move{check_suffix}"

    def is_game_over(self) -> bool:
        return self.board.is_game_over()
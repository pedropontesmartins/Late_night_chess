from __future__ import annotations

import argparse
import sys
import threading
import time
from pathlib import Path
from typing import Dict, Optional, Set, Tuple

import chess
import chess.engine
import pygame

from ai.engine import AI_DIFFICULTIES, StockfishEngine
from board import ChessBoard
from controls import GameControls, MenuControls, keyboard_action
from elo import EloSystem
from network import NetworkClient
from server import ChessServer
from style import (
    ACCENT,
    BACKGROUND,
    BLACK_MATERIAL,
    BOARD_DARK,
    BOARD_LEFT,
    BOARD_LIGHT,
    BOARD_SIZE,
    BOARD_TOP,
    BORDER,
    CHECK,
    GAME_TITLE,
    LEGAL_MOVE,
    LAST_MOVE,
    NEGATIVE,
    PANEL_LEFT,
    PANEL_WIDTH,
    POSITIVE,
    SELECTED,
    SQ_SIZE,
    SURFACE,
    TEXT,
    TEXT_MUTED,
    WHITE_MATERIAL,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    PieceAnimation,
    draw_background,
    draw_card,
    draw_piece,
    draw_wrapped_text,
)


class ChessApp:
    def __init__(
        self,
        mode: str = "menu",
        host: str = "127.0.0.1",
        port: int = 5555,
        stockfish_path: Optional[Path] = None,
        difficulty: str = "balanced",
    ):
        if difficulty not in AI_DIFFICULTIES:
            raise ValueError(f"Unknown AI difficulty: {difficulty}")
        pygame.init()
        pygame.display.set_caption(GAME_TITLE)
        self.fullscreen = False
        self.display = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.screen = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_status = pygame.font.SysFont("consolas", 20, bold=True)
        self.font_info = pygame.font.SysFont("consolas", 16)
        self.font_small = pygame.font.SysFont("consolas", 13)
        self.font_glyph = pygame.font.SysFont("segoeuisymbol", 48)
        self.font_coordinates = pygame.font.SysFont("consolas", 11, bold=True)
        self.menu_fonts = {
            "emblem": pygame.font.SysFont("segoeuisymbol", 90),
            "hero": pygame.font.SysFont("consolas", 42, bold=True),
            "section": pygame.font.SysFont("consolas", 23, bold=True),
            "body": pygame.font.SysFont("consolas", 18),
            "button": pygame.font.SysFont("consolas", 17, bold=True),
            "small": pygame.font.SysFont("consolas", 13),
            "control": pygame.font.SysFont("consolas", 14, bold=True),
            "tiny": pygame.font.SysFont("consolas", 11),
        }

        self.mode = mode
        self.difficulty_id = difficulty
        self.screen_state = "menu" if mode == "menu" else "game"
        self.elo = EloSystem()
        self.last_elo_delta: Optional[int] = None
        self._game_scored = False

        self.game = ChessBoard()
        self.selected_sq: Optional[int] = None
        self.legal_targets: Set[int] = set()
        self.status_text = self.game.status_message()
        self.piece_images = self._load_piece_images()
        self.move_animation: Optional[PieceAnimation] = None
        self.menu_controls = MenuControls()
        self.game_controls = GameControls()

        self.engine: Optional[StockfishEngine] = None
        self.ai_color: chess.Color = chess.BLACK
        self._ai_thinking = False
        self._pending_ai_move: Optional[chess.Move] = None
        self._position_generation = 0

        self.net: Optional[NetworkClient] = None
        self.player_color: Optional[chess.Color] = None
        self.online_ready = False
        self.host = host
        self.port = port
        self.stockfish_path = stockfish_path

        if mode != "menu":
            self._activate_mode(mode)

    def _activate_mode(
        self,
        mode: str,
        difficulty_id: Optional[str] = None,
    ) -> None:
        if mode == "ai":
            selected_difficulty = difficulty_id or self.difficulty_id
            if selected_difficulty not in AI_DIFFICULTIES:
                raise ValueError(f"Unknown AI difficulty: {selected_difficulty}")
            self.difficulty_id = selected_difficulty

        self.mode = mode
        self.screen_state = "game"
        self.game.reset()
        self.selected_sq = None
        self.legal_targets.clear()
        self.move_animation = None
        self._pending_ai_move = None
        self._position_generation += 1
        self._game_scored = False
        self.status_text = self.game.status_message()

        if mode == "ai":
            preset = AI_DIFFICULTIES[self.difficulty_id]
            if self.engine is None:
                self.engine = StockfishEngine(
                    engine_path=self.stockfish_path,
                    skill_level=preset.skill_level,
                    think_time=preset.think_time,
                )
            else:
                self.engine.think_time = preset.think_time
                self.engine.set_skill_level(preset.skill_level)
            try:
                self.engine.start()
            except (OSError, ValueError, chess.engine.EngineError) as exc:
                self.status_text = str(exc).splitlines()[0]

        if mode == "online":
            self.online_ready = False
            self.net = NetworkClient(host=self.host, port=self.port)
            try:
                self.net.connect()
                self.status_text = "Connecting to server..."
            except OSError as exc:
                self.status_text = f"Connection failed: {exc}"

    def _load_piece_images(self) -> Dict[str, pygame.Surface]:
        images: Dict[str, pygame.Surface] = {}
        pieces_dir = Path(__file__).resolve().parent / "assets" / "pieces"
        codes = ["wP", "wN", "wB", "wR", "wQ", "wK", "bP", "bN", "bB", "bR", "bQ", "bK"]
        for code in codes:
            image_path = pieces_dir / f"{code}.png"
            if image_path.exists():
                surface = pygame.image.load(str(image_path)).convert_alpha()
                images[code] = pygame.transform.smoothscale(
                    surface,
                    (SQ_SIZE - 18, SQ_SIZE - 18),
                )
        return images

    def _pos_to_square(self, pos: Tuple[int, int]) -> Optional[int]:
        x, y = pos
        x -= BOARD_LEFT
        y -= BOARD_TOP
        if x < 0 or x >= BOARD_SIZE or y < 0 or y >= BOARD_SIZE:
            return None
        file_index = x // SQ_SIZE
        rank_from_top = y // SQ_SIZE
        rank_index = 7 - rank_from_top
        return chess.square(file_index, rank_index)

    def _square_to_rect(self, square: int) -> pygame.Rect:
        file_index = chess.square_file(square)
        rank_index = chess.square_rank(square)
        x = BOARD_LEFT + file_index * SQ_SIZE
        y = BOARD_TOP + (7 - rank_index) * SQ_SIZE
        return pygame.Rect(x, y, SQ_SIZE, SQ_SIZE)

    def _set_fullscreen(self, enabled: bool) -> None:
        if enabled == self.fullscreen:
            return
        if enabled:
            display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            display = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.display = display
        self.fullscreen = enabled

    def _logical_position(self, position: Tuple[int, int]) -> Tuple[int, int]:
        if not self.fullscreen:
            return position
        display_width, display_height = self.display.get_size()
        scale = min(
            display_width / WINDOW_WIDTH,
            display_height / WINDOW_HEIGHT,
        )
        offset_x = (display_width - WINDOW_WIDTH * scale) / 2
        offset_y = (display_height - WINDOW_HEIGHT * scale) / 2
        return (
            round((position[0] - offset_x) / scale),
            round((position[1] - offset_y) / scale),
        )

    def _present(self) -> None:
        if not self.fullscreen:
            self.display.blit(self.screen, (0, 0))
        else:
            display_width, display_height = self.display.get_size()
            scale = min(
                display_width / WINDOW_WIDTH,
                display_height / WINDOW_HEIGHT,
            )
            size = (
                round(WINDOW_WIDTH * scale),
                round(WINDOW_HEIGHT * scale),
            )
            scaled = pygame.transform.smoothscale(self.screen, size)
            self.display.fill(BACKGROUND)
            destination = (
                (display_width - size[0]) // 2,
                (display_height - size[1]) // 2,
            )
            self.display.blit(scaled, destination)
        pygame.display.flip()

    def _can_human_act(self) -> bool:
        if self.game.is_game_over():
            return False
        if self.mode == "local":
            return True
        if self.mode == "ai":
            return self.game.turn != self.ai_color and not self._ai_thinking
        if self.mode == "online":
            return (
                self.online_ready
                and self.player_color is not None
                and self.game.turn == self.player_color
            )
        return False

    def _evaluate_game_end_if_needed(self) -> None:
        if self._game_scored or not self.game.is_game_over():
            return
        if self.mode == "local":
            return

        board = self.game.board
        if board.is_checkmate():
            winner = chess.BLACK if board.turn == chess.WHITE else chess.WHITE
            if self.mode == "ai":
                human_color = not self.ai_color
                score = 1.0 if winner == human_color else 0.0
                self.last_elo_delta = self.elo.record_result(
                    score,
                    self.elo.ai_elo,
                    update_ai_elo=True,
                )
            elif self.mode == "online" and self.player_color is not None:
                score = 1.0 if winner == self.player_color else 0.0
                self.last_elo_delta = self.elo.record_result(
                    score,
                    1200,
                    update_ai_elo=False,
                )
        else:
            if self.mode == "ai":
                self.last_elo_delta = self.elo.record_result(
                    0.5,
                    self.elo.ai_elo,
                    update_ai_elo=True,
                )
            elif self.mode == "online" and self.player_color is not None:
                self.last_elo_delta = self.elo.record_result(
                    0.5,
                    1200,
                    update_ai_elo=False,
                )
        self._game_scored = True

    def _commit_move(self, move: chess.Move, broadcast: bool = True) -> bool:
        moving_piece = self.game.get_piece_at(move.from_square)
        if not self.game.push_move(move):
            return False
        animated_piece = self.game.get_piece_at(move.to_square) or moving_piece
        if moving_piece is not None and animated_piece is not None:
            self.move_animation = PieceAnimation(
                from_square=move.from_square,
                to_square=move.to_square,
                piece=animated_piece,
                started_at=time.monotonic(),
            )
        self.selected_sq = None
        self.legal_targets.clear()
        self.status_text = self.game.status_message()
        self._evaluate_game_end_if_needed()

        if broadcast and self.mode == "online" and self.net and self.net.connected:
            self.net.send_move(move.uci())

        if (
            self.mode == "ai"
            and not self.game.is_game_over()
            and self.game.turn == self.ai_color
        ):
            self._trigger_ai_move()
        return True

    def _trigger_ai_move(self) -> None:
        if self.engine is None or self._ai_thinking:
            return
        self._ai_thinking = True
        fen_snapshot = self.game.fen
        generation = self._position_generation

        def worker() -> None:
            temp_board = chess.Board(fen_snapshot)
            try:
                move = self.engine.get_best_move(temp_board)
                if generation == self._position_generation:
                    self._pending_ai_move = move
            except Exception as exc:
                if generation == self._position_generation:
                    self._pending_ai_move = None
                    self.status_text = f"AI error: {exc}"
            finally:
                self._ai_thinking = False

        threading.Thread(target=worker, daemon=True).start()

    def _handle_click(self, pos: Tuple[int, int]) -> None:
        if not self._can_human_act():
            return
        square = self._pos_to_square(pos)
        if square is None:
            return

        if self.selected_sq is not None and square in self.legal_targets:
            self._commit_move(chess.Move(self.selected_sq, square), broadcast=True)
            return

        piece = self.game.get_piece_at(square)
        if piece is not None and piece.color == self.game.turn:
            self.selected_sq = square
            self.legal_targets = {
                move.to_square for move in self.game.legal_moves_from(square)
            }
        else:
            self.selected_sq = None
            self.legal_targets.clear()

    def _poll_network(self) -> None:
        if self.mode != "online" or not self.net:
            return
        for message in self.net.poll_messages():
            message_type = message.get("type")
            if message_type == "welcome":
                color = message.get("color", "white")
                self.player_color = chess.WHITE if color == "white" else chess.BLACK
                self.online_ready = False
                self.status_text = f"Connected as {color.capitalize()}. Waiting..."
            elif message_type == "start":
                self.online_ready = True
                self.status_text = self.game.status_message()
            elif message_type == "move":
                try:
                    move = chess.Move.from_uci(message.get("uci", ""))
                except (TypeError, ValueError):
                    continue
                self._commit_move(move, broadcast=False)
            elif message_type == "reset":
                self._reset_game(broadcast=False)
            elif message_type in ("opponent_disconnected", "disconnected"):
                self.online_ready = False
                self.status_text = "Opponent disconnected."
            elif message_type == "error":
                self.online_ready = False
                self.status_text = message.get("message", "Server error.")

    def _reset_game(self, broadcast: bool = True) -> None:
        self.game.reset()
        self.selected_sq = None
        self.legal_targets.clear()
        self._pending_ai_move = None
        self.move_animation = None
        self._position_generation += 1
        self._game_scored = False
        self.status_text = self.game.status_message()

        if self.mode == "ai" and self.engine is not None:
            preset = AI_DIFFICULTIES[self.difficulty_id]
            self.engine.set_skill_level(preset.skill_level)
            self.engine.think_time = preset.think_time

        if broadcast and self.mode == "online" and self.net and self.net.connected:
            self.net.send_reset()

    def _show_menu(self) -> None:
        self._position_generation += 1
        self._pending_ai_move = None
        self.move_animation = None
        self.selected_sq = None
        self.legal_targets.clear()
        if self.net is not None:
            self.net.close()
            self.net = None
        self.player_color = None
        self.online_ready = False
        self.mode = "menu"
        self.screen_state = "menu"
        self.menu_controls.show_main()

    def _undo_move(self) -> None:
        if not self.game.undo_move():
            return
        if self.mode == "ai" and self.game.turn == self.ai_color:
            self.game.undo_move()
        self._position_generation += 1
        self._pending_ai_move = None
        self.move_animation = None
        self.selected_sq = None
        self.legal_targets.clear()
        self.status_text = self.game.status_message()

    def _draw_board(self) -> None:
        outer_rect = pygame.Rect(
            BOARD_LEFT - 4,
            BOARD_TOP - 4,
            BOARD_SIZE + 8,
            BOARD_SIZE + 8,
        )
        draw_card(self.screen, outer_rect, fill=SURFACE)

        animation = self.move_animation
        if animation is not None and animation.progress() >= 1.0:
            self.move_animation = None
            animation = None

        last_move = self.game.last_move
        in_check = self.game.is_in_check()
        checked_king_square = self.game.board.king(self.game.turn) if in_check else None

        for square in range(64):
            rect = self._square_to_rect(square)
            file_index = chess.square_file(square)
            rank_index = chess.square_rank(square)
            is_light = (file_index + rank_index) % 2 == 1
            color = BOARD_LIGHT if is_light else BOARD_DARK

            if last_move and square in (last_move.from_square, last_move.to_square):
                color = LAST_MOVE
            if square == self.selected_sq:
                color = SELECTED
            if checked_king_square is not None and square == checked_king_square:
                color = CHECK

            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, BORDER, rect, width=1)

            if square in self.legal_targets:
                target_piece = self.game.get_piece_at(square)
                if target_piece is None:
                    pygame.draw.circle(self.screen, LEGAL_MOVE, rect.center, 8)
                else:
                    pygame.draw.circle(
                        self.screen,
                        LEGAL_MOVE,
                        rect.center,
                        SQ_SIZE // 2 - 7,
                        width=4,
                    )

            piece = self.game.get_piece_at(square)
            if piece is not None and not (
                animation is not None and square == animation.to_square
            ):
                image = self.piece_images.get(piece.code)
                draw_piece(
                    self.screen,
                    piece,
                    image,
                    self.font_glyph,
                    rect.center,
                )

        if animation is not None:
            start = self._square_to_rect(animation.from_square).center
            end = self._square_to_rect(animation.to_square).center
            center = animation.position(start, end)
            image = self.piece_images.get(animation.piece.code)
            draw_piece(
                self.screen,
                animation.piece,
                image,
                self.font_glyph,
                center,
            )

        for file_index in range(8):
            file_label = self.font_coordinates.render(
                chess.FILE_NAMES[file_index],
                True,
                (72, 91, 83),
            )
            rank_label = self.font_coordinates.render(
                str(file_index + 1),
                True,
                (72, 91, 83),
            )
            self.screen.blit(
                file_label,
                (
                    BOARD_LEFT + file_index * SQ_SIZE + 4,
                    BOARD_TOP + BOARD_SIZE - 15,
                ),
            )
            self.screen.blit(
                rank_label,
                (
                    BOARD_LEFT + 4,
                    BOARD_TOP + (7 - file_index) * SQ_SIZE + 3,
                ),
            )

    def _draw_material_scale(self, x: int, y: int, width: int) -> int:
        difference = self.game.material_balance()
        label = (
            "MATERIAL   EVEN"
            if difference == 0
            else f"MATERIAL   {'+' if difference > 0 else ''}{difference}"
        )
        self.screen.blit(self.font_small.render(label, True, TEXT_MUTED), (x, y))
        y += 23
        bar_height = 12
        clamped = max(-15, min(15, difference))
        white_ratio = 0.5 + (clamped / 30.0)
        white_width = int(width * white_ratio)
        pygame.draw.rect(
            self.screen,
            WHITE_MATERIAL,
            pygame.Rect(x, y, white_width, bar_height),
            border_top_left_radius=6,
            border_bottom_left_radius=6,
        )
        pygame.draw.rect(
            self.screen,
            BLACK_MATERIAL,
            pygame.Rect(x + white_width, y, width - white_width, bar_height),
            border_top_right_radius=6,
            border_bottom_right_radius=6,
        )
        return y + bar_height + 20

    def _draw_elo_box(self, x: int, y: int) -> int:
        heading = self.font_small.render("PLAYER RATING", True, TEXT_MUTED)
        self.screen.blit(heading, (x, y))
        y += 23
        rating = self.font_status.render(str(self.elo.player_elo), True, TEXT)
        self.screen.blit(rating, (x, y))
        y += 36
        wins = self.elo.data["wins"]
        losses = self.elo.data["losses"]
        draws = self.elo.data["draws"]
        self.screen.blit(
            self.font_small.render(
                f"{wins} WINS    {losses} LOSSES    {draws} DRAWS",
                True,
                TEXT_MUTED,
            ),
            (x, y),
        )
        y += 25

        if self.mode == "ai":
            self.screen.blit(
                self.font_small.render(
                    f"AI rating: ~{self.elo.ai_elo}",
                    True,
                    TEXT_MUTED,
                ),
                (x, y),
            )
            y += 23
            preset = AI_DIFFICULTIES[self.difficulty_id]
            self.screen.blit(
                self.font_small.render(
                    f"Difficulty: {preset.label}  /  Skill {preset.skill_level}",
                    True,
                    TEXT_MUTED,
                ),
                (x, y),
            )
            y += 23

        if self.last_elo_delta is not None:
            sign = "+" if self.last_elo_delta >= 0 else ""
            color = POSITIVE if self.last_elo_delta >= 0 else NEGATIVE
            self.screen.blit(
                self.font_small.render(
                    f"Last rating change: {sign}{self.last_elo_delta}",
                    True,
                    color,
                ),
                (x, y),
            )
            y += 24
        return y

    def _draw_panel(self) -> None:
        panel_rect = pygame.Rect(PANEL_LEFT, 24, PANEL_WIDTH, WINDOW_HEIGHT - 48)
        draw_card(self.screen, panel_rect)
        x = PANEL_LEFT + 20
        width = PANEL_WIDTH - 40

        self.screen.blit(
            self.font_small.render(GAME_TITLE.upper(), True, ACCENT),
            (x, 47),
        )
        mode_title = {
            "local": "Local duel",
            "ai": "Vs Stockfish",
            "online": "Online match",
        }.get(self.mode, self.mode.title())
        self.screen.blit(
            self.font_status.render(mode_title, True, TEXT),
            (x, 68),
        )

        status_color = ACCENT if not self.game.is_game_over() else SELECTED
        pygame.draw.circle(self.screen, status_color, (x + 6, 117), 5)
        status_y = draw_wrapped_text(
            self.screen,
            self.status_text,
            self.font_info,
            TEXT_MUTED,
            x + 17,
            107,
            width - 17,
            line_height=21,
        )
        pygame.draw.line(
            self.screen,
            BORDER,
            (x, max(status_y + 7, 151)),
            (x + width, max(status_y + 7, 151)),
        )

        scale_y = max(status_y + 23, 171)
        scale_y = self._draw_material_scale(x, scale_y, width)
        elo_y = self._draw_elo_box(x, scale_y + 1)

        if self._ai_thinking:
            pygame.draw.circle(self.screen, SELECTED, (x + 5, elo_y + 10), 4)
            self.screen.blit(
                self.font_small.render("STOCKFISH IS THINKING", True, SELECTED),
                (x + 16, elo_y + 3),
            )
        elif self.game.is_game_over():
            self.screen.blit(
                self.font_small.render("GAME COMPLETE", True, ACCENT),
                (x, elo_y + 3),
            )

        shortcuts_y = 456
        pygame.draw.line(
            self.screen,
            BORDER,
            (x, shortcuts_y - 10),
            (x + width, shortcuts_y - 10),
        )
        self.screen.blit(
            self.font_small.render("QUICK CONTROLS", True, TEXT_MUTED),
            (x, shortcuts_y),
        )
        self.screen.blit(
            self.font_small.render("R   New game     U   Undo", True, TEXT),
            (x, shortcuts_y + 24),
        )
        self.screen.blit(
            self.font_small.render("ESC   Main menu     Q   Quit", True, TEXT),
            (x, shortcuts_y + 45),
        )
        self.screen.blit(
            self.font_small.render("F11   Toggle fullscreen", True, TEXT),
            (x, shortcuts_y + 66),
        )

        self.game_controls.draw(
            self.screen,
            self.menu_fonts,
            pygame.mouse.get_pos(),
            allow_undo=self.mode != "online",
        )

    def run(self) -> None:
        running = True
        while running:
            self.clock.tick(60)

            if self.screen_state == "game":
                self._poll_network()

            if self.screen_state == "game" and self._pending_ai_move is not None:
                move = self._pending_ai_move
                self._pending_ai_move = None
                if move is not None:
                    self._commit_move(move, broadcast=False)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    continue
                if event.type in (
                    pygame.MOUSEBUTTONDOWN,
                    pygame.MOUSEBUTTONUP,
                    pygame.MOUSEMOTION,
                ):
                    event_data = dict(event.dict)
                    event_data["pos"] = self._logical_position(event.pos)
                    event = pygame.event.Event(event.type, event_data)

                if self.screen_state == "menu":
                    selected_mode = self.menu_controls.handle_event(event)
                    if selected_mode == "quit":
                        running = False
                        continue
                    if selected_mode == "toggle_fullscreen":
                        self._set_fullscreen(not self.fullscreen)
                        continue
                    if selected_mode is not None:
                        if selected_mode.startswith("ai:"):
                            self._activate_mode(
                                "ai",
                                difficulty_id=selected_mode.partition(":")[2],
                            )
                        else:
                            self._activate_mode(selected_mode)
                    continue

                action = keyboard_action(event, self.mode)
                if action == "quit":
                    running = False
                elif action == "menu":
                    self._show_menu()
                elif action == "toggle_fullscreen":
                    self._set_fullscreen(not self.fullscreen)
                elif action == "new_game":
                    self._reset_game(broadcast=True)
                elif action == "undo":
                    self._undo_move()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    control_action = self.game_controls.handle_event(
                        event,
                        allow_undo=self.mode != "online",
                    )
                    if control_action == "new_game":
                        self._reset_game(broadcast=True)
                    elif control_action == "undo":
                        self._undo_move()
                    elif control_action == "menu":
                        self._show_menu()
                    else:
                        self._handle_click(event.pos)

            if self.screen_state == "menu":
                self.menu_controls.draw(
                    self.screen,
                    self.menu_fonts,
                    self._logical_position(pygame.mouse.get_pos()),
                    player_elo=self.elo.player_elo,
                    record=(
                        int(self.elo.data["wins"]),
                        int(self.elo.data["losses"]),
                        int(self.elo.data["draws"]),
                    ),
                    fullscreen=self.fullscreen,
                )
            else:
                draw_background(self.screen)
                self._draw_board()
                self._draw_panel()
            self._present()

        self.cleanup()

    def cleanup(self) -> None:
        if self.engine is not None:
            self.engine.close()
        if self.net is not None:
            self.net.close()
        pygame.quit()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=GAME_TITLE + ".")
    parser.add_argument(
        "--mode",
        choices=["menu", "local", "ai", "online"],
        default="menu",
        help="Game mode",
    )
    parser.add_argument(
        "--difficulty",
        choices=list(AI_DIFFICULTIES),
        default="balanced",
        help="Stockfish difficulty when playing in AI mode",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host to connect to in online mode (the server itself stays local-only)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5555,
        help="Server port for online mode",
    )
    parser.add_argument(
        "--stockfish",
        type=Path,
        default=None,
        help="Path to Stockfish binary",
    )
    parser.add_argument(
        "--server",
        action="store_true",
        help="Run as the online multiplayer relay server",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.server:
        ChessServer(port=args.port).start()
        sys.exit(0)

    ChessApp(
        mode=args.mode,
        host=args.host,
        port=args.port,
        stockfish_path=args.stockfish,
        difficulty=args.difficulty,
    ).run()


if __name__ == "__main__":
    main()
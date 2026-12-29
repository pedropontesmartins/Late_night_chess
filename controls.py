from typing import Optional

import pygame

from ai.engine import AI_DIFFICULTIES
from style import (
    ACCENT,
    ACCENT_DARK,
    GAME_TITLE,
    PANEL_LEFT,
    PANEL_WIDTH,
    SURFACE_RAISED,
    TEXT,
    TEXT_MUTED,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    draw_background,
    draw_button,
    draw_card,
    draw_pixel_mug,
)


class MenuControls:
    def __init__(self):
        card = pygame.Rect(520, 104, 416, 512)
        button_x = card.x + 28
        button_width = card.width - 56
        self.buttons = [
            (pygame.Rect(button_x, 254, button_width, 78), "local", "LOCAL DUEL", "Play on one screen"),
            (pygame.Rect(button_x, 348, button_width, 78), "ai", "VS STOCKFISH", "Choose from five difficulty levels"),
            (pygame.Rect(button_x, 442, button_width, 78), "online", "ONLINE MATCH", "Connect to a local game server"),
        ]
        self.difficulty_buttons = [
            (
                pygame.Rect(button_x, 204 + index * 68, button_width, 60),
                difficulty_id,
                preset.label.upper(),
                preset.description,
            )
            for index, (difficulty_id, preset) in enumerate(AI_DIFFICULTIES.items())
        ]
        self.back_button = pygame.Rect(button_x, 552, 140, 42)
        self.fullscreen_button = pygame.Rect(button_x, 548, button_width, 42)
        self.difficulty_fullscreen_button = pygame.Rect(
            button_x + 150,
            552,
            button_width - 150,
            42,
        )
        self.card = card
        self.page = "main"

    def show_main(self) -> None:
        self.page = "main"

    def draw(
        self,
        surface: pygame.Surface,
        fonts: dict,
        mouse_pos: tuple[int, int],
        player_elo: int,
        record: tuple[int, int, int],
        fullscreen: bool,
    ) -> None:
        draw_background(surface)
        draw_card(surface, self.card)
        self._draw_brand(surface, fonts, player_elo, record)

        if self.page == "difficulty":
            self._draw_difficulty(surface, fonts, mouse_pos, fullscreen)
            return

        section = fonts["section"].render("Choose a game", True, TEXT)
        surface.blit(section, (self.card.x + 28, self.card.y + 27))
        description = fonts["small"].render("Select a mode to begin.", True, TEXT_MUTED)
        surface.blit(description, (self.card.x + 28, self.card.y + 67))

        for rect, _mode, title_text, subtitle in self.buttons:
            draw_button(
                surface,
                rect,
                title_text,
                subtitle,
                fonts["button"],
                fonts["small"],
                rect.collidepoint(mouse_pos),
            )

        toggle_label = f"FULL SCREEN  {'ON' if fullscreen else 'OFF'}"
        draw_button(
            surface,
            self.fullscreen_button,
            toggle_label,
            "",
            fonts["control"],
            fonts["tiny"],
            self.fullscreen_button.collidepoint(mouse_pos),
        )
        self._draw_footer(surface, fonts, "F11 toggles fullscreen • ESC quits")

    def _draw_brand(
        self,
        surface: pygame.Surface,
        fonts: dict,
        player_elo: int,
        record: tuple[int, int, int],
    ) -> None:
        emblem = fonts["emblem"].render("♞", True, ACCENT)
        surface.blit(emblem, (92, 136))
        eyebrow = fonts["small"].render("MIDNIGHT CAFE // OPEN LATE", True, ACCENT)
        surface.blit(eyebrow, (94, 238))
        title = fonts["hero"].render(GAME_TITLE.upper(), True, TEXT)
        surface.blit(title, (88, 267))
        subtitle_lines = [
            "Midnight coffee. One more game.",
            "A little strategy after hours.",
        ]
        for index, line in enumerate(subtitle_lines):
            image = fonts["body"].render(line, True, TEXT_MUTED)
            surface.blit(image, (94, 338 + index * 29))

        pygame.draw.line(surface, ACCENT_DARK, (94, 414), (430, 414), 1)
        hint = fonts["small"].render("CAFE MODE  //  TABLE 01", True, ACCENT)
        surface.blit(hint, (94, 434))
        draw_pixel_mug(surface, 414, 338)

        elo_card = pygame.Rect(82, 500, 372, 126)
        draw_card(surface, elo_card, fill=SURFACE_RAISED)
        label = fonts["small"].render("MY ELO", True, ACCENT)
        surface.blit(label, (elo_card.x + 18, elo_card.y + 14))
        rating = fonts["section"].render(str(player_elo), True, TEXT)
        surface.blit(rating, (elo_card.x + 18, elo_card.y + 40))
        wins, losses, draws = record
        record_label = fonts["body"].render(
            f"{wins}W  /  {losses}L  /  {draws}D",
            True,
            TEXT_MUTED,
        )
        surface.blit(
            record_label,
            (elo_card.x + 150, elo_card.y + 48),
        )

    def _draw_difficulty(
        self,
        surface: pygame.Surface,
        fonts: dict,
        mouse_pos: tuple[int, int],
        fullscreen: bool,
    ) -> None:
        heading = fonts["section"].render("Choose your opponent", True, TEXT)
        surface.blit(heading, (self.card.x + 28, self.card.y + 27))
        description = fonts["small"].render(
            "Stockfish strength and thinking time both scale up.",
            True,
            TEXT_MUTED,
        )
        surface.blit(description, (self.card.x + 28, self.card.y + 67))

        for rect, _difficulty, title_text, subtitle in self.difficulty_buttons:
            draw_button(
                surface,
                rect,
                title_text,
                subtitle,
                fonts["button"],
                fonts["small"],
                rect.collidepoint(mouse_pos),
            )

        draw_button(
            surface,
            self.difficulty_fullscreen_button,
            f"FULL SCREEN  {'ON' if fullscreen else 'OFF'}",
            "",
            fonts["control"],
            fonts["tiny"],
            self.difficulty_fullscreen_button.collidepoint(mouse_pos),
        )
        draw_button(
            surface,
            self.back_button,
            "BACK",
            "",
            fonts["control"],
            fonts["tiny"],
            self.back_button.collidepoint(mouse_pos),
        )
        self._draw_footer(surface, fonts, "ESC goes back • F11 toggles fullscreen")

    @staticmethod
    def _draw_footer(
        surface: pygame.Surface,
        fonts: dict,
        text: str = "ESC returns to this menu during a game",
    ) -> None:
        footer = fonts["small"].render(
            text,
            True,
            TEXT_MUTED,
        )
        surface.blit(
            footer,
            footer.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 34)),
        )

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                return "quit"
            if event.key == pygame.K_F11:
                return "toggle_fullscreen"
            if event.key == pygame.K_ESCAPE:
                if self.page == "difficulty":
                    self.page = "main"
                    return None
                return "quit"
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return None

        if self.page == "difficulty":
            if self.back_button.collidepoint(event.pos):
                self.page = "main"
                return None
            if self.difficulty_fullscreen_button.collidepoint(event.pos):
                return "toggle_fullscreen"
            for rect, difficulty_id, _title, _subtitle in self.difficulty_buttons:
                if rect.collidepoint(event.pos):
                    self.page = "main"
                    return f"ai:{difficulty_id}"
            return None

        for rect, mode, _title, _subtitle in self.buttons:
            if rect.collidepoint(event.pos):
                if mode == "ai":
                    self.page = "difficulty"
                    return None
                return mode
        if self.fullscreen_button.collidepoint(event.pos):
            return "toggle_fullscreen"
        return None


class GameControls:
    def __init__(self):
        left = PANEL_LEFT + 20
        width = PANEL_WIDTH - 40
        self.buttons = {
            "new_game": pygame.Rect(left, WINDOW_HEIGHT - 148, width, 42),
            "undo": pygame.Rect(left, WINDOW_HEIGHT - 94, (width - 10) // 2, 42),
            "menu": pygame.Rect(
                left + (width + 10) // 2,
                WINDOW_HEIGHT - 94,
                (width - 10) // 2,
                42,
            ),
        }

    def draw(
        self,
        surface: pygame.Surface,
        fonts: dict,
        mouse_pos: tuple[int, int],
        allow_undo: bool,
    ) -> None:
        labels = [
            ("new_game", "NEW GAME", "Start a fresh position", True),
            ("undo", "UNDO", "Take back a move", allow_undo),
            ("menu", "MENU", "Change game mode", True),
        ]
        for key, title, subtitle, enabled in labels:
            draw_button(
                surface,
                self.buttons[key],
                title,
                subtitle,
                fonts["control"],
                fonts["tiny"],
                self.buttons[key].collidepoint(mouse_pos),
                enabled=enabled,
            )

    def handle_event(
        self,
        event: pygame.event.Event,
        allow_undo: bool,
    ) -> Optional[str]:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return None
        for action, rect in self.buttons.items():
            if rect.collidepoint(event.pos):
                if action == "undo" and not allow_undo:
                    return None
                return action
        return None


def keyboard_action(event: pygame.event.Event, mode: str) -> Optional[str]:
    if event.type != pygame.KEYDOWN:
        return None
    if event.key == pygame.K_F11:
        return "toggle_fullscreen"
    if event.key == pygame.K_ESCAPE:
        return "menu"
    if event.key == pygame.K_q:
        return "quit"
    if event.key == pygame.K_r:
        return "new_game"
    if event.key == pygame.K_u and mode != "online":
        return "undo"
    return None

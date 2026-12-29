from dataclasses import dataclass
import time
from typing import Optional, Tuple

import pygame

from pieces import PieceInfo


WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 720
GAME_TITLE = "Late Night Chess"
BOARD_SIZE = 640
SQ_SIZE = BOARD_SIZE // 8
BOARD_LEFT = 24
BOARD_TOP = 40
PANEL_LEFT = 688
PANEL_WIDTH = WINDOW_WIDTH - PANEL_LEFT - 24

BACKGROUND = (13, 22, 22)
SURFACE = (26, 39, 35)
SURFACE_RAISED = (36, 52, 45)
BORDER = (65, 89, 71)
ACCENT = (130, 205, 142)
ACCENT_HOVER = (171, 231, 157)
ACCENT_DARK = (51, 108, 76)
TEXT = (241, 230, 206)
TEXT_MUTED = (163, 180, 158)
TEXT_DARK = (25, 35, 29)
BOARD_LIGHT = (218, 203, 169)
BOARD_DARK = (77, 104, 82)
LAST_MOVE = (151, 166, 100)
SELECTED = (217, 174, 94)
CHECK = (176, 82, 69)
LEGAL_MOVE = (34, 50, 37)
POSITIVE = (133, 207, 137)
NEGATIVE = (218, 105, 82)
WHITE_MATERIAL = (242, 222, 184)
BLACK_MATERIAL = (39, 55, 45)
WHITE_TOKEN = (33, 53, 43)
WHITE_TOKEN_EDGE = (147, 207, 139)
BLACK_TOKEN = (243, 226, 190)
BLACK_TOKEN_EDGE = (73, 103, 71)


def draw_background(surface: pygame.Surface) -> None:
    surface.fill(BACKGROUND)
    width, height = surface.get_size()
    for x, y, color in (
        (34, 20, (66, 111, 77)),
        (104, 13, (160, 115, 72)),
        (206, 29, (66, 111, 77)),
        (295, 15, (160, 115, 72)),
        (610, 18, (66, 111, 77)),
        (744, 12, (160, 115, 72)),
        (930, 28, (66, 111, 77)),
    ):
        if x < width and y < height:
            pygame.draw.rect(surface, color, pygame.Rect(x, y, 3, 3))

    pygame.draw.rect(
        surface,
        (21, 31, 27),
        pygame.Rect(0, height - 18, width, 18),
    )
    pygame.draw.line(surface, ACCENT_DARK, (0, height - 18), (width, height - 18), 2)

def draw_pixel_mug(surface: pygame.Surface, x: int, y: int, scale: int = 3) -> None:
    steam = ACCENT
    cup = (232, 207, 158)
    outline = (53, 73, 56)
    coffee = (87, 52, 38)

    pygame.draw.rect(surface, steam, pygame.Rect(x + 8 * scale, y, 2 * scale, scale))
    pygame.draw.rect(surface, steam, pygame.Rect(x + 5 * scale, y + scale, scale, 2 * scale))
    pygame.draw.rect(surface, steam, pygame.Rect(x + 15 * scale, y + scale, scale, 2 * scale))
    pygame.draw.rect(surface, outline, pygame.Rect(x + 2 * scale, y + 4 * scale, 12 * scale, 8 * scale))
    pygame.draw.rect(surface, cup, pygame.Rect(x + 3 * scale, y + 5 * scale, 10 * scale, 6 * scale))
    pygame.draw.rect(surface, coffee, pygame.Rect(x + 4 * scale, y + 5 * scale, 8 * scale, scale))
    pygame.draw.rect(surface, outline, pygame.Rect(x + 12 * scale, y + 6 * scale, 4 * scale, 4 * scale))
    pygame.draw.rect(surface, BACKGROUND, pygame.Rect(x + 13 * scale, y + 7 * scale, 2 * scale, 2 * scale))
    pygame.draw.rect(surface, outline, pygame.Rect(x + 1 * scale, y + 12 * scale, 14 * scale, 2 * scale))


def draw_card(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill: Tuple[int, int, int] = SURFACE,
    border: Tuple[int, int, int] = BORDER,
    radius: int = 0,
) -> None:
    pygame.draw.rect(surface, (8, 10, 18), rect.move(5, 6), border_radius=radius)
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    pygame.draw.rect(surface, border, rect, width=2, border_radius=radius)


def draw_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    title: str,
    subtitle: str,
    title_font: pygame.font.Font,
    subtitle_font: pygame.font.Font,
    hovered: bool,
    enabled: bool = True,
) -> None:
    if not enabled:
        fill = (35, 42, 49)
        border = (48, 57, 66)
        title_color = TEXT_MUTED
    elif hovered:
        fill = (39, 59, 62)
        border = ACCENT
        title_color = ACCENT_HOVER
    else:
        fill = SURFACE_RAISED
        border = BORDER
        title_color = TEXT

    pygame.draw.rect(surface, (8, 10, 18), rect.move(4, 4))
    pygame.draw.rect(surface, fill, rect)
    pygame.draw.rect(surface, border, rect, width=2)

    title_image = title_font.render(title, True, title_color)
    if rect.height < 58:
        surface.blit(title_image, title_image.get_rect(center=rect.center))
    else:
        subtitle_image = subtitle_font.render(subtitle, True, TEXT_MUTED)
        surface.blit(title_image, (rect.x + 18, rect.y + 12))
        surface.blit(subtitle_image, (rect.x + 18, rect.y + 41))


def draw_piece(
    surface: pygame.Surface,
    piece: PieceInfo,
    image: Optional[pygame.Surface],
    glyph_font: pygame.font.Font,
    center: Tuple[int, int],
) -> None:
    token_fill = WHITE_TOKEN if piece.color else BLACK_TOKEN
    token_edge = WHITE_TOKEN_EDGE if piece.color else BLACK_TOKEN_EDGE
    token_rect = pygame.Rect(center[0] - 29, center[1] - 29, 58, 58)
    pygame.draw.rect(surface, (0, 0, 0), token_rect.move(3, 3))
    pygame.draw.rect(surface, token_fill, token_rect)
    pygame.draw.rect(surface, token_edge, token_rect, width=2)

    if image is not None:
        surface.blit(image, image.get_rect(center=center))
        return

    glyph_color = (250, 250, 242) if piece.color else (25, 34, 36)
    outline_color = (13, 23, 27) if piece.color else (255, 253, 242)
    glyph = glyph_font.render(piece.glyph, False, glyph_color)
    outline = glyph_font.render(piece.glyph, False, outline_color)
    glyph_rect = glyph.get_rect(center=center)
    outline_offsets = (
        (-1, -1),
        (0, -1),
        (1, -1),
        (-1, 0),
        (1, 0),
        (-1, 1),
        (0, 1),
        (1, 1),
    )
    for offset_x, offset_y in outline_offsets:
        surface.blit(outline, glyph_rect.move(offset_x, offset_y))
    surface.blit(glyph, glyph_rect)


def draw_wrapped_text(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    color: Tuple[int, int, int],
    x: int,
    y: int,
    max_width: int,
    line_height: Optional[int] = None,
) -> int:
    line_height = line_height or font.get_linesize()
    current_line = ""
    for word in text.split():
        candidate = f"{current_line} {word}".strip()
        if current_line and font.size(candidate)[0] > max_width:
            surface.blit(font.render(current_line, True, color), (x, y))
            y += line_height
            current_line = word
        else:
            current_line = candidate
    if current_line:
        surface.blit(font.render(current_line, True, color), (x, y))
        y += line_height
    return y


@dataclass
class PieceAnimation:
    from_square: int
    to_square: int
    piece: PieceInfo
    started_at: float
    duration: float = 0.19

    def progress(self, now: Optional[float] = None) -> float:
        elapsed = (time.monotonic() if now is None else now) - self.started_at
        return max(0.0, min(1.0, elapsed / self.duration))

    def position(
        self,
        start: Tuple[int, int],
        end: Tuple[int, int],
        now: Optional[float] = None,
    ) -> Tuple[int, int]:
        progress = self.progress(now)
        eased = 1.0 - (1.0 - progress) ** 3
        x = round(start[0] + (end[0] - start[0]) * eased)
        y = round(start[1] + (end[1] - start[1]) * eased)
        return x, y

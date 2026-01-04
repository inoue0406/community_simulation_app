"""
Pygame-based population simulation visualizer.
Displays animated visualization of population changes over time.
"""

import sys
import pygame
from simulation import SimulationEngine


# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BLUE = (100, 149, 237)
GREEN = (50, 205, 50)
RED = (220, 20, 60)
GRAY = (128, 128, 128)
DARK_GRAY = (40, 40, 40)
LIGHT_GRAY = (200, 200, 200)

# Zone colors (semi-transparent background)
ZONE_DETACHED_COLOR = (60, 80, 50)       # 戸建てエリア（緑がかった色）
ZONE_MIXED_COLOR = (70, 70, 90)          # 集合住宅エリア（青みがかった色）

# Building colors
BUILDING_DETACHED_COLOR = (139, 90, 43)   # 戸建て（茶色）
BUILDING_APARTMENT_COLOR = (100, 100, 115) # 集合住宅（グレー）
BUILDING_OLD_TINT = 0.6                   # 古い建物の明るさ係数

# Age group colors
INFANT_COLOR = (255, 182, 193)      # Light pink (0-5)
CHILD_COLOR = (135, 206, 250)       # Light sky blue (6-17)
YOUNG_ADULT_COLOR = (100, 149, 237) # Cornflower blue (18-40)
MIDDLE_AGE_COLOR = (70, 130, 180)   # Steel blue (41-60)
ELDER_COLOR = (192, 192, 192)       # Silver (61+)

# Age group definitions
AGE_GROUPS = [
    (0, 5, "infant", INFANT_COLOR),
    (6, 17, "child", CHILD_COLOR),
    (18, 40, "young_adult", YOUNG_ADULT_COLOR),
    (41, 60, "middle_age", MIDDLE_AGE_COLOR),
    (61, 200, "elder", ELDER_COLOR),
]


def get_age_group(age: int) -> tuple:
    """Get age group info for a given age."""
    for min_age, max_age, name, color in AGE_GROUPS:
        if min_age <= age <= max_age:
            return name, color
    return "elder", ELDER_COLOR


class PictogramRenderer:
    """Renders age and gender-appropriate pictograms in Terraria/RimWorld pixel art style."""

    # Skin tones
    SKIN_LIGHT = (255, 220, 185)
    SKIN_MEDIUM = (240, 195, 150)

    # Hair colors by age
    HAIR_YOUNG = (60, 40, 20)       # Dark brown
    HAIR_ADULT_M = (50, 35, 20)     # Brown (male)
    HAIR_ADULT_F = (80, 50, 30)     # Lighter brown (female)
    HAIR_MIDDLE = (100, 90, 80)     # Graying
    HAIR_ELDER = (200, 200, 200)    # White/gray

    @staticmethod
    def _draw_rect(surface, color, x, y, w, h, alpha=255):
        """Draw a filled rectangle with alpha."""
        pygame.draw.rect(surface, (*color, alpha), (x, y, w, h))

    # ========== INFANT (gender-neutral at this age) ==========
    @classmethod
    def draw_infant(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                    gender: str = "male", scale: float = 1.0, alpha: int = 255):
        """Draw infant - small baby in swaddle/blanket (gender indicated by color)."""
        s = scale * 0.8
        temp = pygame.Surface((20, 20), pygame.SRCALPHA)
        cx, cy = 10, 10

        # Swaddle color - pink tint for female, blue tint for male
        if gender == "female":
            swaddle_color = (min(255, color[0] + 30), max(0, color[1] - 20), max(0, color[2] - 20))
        else:
            swaddle_color = (max(0, color[0] - 20), max(0, color[1] - 20), min(255, color[2] + 30))

        cls._draw_rect(temp, swaddle_color, int(cx - 5*s), int(cy - 2*s), int(10*s), int(8*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_LIGHT, alpha),
                           (int(cx - 4*s), int(cy - 8*s), int(8*s), int(7*s)))

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 2*s), int(cy - 5*s), int(1*s + 1), int(1*s + 1)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 5*s), int(1*s + 1), int(1*s + 1)))

        # Hair tuft - slightly longer for female
        hair_width = int(5*s) if gender == "female" else int(4*s)
        pygame.draw.rect(temp, (*cls.HAIR_YOUNG, alpha),
                        (int(cx - 2*s), int(cy - 8*s), hair_width, int(2*s)))

        surface.blit(temp, (x - 10, y - 10))

    # ========== CHILD ==========
    @classmethod
    def draw_child_male(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                        scale: float = 1.0, alpha: int = 255):
        """Draw male child - shorts and t-shirt."""
        s = scale * 0.85
        temp = pygame.Surface((24, 28), pygame.SRCALPHA)
        cx, cy = 12, 14

        # Shorts (darker shade)
        leg_color = tuple(max(0, c - 40) for c in color)
        cls._draw_rect(temp, leg_color, int(cx - 4*s), int(cy + 3*s), int(8*s), int(4*s), alpha)

        # Legs (skin)
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx - 3*s), int(cy + 6*s), int(2*s + 1), int(4*s), alpha)
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx + 1*s), int(cy + 6*s), int(2*s + 1), int(4*s), alpha)

        # Feet
        cls._draw_rect(temp, (80, 60, 40), int(cx - 4*s), int(cy + 9*s), int(3*s + 1), int(2*s), alpha)
        cls._draw_rect(temp, (80, 60, 40), int(cx + 1*s), int(cy + 9*s), int(3*s + 1), int(2*s), alpha)

        # Body/shirt
        cls._draw_rect(temp, color, int(cx - 4*s), int(cy - 3*s), int(8*s), int(7*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx - 6*s), int(cy - 2*s), int(2*s + 1), int(5*s), alpha)
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx + 4*s), int(cy - 2*s), int(2*s + 1), int(5*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_LIGHT, alpha),
                           (int(cx - 5*s), int(cy - 11*s), int(10*s), int(9*s)))

        # Short hair
        pygame.draw.ellipse(temp, (*cls.HAIR_YOUNG, alpha),
                           (int(cx - 5*s), int(cy - 12*s), int(10*s), int(4*s)))

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 3*s), int(cy - 7*s), int(2*s), int(2*s)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 7*s), int(2*s), int(2*s)))

        surface.blit(temp, (x - 12, y - 14))

    @classmethod
    def draw_child_female(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                          scale: float = 1.0, alpha: int = 255):
        """Draw female child - skirt and pigtails."""
        s = scale * 0.85
        temp = pygame.Surface((24, 28), pygame.SRCALPHA)
        cx, cy = 12, 14

        # Skirt
        skirt_color = tuple(max(0, c - 30) for c in color)
        pygame.draw.polygon(temp, (*skirt_color, alpha), [
            (int(cx - 5*s), int(cy + 2*s)),
            (int(cx + 5*s), int(cy + 2*s)),
            (int(cx + 6*s), int(cy + 7*s)),
            (int(cx - 6*s), int(cy + 7*s)),
        ])

        # Legs
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx - 3*s), int(cy + 6*s), int(2*s + 1), int(4*s), alpha)
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx + 1*s), int(cy + 6*s), int(2*s + 1), int(4*s), alpha)

        # Feet
        cls._draw_rect(temp, (100, 70, 80), int(cx - 4*s), int(cy + 9*s), int(3*s + 1), int(2*s), alpha)
        cls._draw_rect(temp, (100, 70, 80), int(cx + 1*s), int(cy + 9*s), int(3*s + 1), int(2*s), alpha)

        # Body/shirt
        cls._draw_rect(temp, color, int(cx - 4*s), int(cy - 4*s), int(8*s), int(7*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx - 6*s), int(cy - 3*s), int(2*s + 1), int(5*s), alpha)
        cls._draw_rect(temp, cls.SKIN_LIGHT, int(cx + 4*s), int(cy - 3*s), int(2*s + 1), int(5*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_LIGHT, alpha),
                           (int(cx - 5*s), int(cy - 12*s), int(10*s), int(9*s)))

        # Long hair with pigtails
        pygame.draw.ellipse(temp, (*cls.HAIR_YOUNG, alpha),
                           (int(cx - 6*s), int(cy - 13*s), int(12*s), int(6*s)))
        # Pigtails
        cls._draw_rect(temp, cls.HAIR_YOUNG, int(cx - 7*s), int(cy - 10*s), int(3*s), int(6*s), alpha)
        cls._draw_rect(temp, cls.HAIR_YOUNG, int(cx + 4*s), int(cy - 10*s), int(3*s), int(6*s), alpha)

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 3*s), int(cy - 8*s), int(2*s), int(2*s)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 8*s), int(2*s), int(2*s)))

        surface.blit(temp, (x - 12, y - 14))

    # ========== YOUNG ADULT ==========
    @classmethod
    def draw_young_adult_male(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                              scale: float = 1.0, alpha: int = 255):
        """Draw young adult male - standard build with pants."""
        s = scale
        temp = pygame.Surface((28, 36), pygame.SRCALPHA)
        cx, cy = 14, 18

        # Pants
        leg_color = tuple(max(0, c - 50) for c in color)
        cls._draw_rect(temp, leg_color, int(cx - 4*s), int(cy + 5*s), int(3*s), int(9*s), alpha)
        cls._draw_rect(temp, leg_color, int(cx + 1*s), int(cy + 5*s), int(3*s), int(9*s), alpha)

        # Shoes
        cls._draw_rect(temp, (60, 50, 40), int(cx - 5*s), int(cy + 13*s), int(4*s), int(3*s), alpha)
        cls._draw_rect(temp, (60, 50, 40), int(cx + 1*s), int(cy + 13*s), int(4*s), int(3*s), alpha)

        # Body/shirt (broader shoulders)
        cls._draw_rect(temp, color, int(cx - 5*s), int(cy - 4*s), int(10*s), int(10*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy - 3*s), int(3*s), int(7*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 5*s), int(cy - 3*s), int(3*s), int(7*s), alpha)

        # Hands
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy + 3*s), int(3*s), int(3*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 5*s), int(cy + 3*s), int(3*s), int(3*s), alpha)

        # Neck
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 2*s), int(cy - 6*s), int(4*s), int(3*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_MEDIUM, alpha),
                           (int(cx - 5*s), int(cy - 14*s), int(10*s), int(10*s)))

        # Short hair
        pygame.draw.ellipse(temp, (*cls.HAIR_ADULT_M, alpha),
                           (int(cx - 5*s), int(cy - 15*s), int(10*s), int(5*s)))

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 3*s), int(cy - 10*s), int(2*s), int(2*s)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 10*s), int(2*s), int(2*s)))

        surface.blit(temp, (x - 14, y - 18))

    @classmethod
    def draw_young_adult_female(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                                scale: float = 1.0, alpha: int = 255):
        """Draw young adult female - dress or skirt with long hair."""
        s = scale
        temp = pygame.Surface((28, 36), pygame.SRCALPHA)
        cx, cy = 14, 18

        # Dress/skirt
        skirt_color = tuple(max(0, c - 30) for c in color)
        pygame.draw.polygon(temp, (*skirt_color, alpha), [
            (int(cx - 5*s), int(cy + 4*s)),
            (int(cx + 5*s), int(cy + 4*s)),
            (int(cx + 7*s), int(cy + 12*s)),
            (int(cx - 7*s), int(cy + 12*s)),
        ])

        # Legs
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 3*s), int(cy + 10*s), int(2*s), int(4*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 1*s), int(cy + 10*s), int(2*s), int(4*s), alpha)

        # Shoes (heels)
        cls._draw_rect(temp, (80, 50, 50), int(cx - 4*s), int(cy + 13*s), int(3*s), int(3*s), alpha)
        cls._draw_rect(temp, (80, 50, 50), int(cx + 1*s), int(cy + 13*s), int(3*s), int(3*s), alpha)

        # Body/top (slimmer)
        cls._draw_rect(temp, color, int(cx - 4*s), int(cy - 4*s), int(8*s), int(9*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 7*s), int(cy - 3*s), int(3*s), int(6*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 4*s), int(cy - 3*s), int(3*s), int(6*s), alpha)

        # Hands
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 7*s), int(cy + 2*s), int(3*s), int(2*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 4*s), int(cy + 2*s), int(3*s), int(2*s), alpha)

        # Neck
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 2*s), int(cy - 6*s), int(4*s), int(3*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_MEDIUM, alpha),
                           (int(cx - 5*s), int(cy - 14*s), int(10*s), int(10*s)))

        # Long hair
        pygame.draw.ellipse(temp, (*cls.HAIR_ADULT_F, alpha),
                           (int(cx - 6*s), int(cy - 15*s), int(12*s), int(7*s)))
        # Hair sides (flowing down)
        cls._draw_rect(temp, cls.HAIR_ADULT_F, int(cx - 7*s), int(cy - 10*s), int(3*s), int(8*s), alpha)
        cls._draw_rect(temp, cls.HAIR_ADULT_F, int(cx + 4*s), int(cy - 10*s), int(3*s), int(8*s), alpha)

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 3*s), int(cy - 10*s), int(2*s), int(2*s)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 10*s), int(2*s), int(2*s)))

        surface.blit(temp, (x - 14, y - 18))

    # ========== MIDDLE AGE ==========
    @classmethod
    def draw_middle_age_male(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                             scale: float = 1.0, alpha: int = 255):
        """Draw middle-aged male - slightly wider body."""
        s = scale
        temp = pygame.Surface((32, 36), pygame.SRCALPHA)
        cx, cy = 16, 18

        # Pants
        leg_color = tuple(max(0, c - 50) for c in color)
        cls._draw_rect(temp, leg_color, int(cx - 5*s), int(cy + 5*s), int(4*s), int(9*s), alpha)
        cls._draw_rect(temp, leg_color, int(cx + 1*s), int(cy + 5*s), int(4*s), int(9*s), alpha)

        # Shoes
        cls._draw_rect(temp, (50, 40, 30), int(cx - 6*s), int(cy + 13*s), int(5*s), int(3*s), alpha)
        cls._draw_rect(temp, (50, 40, 30), int(cx + 1*s), int(cy + 13*s), int(5*s), int(3*s), alpha)

        # Body (wider)
        cls._draw_rect(temp, color, int(cx - 6*s), int(cy - 4*s), int(12*s), int(10*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 9*s), int(cy - 3*s), int(3*s), int(7*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 6*s), int(cy - 3*s), int(3*s), int(7*s), alpha)

        # Hands
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 9*s), int(cy + 3*s), int(3*s), int(3*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 6*s), int(cy + 3*s), int(3*s), int(3*s), alpha)

        # Neck
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 2*s), int(cy - 6*s), int(4*s), int(3*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_MEDIUM, alpha),
                           (int(cx - 5*s), int(cy - 14*s), int(10*s), int(10*s)))

        # Graying/thinning hair
        pygame.draw.ellipse(temp, (*cls.HAIR_MIDDLE, alpha),
                           (int(cx - 4*s), int(cy - 14*s), int(8*s), int(4*s)))

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 3*s), int(cy - 10*s), int(2*s), int(2*s)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 10*s), int(2*s), int(2*s)))

        surface.blit(temp, (x - 16, y - 18))

    @classmethod
    def draw_middle_age_female(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                               scale: float = 1.0, alpha: int = 255):
        """Draw middle-aged female - modest dress with shorter hair."""
        s = scale
        temp = pygame.Surface((32, 36), pygame.SRCALPHA)
        cx, cy = 16, 18

        # Long dress/skirt
        skirt_color = tuple(max(0, c - 30) for c in color)
        pygame.draw.polygon(temp, (*skirt_color, alpha), [
            (int(cx - 5*s), int(cy + 4*s)),
            (int(cx + 5*s), int(cy + 4*s)),
            (int(cx + 6*s), int(cy + 13*s)),
            (int(cx - 6*s), int(cy + 13*s)),
        ])

        # Feet
        cls._draw_rect(temp, (70, 50, 50), int(cx - 4*s), int(cy + 12*s), int(3*s), int(3*s), alpha)
        cls._draw_rect(temp, (70, 50, 50), int(cx + 1*s), int(cy + 12*s), int(3*s), int(3*s), alpha)

        # Body
        cls._draw_rect(temp, color, int(cx - 5*s), int(cy - 4*s), int(10*s), int(9*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy - 3*s), int(3*s), int(6*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 5*s), int(cy - 3*s), int(3*s), int(6*s), alpha)

        # Hands
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy + 2*s), int(3*s), int(2*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 5*s), int(cy + 2*s), int(3*s), int(2*s), alpha)

        # Neck
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 2*s), int(cy - 6*s), int(4*s), int(3*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_MEDIUM, alpha),
                           (int(cx - 5*s), int(cy - 14*s), int(10*s), int(10*s)))

        # Shorter graying hair
        pygame.draw.ellipse(temp, (*cls.HAIR_MIDDLE, alpha),
                           (int(cx - 6*s), int(cy - 15*s), int(12*s), int(6*s)))
        cls._draw_rect(temp, cls.HAIR_MIDDLE, int(cx - 6*s), int(cy - 11*s), int(2*s), int(4*s), alpha)
        cls._draw_rect(temp, cls.HAIR_MIDDLE, int(cx + 4*s), int(cy - 11*s), int(2*s), int(4*s), alpha)

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 3*s), int(cy - 10*s), int(2*s), int(2*s)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 10*s), int(2*s), int(2*s)))

        surface.blit(temp, (x - 16, y - 18))

    # ========== ELDER ==========
    @classmethod
    def draw_elder_male(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                        scale: float = 1.0, alpha: int = 255):
        """Draw elderly male - hunched with cane."""
        s = scale
        temp = pygame.Surface((36, 38), pygame.SRCALPHA)
        cx, cy = 16, 20

        # Cane
        pygame.draw.line(temp, (120, 80, 40, alpha),
                        (int(cx + 10*s), int(cy - 2*s)),
                        (int(cx + 12*s), int(cy + 14*s)), max(2, int(2*s)))
        pygame.draw.line(temp, (120, 80, 40, alpha),
                        (int(cx + 8*s), int(cy - 2*s)),
                        (int(cx + 12*s), int(cy - 2*s)), max(2, int(2*s)))

        # Pants
        leg_color = tuple(max(0, c - 50) for c in color)
        cls._draw_rect(temp, leg_color, int(cx - 4*s), int(cy + 4*s), int(3*s), int(8*s), alpha)
        cls._draw_rect(temp, leg_color, int(cx + 1*s), int(cy + 4*s), int(3*s), int(8*s), alpha)

        # Shoes
        cls._draw_rect(temp, (70, 55, 40), int(cx - 5*s), int(cy + 11*s), int(4*s), int(3*s), alpha)
        cls._draw_rect(temp, (70, 55, 40), int(cx + 1*s), int(cy + 11*s), int(4*s), int(3*s), alpha)

        # Body
        cls._draw_rect(temp, color, int(cx - 5*s), int(cy - 5*s), int(10*s), int(10*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy - 3*s), int(3*s), int(6*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 5*s), int(cy - 4*s), int(3*s), int(4*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 7*s), int(cy - 4*s), int(4*s), int(3*s), alpha)

        # Left hand
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy + 2*s), int(3*s), int(3*s), alpha)

        # Neck
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 3*s), int(cy - 7*s), int(4*s), int(3*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_MEDIUM, alpha),
                           (int(cx - 6*s), int(cy - 15*s), int(10*s), int(10*s)))

        # Bald/thin white hair
        pygame.draw.ellipse(temp, (*cls.HAIR_ELDER, alpha),
                           (int(cx - 5*s), int(cy - 15*s), int(8*s), int(3*s)))

        # Eyes (squinting)
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 4*s), int(cy - 11*s), int(2*s), int(1*s + 1)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx)*1, int(cy - 11*s), int(2*s), int(1*s + 1)))

        surface.blit(temp, (x - 16, y - 20))

    @classmethod
    def draw_elder_female(cls, surface: pygame.Surface, x: int, y: int, color: tuple,
                          scale: float = 1.0, alpha: int = 255):
        """Draw elderly female - dress with white hair bun."""
        s = scale
        temp = pygame.Surface((36, 38), pygame.SRCALPHA)
        cx, cy = 16, 20

        # Long dress
        skirt_color = tuple(max(0, c - 30) for c in color)
        pygame.draw.polygon(temp, (*skirt_color, alpha), [
            (int(cx - 5*s), int(cy + 3*s)),
            (int(cx + 5*s), int(cy + 3*s)),
            (int(cx + 6*s), int(cy + 13*s)),
            (int(cx - 6*s), int(cy + 13*s)),
        ])

        # Feet
        cls._draw_rect(temp, (70, 55, 50), int(cx - 4*s), int(cy + 12*s), int(3*s), int(3*s), alpha)
        cls._draw_rect(temp, (70, 55, 50), int(cx + 1*s), int(cy + 12*s), int(3*s), int(3*s), alpha)

        # Body
        cls._draw_rect(temp, color, int(cx - 5*s), int(cy - 5*s), int(10*s), int(9*s), alpha)

        # Arms
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy - 3*s), int(3*s), int(6*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 5*s), int(cy - 3*s), int(3*s), int(6*s), alpha)

        # Hands
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 8*s), int(cy + 2*s), int(3*s), int(2*s), alpha)
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx + 5*s), int(cy + 2*s), int(3*s), int(2*s), alpha)

        # Neck
        cls._draw_rect(temp, cls.SKIN_MEDIUM, int(cx - 2*s), int(cy - 7*s), int(4*s), int(3*s), alpha)

        # Head
        pygame.draw.ellipse(temp, (*cls.SKIN_MEDIUM, alpha),
                           (int(cx - 5*s), int(cy - 15*s), int(10*s), int(10*s)))

        # White hair with bun
        pygame.draw.ellipse(temp, (*cls.HAIR_ELDER, alpha),
                           (int(cx - 6*s), int(cy - 16*s), int(12*s), int(6*s)))
        # Hair bun on top
        pygame.draw.circle(temp, (*cls.HAIR_ELDER, alpha),
                          (int(cx), int(cy - 17*s)), int(3*s))

        # Eyes
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx - 3*s), int(cy - 11*s), int(2*s), int(1*s + 1)))
        pygame.draw.rect(temp, (40, 40, 40, alpha),
                        (int(cx + 1*s), int(cy - 11*s), int(2*s), int(1*s + 1)))

        surface.blit(temp, (x - 16, y - 20))

    # ========== MAIN DRAW METHOD ==========
    @classmethod
    def draw(cls, surface: pygame.Surface, x: int, y: int, age: int, gender: str = "male",
             color_override: tuple = None, scale: float = 1.0, alpha: int = 255):
        """Draw appropriate pictogram based on age and gender."""
        age_group, default_color = get_age_group(age)
        color = color_override if color_override else default_color

        if age_group == "infant":
            cls.draw_infant(surface, x, y, color, gender, scale, alpha)
        elif age_group == "child":
            if gender == "female":
                cls.draw_child_female(surface, x, y, color, scale, alpha)
            else:
                cls.draw_child_male(surface, x, y, color, scale, alpha)
        elif age_group == "young_adult":
            if gender == "female":
                cls.draw_young_adult_female(surface, x, y, color, scale, alpha)
            else:
                cls.draw_young_adult_male(surface, x, y, color, scale, alpha)
        elif age_group == "middle_age":
            if gender == "female":
                cls.draw_middle_age_female(surface, x, y, color, scale, alpha)
            else:
                cls.draw_middle_age_male(surface, x, y, color, scale, alpha)
        else:
            if gender == "female":
                cls.draw_elder_female(surface, x, y, color, scale, alpha)
            else:
                cls.draw_elder_male(surface, x, y, color, scale, alpha)


class PopulationVisualizer:
    def __init__(
        self,
        initial_population: int = 200,
        birth_rate: float = 0.025,
        death_rate: float = 0.02,
        years: int = 100,
        seed: int = 42,
        age_distribution: str = "japan",
        use_life_table: bool = True,
        use_households: bool = True,
        use_buildings: bool = True,
    ):
        pygame.init()

        # Window settings
        self.width = 1200
        self.height = 800
        self.map_size = 600
        self.map_offset_x = 50
        self.map_offset_y = 100

        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Population Simulation Visualizer")

        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)

        # Store building settings
        self.use_buildings = use_buildings

        # Run simulation
        self.engine = SimulationEngine(
            initial_population=initial_population,
            birth_rate=birth_rate,
            death_rate=death_rate,
            seed=seed,
            age_distribution=age_distribution,
            use_life_table=use_life_table,
            use_households=use_households,
            use_buildings=use_buildings,
        )
        self.results = self.engine.run(years)
        self.total_years = years

        # Precompute birth and death events
        self._compute_events()

        # Animation state
        self.current_year = 0
        self.playing = False
        self.speed = 1.0  # Years per second
        self.time_accumulator = 0.0

        # Visual state for animations
        self.person_states = {}  # id -> {"alpha": 255, "state": "alive/born/dying"}

        # Clock
        self.clock = pygame.time.Clock()

    def _compute_events(self):
        """Precompute birth and death events for animation."""
        self.births_by_year = {}  # year -> set of person ids born
        self.deaths_by_year = {}  # year -> set of person ids dying

        # Get all people and their data (now includes birth_year, gender, and household_id)
        all_people = {}
        for result in self.results:
            for person_data in result["people"]:
                # 6-tuple: (id, x, y, birth_year, gender, household_id)
                pid, x, y, birth_year, gender, household_id = person_data
                if pid not in all_people:
                    all_people[pid] = {
                        "x": x,
                        "y": y,
                        "birth_year": birth_year,
                        "gender": gender,
                        "household_id": household_id,
                        "first_year": result["year"]
                    }

        # Track when each person appears/disappears
        for year_idx, result in enumerate(self.results):
            year = result["year"]
            current_ids = {p[0] for p in result["people"]}

            if year_idx == 0:
                # Initial population - all are "born" at year 0
                self.births_by_year[year] = current_ids
            else:
                prev_ids = {p[0] for p in self.results[year_idx - 1]["people"]}
                # New people born this year
                born = current_ids - prev_ids
                if born:
                    self.births_by_year[year] = born
                # People who died (were alive last year but not this year)
                died = prev_ids - current_ids
                if died:
                    self.deaths_by_year[year] = died

        self.all_people = all_people

        # Compute age group breakdown for each year
        self._compute_age_group_data()

    def _compute_age_group_data(self):
        """Precompute age group population counts for each year."""
        self.age_group_data = []  # List of dicts with counts for each age group

        for result in self.results:
            year = result["year"]
            counts = {
                "infant": 0,      # 0-5
                "child": 0,       # 6-17
                "young_adult": 0, # 18-40
                "middle_age": 0,  # 41-60
                "elder": 0,       # 61+
            }

            for person_data in result["people"]:
                # 6-tuple: (id, x, y, birth_year, gender, household_id)
                pid, x, y, birth_year, gender, household_id = person_data
                age = year - birth_year
                age_group, _ = get_age_group(age)
                counts[age_group] += 1

            self.age_group_data.append(counts)

    def _coord_to_screen(self, x: float, y: float) -> tuple:
        """Convert simulation coordinates (0-100) to screen coordinates."""
        screen_x = self.map_offset_x + (x / 100) * self.map_size
        screen_y = self.map_offset_y + (y / 100) * self.map_size
        return int(screen_x), int(screen_y)

    def _draw_zones(self, zones_data):
        """Draw zone backgrounds."""
        if not zones_data:
            return

        for zone_data in zones_data:
            # zone_data: (id, zone_type, x_min, x_max, y_min, y_max)
            zone_id, zone_type, x_min, x_max, y_min, y_max = zone_data

            # Calculate screen coordinates
            left, top = self._coord_to_screen(x_min, y_min)
            right, bottom = self._coord_to_screen(x_max, y_max)
            width = right - left
            height = bottom - top

            # Choose color based on zone type
            if zone_type == "residential_detached":
                color = ZONE_DETACHED_COLOR
            else:
                color = ZONE_MIXED_COLOR

            # Draw semi-transparent zone background
            surface = pygame.Surface((width, height), pygame.SRCALPHA)
            pygame.draw.rect(surface, (*color, 100), (0, 0, width, height))
            self.screen.blit(surface, (left, top))

            # Draw zone border
            pygame.draw.rect(self.screen, (*color,), (left, top, width, height), 1)

    def _draw_buildings(self, buildings_data, year: int):
        """Draw buildings on the map."""
        if not buildings_data:
            return

        for building_data in buildings_data:
            # building_data: (id, x, y, building_type, capacity, built_year, years_remaining, zone_id)
            bid, bx, by, building_type, capacity, built_year, years_remaining, zone_id = building_data

            # Get screen position
            x, y = self._coord_to_screen(bx, by)

            # Calculate age factor for color darkening
            if building_type == "detached":
                lifespan = 30
                base_color = BUILDING_DETACHED_COLOR
            else:
                lifespan = 50
                base_color = BUILDING_APARTMENT_COLOR

            # Darken color based on remaining lifespan
            age_factor = max(BUILDING_OLD_TINT, years_remaining / lifespan)
            color = tuple(int(c * age_factor) for c in base_color)

            # Draw building based on type
            if building_type == "detached":
                self._draw_detached_house(x, y, color, years_remaining)
            else:
                self._draw_apartment(x, y, color, capacity, years_remaining)

    def _draw_detached_house(self, x: int, y: int, color: tuple, years_remaining: int):
        """Draw a detached house (small house with roof)."""
        # House body
        house_width = 20
        house_height = 14
        pygame.draw.rect(self.screen, color,
                        (x - house_width // 2, y - house_height // 2,
                         house_width, house_height))

        # Roof (triangle)
        roof_color = tuple(max(0, c - 30) for c in color)
        roof_points = [
            (x - house_width // 2 - 3, y - house_height // 2),
            (x + house_width // 2 + 3, y - house_height // 2),
            (x, y - house_height // 2 - 12),
        ]
        pygame.draw.polygon(self.screen, roof_color, roof_points)

        # Door
        pygame.draw.rect(self.screen, (60, 40, 30),
                        (x - 3, y - 1, 6, house_height // 2 + 1))

        # Windows (left and right)
        pygame.draw.rect(self.screen, (180, 200, 220),
                        (x - house_width // 2 + 2, y - 4, 5, 4))
        pygame.draw.rect(self.screen, (180, 200, 220),
                        (x + house_width // 2 - 7, y - 4, 5, 4))

        # Remaining years indicator (small bar under the house)
        if years_remaining <= 5:
            bar_color = RED
        elif years_remaining <= 10:
            bar_color = (255, 165, 0)  # Orange
        else:
            bar_color = GREEN

        bar_width = min(house_width, int(house_width * years_remaining / 30))
        pygame.draw.rect(self.screen, bar_color,
                        (x - house_width // 2, y + house_height // 2 + 2,
                         bar_width, 3))

    def _draw_apartment(self, x: int, y: int, color: tuple, capacity: int, years_remaining: int):
        """Draw an apartment building (taller building based on capacity)."""
        # Building dimensions based on capacity
        building_width = 20
        floors = max(2, min(6, capacity // 3))  # 2-6 floors based on capacity
        floor_height = 8
        building_height = floors * floor_height

        # Building body
        pygame.draw.rect(self.screen, color,
                        (x - building_width // 2, y - building_height + floor_height,
                         building_width, building_height))

        # Building outline
        pygame.draw.rect(self.screen, tuple(max(0, c - 40) for c in color),
                        (x - building_width // 2, y - building_height + floor_height,
                         building_width, building_height), 1)

        # Windows (grid pattern)
        window_color = (180, 200, 220)
        for floor in range(floors):
            for w in range(3):
                wx = x - building_width // 2 + 3 + w * 6
                wy = y - building_height + floor_height + floor * floor_height + 2
                pygame.draw.rect(self.screen, window_color, (wx, wy, 4, 4))

        # Roof
        roof_color = tuple(max(0, c - 20) for c in color)
        pygame.draw.rect(self.screen, roof_color,
                        (x - building_width // 2 - 1, y - building_height + floor_height - 3,
                         building_width + 2, 3))

        # Remaining years indicator
        if years_remaining <= 10:
            bar_color = RED
        elif years_remaining <= 20:
            bar_color = (255, 165, 0)  # Orange
        else:
            bar_color = GREEN

        bar_width = min(building_width, int(building_width * years_remaining / 50))
        pygame.draw.rect(self.screen, bar_color,
                        (x - building_width // 2, y + floor_height + 1,
                         bar_width, 2))

    def _draw_map_background(self):
        """Draw the map area background."""
        # Map border
        pygame.draw.rect(
            self.screen,
            DARK_GRAY,
            (self.map_offset_x - 5, self.map_offset_y - 5, self.map_size + 10, self.map_size + 10),
            border_radius=10
        )
        # Map area
        pygame.draw.rect(
            self.screen,
            (20, 25, 30),
            (self.map_offset_x, self.map_offset_y, self.map_size, self.map_size),
            border_radius=5
        )
        # Grid lines
        for i in range(11):
            pos = self.map_offset_x + (i * self.map_size // 10)
            pygame.draw.line(
                self.screen, (40, 45, 50),
                (pos, self.map_offset_y),
                (pos, self.map_offset_y + self.map_size)
            )
            pos_y = self.map_offset_y + (i * self.map_size // 10)
            pygame.draw.line(
                self.screen, (40, 45, 50),
                (self.map_offset_x, pos_y),
                (self.map_offset_x + self.map_size, pos_y)
            )

    def _draw_people(self):
        """Draw all people with animation effects using age and gender-based pictograms."""
        year = int(self.current_year)
        fraction = self.current_year - year

        if year >= len(self.results):
            year = len(self.results) - 1
            fraction = 0

        current_data = self.results[year]

        # Draw dying people (fading out with red tint)
        if year + 1 < len(self.results) and year + 1 in self.deaths_by_year:
            for pid in self.deaths_by_year[year + 1]:
                if pid in self.all_people:
                    person = self.all_people[pid]
                    x, y = self._coord_to_screen(person["x"], person["y"])
                    age = year - person["birth_year"]
                    gender = person["gender"]
                    alpha = int(255 * (1 - fraction))
                    # Blend age color with red for dying effect
                    _, age_color = get_age_group(age)
                    color = (
                        int(RED[0] * fraction + age_color[0] * (1 - fraction)),
                        int(RED[1] * fraction + age_color[1] * (1 - fraction)),
                        int(RED[2] * fraction + age_color[2] * (1 - fraction)),
                    )
                    PictogramRenderer.draw(self.screen, x, y, age, gender, color_override=color, alpha=alpha)

        # Draw living people
        for person_data in current_data["people"]:
            # 6-tuple: (id, x, y, birth_year, gender, household_id)
            pid, px, py, birth_year, gender, household_id = person_data
            x, y = self._coord_to_screen(px, py)
            age = year - birth_year

            # Check if this person is newly born this year
            if year in self.births_by_year and pid in self.births_by_year[year]:
                # Fade in effect for newborns
                if year == 0:
                    # Initial population - draw with full alpha
                    PictogramRenderer.draw(self.screen, x, y, age, gender)
                else:
                    alpha = int(255 * fraction) if fraction > 0 else 255
                    # Green tint for newborns
                    green_factor = max(0, 1 - fraction * 2)
                    _, age_color = get_age_group(age)
                    color = (
                        int(GREEN[0] * green_factor + age_color[0] * (1 - green_factor)),
                        int(GREEN[1] * green_factor + age_color[1] * (1 - green_factor)),
                        int(GREEN[2] * green_factor + age_color[2] * (1 - green_factor)),
                    )
                    scale = 1.0 + 0.5 * (1 - min(fraction * 2, 1))
                    PictogramRenderer.draw(self.screen, x, y, age, gender, color_override=color, scale=scale, alpha=alpha)
            else:
                # Normal living person - draw with age and gender-appropriate pictogram
                PictogramRenderer.draw(self.screen, x, y, age, gender)

    def _draw_circle_alpha(self, x: int, y: int, radius: int, color: tuple, alpha: int):
        """Draw a circle with alpha transparency."""
        if alpha <= 0:
            return
        surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*color, alpha), (radius, radius), radius)
        self.screen.blit(surface, (x - radius, y - radius))

    def _draw_ui(self):
        """Draw UI elements."""
        year = int(self.current_year)
        if year >= len(self.results):
            year = len(self.results) - 1
        population = self.results[year]["population"]

        # Title
        title = self.font_large.render("Population Simulation", True, WHITE)
        self.screen.blit(title, (self.map_offset_x, 30))

        # Stats panel (right side)
        panel_x = self.map_offset_x + self.map_size + 50
        panel_y = 100

        # Year display
        year_text = self.font_large.render(f"Year: {year}", True, WHITE)
        self.screen.blit(year_text, (panel_x, panel_y))

        # Population display
        pop_text = self.font_large.render(f"Population: {population}", True, WHITE)
        self.screen.blit(pop_text, (panel_x, panel_y + 50))

        # Household stats
        if "household_count" in self.results[year]:
            household_count = self.results[year]["household_count"]
            avg_size = self.results[year]["avg_household_size"]
            household_text = self.font_medium.render(f"Households: {household_count}", True, LIGHT_GRAY)
            self.screen.blit(household_text, (panel_x, panel_y + 95))
            avg_text = self.font_small.render(f"Avg size: {avg_size:.1f}", True, GRAY)
            self.screen.blit(avg_text, (panel_x + 180, panel_y + 98))

        # Building stats
        if "detached_count" in self.results[year] and self.use_buildings:
            detached_count = self.results[year]["detached_count"]
            apartment_count = self.results[year]["apartment_count"]
            building_text = self.font_medium.render(
                f"Buildings: {detached_count + apartment_count}", True, LIGHT_GRAY)
            self.screen.blit(building_text, (panel_x, panel_y + 125))
            detail_text = self.font_small.render(
                f"Houses: {detached_count}  Apts: {apartment_count}", True, GRAY)
            self.screen.blit(detail_text, (panel_x, panel_y + 150))

        # Speed display
        speed_y = panel_y + 175 if self.use_buildings else panel_y + 130
        speed_text = self.font_medium.render(f"Speed: {self.speed:.1f}x", True, LIGHT_GRAY)
        self.screen.blit(speed_text, (panel_x, speed_y))

        # Status
        status = "Playing" if self.playing else "Paused"
        status_color = GREEN if self.playing else RED
        status_text = self.font_medium.render(status, True, status_color)
        status_y = speed_y + 35
        self.screen.blit(status_text, (panel_x, status_y))

        # Progress bar
        bar_y = self.map_offset_y + self.map_size + 30
        bar_width = self.map_size
        bar_height = 20

        # Background
        pygame.draw.rect(
            self.screen, DARK_GRAY,
            (self.map_offset_x, bar_y, bar_width, bar_height),
            border_radius=5
        )

        # Progress
        progress = self.current_year / self.total_years
        pygame.draw.rect(
            self.screen, BLUE,
            (self.map_offset_x, bar_y, int(bar_width * progress), bar_height),
            border_radius=5
        )

        # Age group legend
        legend_y = status_y + 50
        self._draw_age_legend(panel_x, legend_y)

        # Population graph with age group breakdown
        graph_y = legend_y + 140
        self._draw_population_graph(panel_x, graph_y, 450, 150)

        # Controls help
        help_y = self.height - 80
        controls = [
            "Controls:",
            "SPACE: Play/Pause  |  LEFT/RIGHT: Step year",
            "+/-: Speed  |  R: Reset  |  Q/ESC: Quit"
        ]
        for i, text in enumerate(controls):
            help_text = self.font_small.render(text, True, GRAY)
            self.screen.blit(help_text, (self.map_offset_x, help_y + i * 22))

    def _draw_age_legend(self, x: int, y: int):
        """Draw age group legend with male and female pictogram samples."""
        # Background - matches graph width
        pygame.draw.rect(self.screen, DARK_GRAY, (x, y, 450, 130), border_radius=5)

        # Title
        title = self.font_small.render("Age Groups (Male / Female)", True, LIGHT_GRAY)
        self.screen.blit(title, (x + 10, y + 8))

        # Legend items
        legend_items = [
            ("Infant", 0, INFANT_COLOR),
            ("Child", 10, CHILD_COLOR),
            ("Adult", 25, YOUNG_ADULT_COLOR),
            ("Middle", 50, MIDDLE_AGE_COLOR),
            ("Elder", 70, ELDER_COLOR),
        ]

        # Draw in single row with male and female for each
        for i, (label, age, color) in enumerate(legend_items):
            item_x = x + 15 + i * 88
            item_y = y + 55

            # Draw male pictogram
            PictogramRenderer.draw(self.screen, item_x, item_y, age, "male", scale=0.65)
            # Draw female pictogram
            PictogramRenderer.draw(self.screen, item_x + 25, item_y, age, "female", scale=0.65)

            # Draw label below
            label_text = self.font_small.render(label, True, color)
            label_rect = label_text.get_rect(centerx=item_x + 12)
            self.screen.blit(label_text, (label_rect.x, item_y + 25))

    def _draw_population_graph(self, x: int, y: int, width: int, height: int):
        """Draw a stacked area chart showing population by age group."""
        # Background
        pygame.draw.rect(self.screen, DARK_GRAY, (x, y, width, height), border_radius=5)

        # Get population data
        populations = [r["population"] for r in self.results]
        max_pop = max(populations) if populations else 1

        # Age groups in stacking order (bottom to top)
        age_groups_order = [
            ("elder", ELDER_COLOR),
            ("middle_age", MIDDLE_AGE_COLOR),
            ("young_adult", YOUNG_ADULT_COLOR),
            ("child", CHILD_COLOR),
            ("infant", INFANT_COLOR),
        ]

        graph_left = x + 10
        graph_right = x + width - 10
        graph_top = y + 25
        graph_bottom = y + height - 10
        graph_height = graph_bottom - graph_top
        graph_width = graph_right - graph_left

        # Draw stacked areas if we have data
        if len(self.age_group_data) > 1 and max_pop > 0:
            num_points = len(self.age_group_data)

            # Build cumulative stacks for each year
            for group_idx, (age_group, color) in enumerate(age_groups_order):
                # Create polygon points for this age group
                top_points = []
                bottom_points = []

                for i, data in enumerate(self.age_group_data):
                    px = graph_left + (i / (num_points - 1)) * graph_width

                    # Calculate cumulative values
                    cumulative_below = 0
                    cumulative_including = 0
                    for j, (ag, _) in enumerate(age_groups_order):
                        if j < group_idx:
                            cumulative_below += data[ag]
                        if j <= group_idx:
                            cumulative_including += data[ag]

                    # Convert to screen coordinates
                    bottom_y = graph_bottom - (cumulative_below / max_pop) * graph_height
                    top_y = graph_bottom - (cumulative_including / max_pop) * graph_height

                    top_points.append((px, top_y))
                    bottom_points.append((px, bottom_y))

                # Create polygon (top points forward, bottom points reversed)
                if top_points and bottom_points:
                    polygon_points = top_points + list(reversed(bottom_points))
                    if len(polygon_points) >= 3:
                        # Draw filled polygon with slight transparency
                        surface = pygame.Surface((width, height), pygame.SRCALPHA)
                        adjusted_points = [(p[0] - x, p[1] - y) for p in polygon_points]
                        pygame.draw.polygon(surface, (*color, 180), adjusted_points)
                        self.screen.blit(surface, (x, y))

            # Draw total population line on top
            total_points = []
            for i, pop in enumerate(populations):
                px = graph_left + (i / (num_points - 1)) * graph_width
                py = graph_bottom - (pop / max_pop) * graph_height
                total_points.append((px, py))
            if len(total_points) > 1:
                pygame.draw.lines(self.screen, WHITE, False, total_points, 2)

            # Current year marker
            current_idx = min(int(self.current_year), len(populations) - 1)
            marker_x = graph_left + (current_idx / (num_points - 1)) * graph_width
            pygame.draw.line(
                self.screen, RED,
                (marker_x, graph_top - 5), (marker_x, graph_bottom + 5), 2
            )

        # Labels
        label = self.font_small.render("Population by Age Group", True, LIGHT_GRAY)
        self.screen.blit(label, (x + 10, y + 5))

        # Show max population
        max_label = self.font_small.render(f"Max: {max_pop}", True, GRAY)
        self.screen.blit(max_label, (x + width - 80, y + 5))

    def handle_events(self) -> bool:
        """Handle pygame events. Returns False if should quit."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    return False
                elif event.key == pygame.K_SPACE:
                    self.playing = not self.playing
                elif event.key == pygame.K_RIGHT:
                    self.current_year = min(self.current_year + 1, self.total_years)
                elif event.key == pygame.K_LEFT:
                    self.current_year = max(self.current_year - 1, 0)
                elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    self.speed = min(self.speed * 1.5, 10.0)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    self.speed = max(self.speed / 1.5, 0.1)
                elif event.key == pygame.K_r:
                    self.current_year = 0
                    self.playing = False
        return True

    def update(self, dt: float):
        """Update animation state."""
        if self.playing:
            self.time_accumulator += dt * self.speed
            if self.time_accumulator >= 1.0:
                years_to_advance = int(self.time_accumulator)
                self.time_accumulator -= years_to_advance
                self.current_year += years_to_advance

                if self.current_year >= self.total_years:
                    self.current_year = self.total_years
                    self.playing = False

    def draw(self):
        """Draw everything."""
        self.screen.fill((15, 15, 20))
        self._draw_map_background()

        # Get current year data
        year = int(self.current_year)
        if year >= len(self.results):
            year = len(self.results) - 1
        current_data = self.results[year]

        # Draw zones first (background layer)
        if self.use_buildings and "zones" in current_data:
            self._draw_zones(current_data["zones"])

        # Draw buildings (middle layer)
        if self.use_buildings and "buildings" in current_data:
            self._draw_buildings(current_data["buildings"], year)

        # Draw people (top layer)
        self._draw_people()
        self._draw_ui()
        pygame.display.flip()

    def run(self):
        """Main loop."""
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0  # Delta time in seconds

            running = self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()


def main():
    """Entry point with default or command line parameters."""
    from simulation import AGE_DISTRIBUTIONS

    # Default parameters
    initial_population = 200
    birth_rate = 0.025
    death_rate = 0.02
    years = 100
    seed = 42
    age_distribution = "japan"
    use_life_table = True
    use_households = True
    use_buildings = True

    # Simple command line parsing
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--population" and i + 1 < len(args):
            initial_population = int(args[i + 1])
            i += 2
        elif args[i] == "--birth-rate" and i + 1 < len(args):
            birth_rate = float(args[i + 1])
            i += 2
        elif args[i] == "--death-rate" and i + 1 < len(args):
            death_rate = float(args[i + 1])
            i += 2
        elif args[i] == "--years" and i + 1 < len(args):
            years = int(args[i + 1])
            i += 2
        elif args[i] == "--seed" and i + 1 < len(args):
            seed = int(args[i + 1])
            i += 2
        elif args[i] == "--age-dist" and i + 1 < len(args):
            age_distribution = args[i + 1]
            i += 2
        elif args[i] == "--no-life-table":
            use_life_table = False
            i += 1
        elif args[i] == "--no-households":
            use_households = False
            i += 1
        elif args[i] == "--no-buildings":
            use_buildings = False
            i += 1
        elif args[i] == "--help":
            print("Population Simulation Visualizer")
            print("\nUsage: python visualizer.py [options]")
            print("\nOptions:")
            print("  --population N    Initial population (default: 200)")
            print("  --birth-rate R    Birth rate 0-1 (default: 0.025)")
            print("  --death-rate R    Flat death rate, used with --no-life-table (default: 0.02)")
            print("  --years N         Simulation years (default: 100)")
            print("  --seed N          Random seed (default: 42)")
            print("  --age-dist TYPE   Initial age distribution (default: japan)")
            print("  --no-life-table   Use flat death rate instead of Japan life table")
            print("  --no-households   Disable household system (use random positions)")
            print("  --no-buildings    Disable building/zone system")
            print("\nAge distribution types:")
            for key, value in AGE_DISTRIBUTIONS.items():
                print(f"    {key:12} - {value['name']}")
            print("\nHouseholds:")
            print("  By default, people are organized into households (1-person, couples, families).")
            print("  Household members are displayed near each other.")
            print("  Use --no-households to use random positions for each person.")
            print("\nBuildings:")
            print("  By default, buildings are simulated with zoning and lifespan.")
            print("  Detached houses (30-year lifespan) in the left zone.")
            print("  Apartment buildings (50-year lifespan) in the right zone.")
            print("  Use --no-buildings to disable building visualization.")
            print("\nMortality:")
            print("  By default, uses Japan life table with age/gender-specific mortality.")
            print("  Young people have low mortality, elderly have high mortality.")
            print("  Use --no-life-table to use a flat death rate for all ages.")
            print("\nControls:")
            print("  SPACE       Play/Pause")
            print("  LEFT/RIGHT  Step year backward/forward")
            print("  +/-         Increase/decrease speed")
            print("  R           Reset to year 0")
            print("  Q/ESC       Quit")
            sys.exit(0)
        else:
            i += 1

    visualizer = PopulationVisualizer(
        initial_population=initial_population,
        birth_rate=birth_rate,
        death_rate=death_rate,
        years=years,
        seed=seed,
        age_distribution=age_distribution,
        use_life_table=use_life_table,
        use_households=use_households,
        use_buildings=use_buildings,
    )
    visualizer.run()


if __name__ == "__main__":
    main()

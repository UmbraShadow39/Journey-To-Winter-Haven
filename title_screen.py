import pygame
import sys
import os

BASE_W = 384
BASE_H = 216
FPS = 60

WHITE = (255 ,255 , 255)
LIGHT_GRAY = (180, 180 , 190)
CYAN_GLOW = (130, 210, 230)
DIM_BLUE = (80, 100, 120)
BLACK = (0, 0, 0)

ASSET_DIR = os.path.join(os.path.dirname(__file__), "Art assets")
BG_FILE   = os.path.join(ASSET_DIR, "Journey Intro.png")

def load_background(path, scale):
    if not os.path.exists(path):
        print(f"WARNING: {path} not found -- using fallback")
        fallback = pygame.Surface((BASE_W * scale, BASE_H * scale))
        fallback.fill((15, 15 ,30))
        return fallback
    raw = pygame.image.load(path).convert()
    scaled = pygame.transform.scale(raw, (BASE_W * scale, BASE_H * scale))
    return scaled

MENU_ITEMS = [
    ("New Game", "new_game"),
    ("Leaderboard", "leaderboard"),
    ("Quit", "quit"),
]
def draw_text_centered(surface, text, font, color, y):
    rendered = font.render(text, False, color)
    rect = rendered.get_rect(centerx=surface.get_width() // 2, top=y)
    surface.blit(rendered, rect)
    return rect

def draw_menu(surface, font, items, selected_index, start_y, spacing):
    rects = []
    for i, (label, _value) in enumerate(items):
        y = start_y + i * spacing
        if i == selected_index:
            color = CYAN_GLOW
            display_text = f"> {label} <"
        else:
            color = DIM_BLUE
            display_text = label

        rect = draw_text_centered(surface, display_text, font, color, y)
        rects.append(rect)
    return rects

def run_title_screen(screen, clock, scale):
    screen_w = screen.get_width()
    screen_h = screen.get_height()
    

    background = load_background(BG_FILE, scale)
    title_font = pygame.font.Font(None, 20 * scale)
    subtitle_font = pygame.font.Font(None, 14 * scale)
    menu_font = pygame.font.Font(None, 11 * scale )

    selected = 0

    title_y = int(screen_h * 0.45)
    subtitle_y = title_y + 22 * scale
    menu_y = subtitle_y + 26 * scale
    menu_spacing = 12 * scale

    menu_rects = []

    while True:
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(MENU_ITEMS)

                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(MENU_ITEMS)

                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    choice = MENU_ITEMS[selected][1]
                    if choice == "quit":
                        return "quit"
                        
                    else:
                        return choice
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, rect in enumerate(menu_rects):
                    if rect.collidepoint(event.pos):
                        choice = MENU_ITEMS[i][1]
                        if choice == "quit":
                            return "quit"
                        else:
                            return choice


        screen.blit(background, (0, 0))
        draw_text_centered(screen, "Journey To Winter Haven", title_font, WHITE, title_y)

        draw_text_centered(screen, "A New Champion Rises", subtitle_font, LIGHT_GRAY, subtitle_y)

        menu_rects = draw_menu(screen, menu_font, MENU_ITEMS, selected, menu_y, menu_spacing)

        pygame.display.flip()
        clock.tick(FPS)

if __name__ == "__main__":
    pygame.init()
    scale = 3
    screen = pygame.display.set_mode((BASE_W * scale, BASE_H * scale))
    clock = pygame.time.Clock()
    print(run_title_screen(screen, clock, scale))
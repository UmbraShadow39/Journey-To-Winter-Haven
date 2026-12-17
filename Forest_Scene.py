import pygame
import sys
import os

BASE_W = 384
BASE_H = 216
FPS = 60

ASSET_DIR = os.path.join(os.path.dirname(__file__), "Art assets")
FOREST_BG = os.path.join(ASSET_DIR, "Forest Scene.png")

WHITE = (255 ,255 , 255)
CYAN_GLOW = (130, 210, 230)
BLACK = (0, 0, 0)

def load_background(path, scale):
    if not os.path.exists(path):
        fallback = pygame.Surface((BASE_W * scale, BASE_H * scale))
        fallback.fill((15, 15 ,30))
        return fallback
    raw = pygame.image.load(path).convert()
    scaled = pygame.transform.scale(raw, (BASE_W * scale, BASE_H * scale))
    return scaled

def wrap_text(text, font, max_width):  
    words = text.split(' ')
    lines = []
    current_line = ''
    for word in words:
        test_line = current_line + word + ' '
        if font.size(test_line)[0] <= max_width:
            current_line = test_line
        else:
            lines.append(current_line.strip())
            current_line = word + ' '
    if current_line:
        lines.append(current_line.strip())
    return lines
def play_pages(screen, clock, scale, font, prompt_font, background, pages):
    page = 0
    screen_w = screen.get_width()
    screen_h = screen.get_height()
    while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        page += 1
                        if page >= len(pages):
                            return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    page += 1
                    if page >= len(pages):
                        return
    
            # --- drawing code goes RIGHT HERE ---
            screen.blit(background, (0, 0))
    
            text_box = pygame.Surface((screen_w, screen_h // 4))
            text_box.set_alpha(180)
            text_box.fill(BLACK)
            screen.blit(text_box, (0, screen_h - screen_h // 4))
    
            wrapped = wrap_text(pages[page], font, screen_w - 40)
            box_top = screen_h - screen_h // 4
            line_height = font.get_height()
            start_y = box_top + 10
    
            for i, line in enumerate(wrapped):
                story_text = font.render(line, True, WHITE)
                text_rect = story_text.get_rect(centerx=screen_w // 2, y=start_y + i * line_height)
                screen.blit(story_text, text_rect)
            prompt = prompt_font.render("Tap or press Enter to continue...", True, CYAN_GLOW)
            prompt_rect = prompt.get_rect(centerx=screen_w // 2, bottom=screen_h - 10)
            screen.blit(prompt, prompt_rect)
    
            pygame.display.flip()
            clock.tick(FPS)

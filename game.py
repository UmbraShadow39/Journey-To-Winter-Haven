import pygame
import sys

from title_screen import run_title_screen
from ashenvale_gate import run_ashenvale_gate

BASE_W = 384
BASE_H = 216
FPS = 60

def get_best_scale(base_w, base_h):
    display_info = pygame.display.Info()
    max_w = display_info.current_w
    max_h = display_info.current_h
    scale_w = max_w // base_w
    scale_h = max_h // base_h
    return max(1, min(scale_w, scale_h))



def main():
    pygame.init()
    scale = get_best_scale(BASE_W, BASE_H)
    screen = pygame.display.set_mode((BASE_W * scale, BASE_H * scale))
    pygame.display.set_caption("Journey To Winter Haven")
    clock = pygame.time.Clock()

    scene = "title_screen"
    while scene != "quit":
        if scene == "title_screen":
            scene = run_title_screen(screen, clock, scale)
        elif scene == "new_game":
            scene, sex = run_ashenvale_gate(screen, clock, scale)
        elif scene == "day_one":
            pygame.quit()
            import subprocess
            subprocess.run(["python", "Journey_To_Winter_Haven_v_08_05.py"])
            scene = "quit"

        else: scene = "quit"
    pygame.quit()
    sys.exit()



if __name__ == "__main__":
    main()
            
        



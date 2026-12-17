import pygame
import sys
import os
import datetime

BASE_W = 384
BASE_H = 216
FPS = 60

ASSET_DIR = os.path.join(os.path.dirname(__file__), "Art assets")
GATE_BG = os.path.join(ASSET_DIR, "Ashenvale Gates.png")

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

WAKE_UP = ["The city of Ashenvale stirs in the early dawn, fresh fires are started in hearths."
               "The cold morning air carries the scent of hearth smoke on the wind — the kind of smell that warns of snow."
               "The guards switch shifts, and the day watch begins."

               "Your feet touch the cold stone floor of your room as you prepare for your journey.",
               "This is an exciting day. You are ready to start your first quest."
               "Elwyn, your mother, prepares you a special breakfast - Oatmeal and berries"

               "Winter is waning but most of the families fresh produce is gone."
               "You savor every bite knowing it may be a while before you will have,"
               "another home-cooked meal.",

               "The iron portcullis groans upwards... the road awaits."
               "Beyond the walls, the Ashenvale forest stretches onward towards the Frost Back Mountains."
               "Frost Veil Peak towers above the rest of the mountain range."

               "Frost Veil Peak home of the master dwarven blacksmiths. Ash from the peak slowly drifts down across the forests.",
               "A volcano that has never quite gone silent."
               "Day One begins."]
ASHENVALE_INTRO = [
    "Cold morning light filters through the eastern gate of Ashenveil. "
    "Ash drifts down from Frostveil Peak in the distance — fine grey flakes "
    "carried on the wind from somewhere high on the mountain that has never "
    "fully gone quiet. It settles on your shoulders, on the cobblestones, "
    "on the worn leather of your traveling pack.",

    "You are nineteen. A greenhorn of the Ashen Vanguard, the city's storied "
    "adventurer guild. Today you leave on your first quest — a scouting run "
    "through the Ashen Frost Forest to a place called Winter Haven.",
]
ALDRIC_MALE_PAGES = [
    "Aldric meets you at the gate. He gives your gear a quick once-over. "
    "\"Tighten those straps,\" he says. \"Tighter restricts movement a little "
    "but reduces noise.\" Winter Haven is your destination. Rumors of a dungeon "
    "have been circulating for a while. Go investigate. A simple scouting mission.",

    "Aldric grasps your shoulder tighter than usual. \"The roads have been extra "
    "quiet recently. Watch your back and come back in one piece.\" He pauses. "
    "\"If anything happens to you out there, your mother will never let me "
    "hear the end of it.\" ",
    "\"Finish the mission, collect your reward.\" He pauses. \"I know you've "
    "been eyeing the baker's daughter.\" Aldric walks away before you can respond.",
]

ALDRIC_FEMALE_PAGES = [
    "Aldric meets you at the gate, his hands resting by his side. "
    "He gives your pack a thorough look. Checking to make sure everything "
    "is secured. A loose strap here, a shiny bit there. You glance at "
    "your dad. \"Dad, stop it. I will be ok.\" "
    "\"I'm sorry, honey. I know you're capable.\"",

    "\"The mission is a simple scouting mission. Walk to Winter Haven "
    "and look into the rumors of a dungeon nearby. Be extra careful on "
    "the road there. Travelers have been reporting the forest has been "
    "especially quiet recently.\"",

    "Aldric gives you a quick hug and starts to walk away. \"By the way, "
    "the butcher's son was asking about you.\" Before you can respond, "
    "Aldric disappears behind the city gates.",
]

ELWYN_MALE_PAGES = [
    "Elwyn is waiting for you just outside the city gates, her basket full "
    "of herbs. She hands you a special flask engraved with her family's crest. "
    "\"I made this for you for your first adventure. It's a secret family "
    "recipe handed down from mother to child. I call it Frost Tonic, made "
    "from the essence of the forest and mountains.\"",

    "\"I pray you won't need it.\" She gives you a warm hug and a gentle "
    "kiss on the cheek. \"Hurry back. It's about time I passed this "
    "knowledge on to you.\"",
]

ELWYN_FEMALE_PAGES = [
    "Before you left this morning, Elwyn told you to meet her outside "
    "the city gates. She said she had a special gift for you. You meet "
    "Elwyn near some ashen trees and she hands you an exquisite flask "
    "embroidered with her family crest.",

    "\"This is the flask my mom gave me when I set off on my first "
    "adventure. It has one of our secret family recipes hidden within.\" "
    "She whispers in your ear a secret word. \"Try it,\" she says. "
    "You whisper the word and the flask lights up. It reads "
    "Frost Tonic Recipe...",

    "\"I know you have to leave, but this way I know you will be ok.\" "
    "She gives you a long hug. \"Be safe out there. If anything serious "
    "happened to you, your father would be lost.\"",
]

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

def show_sex_menu(screen, clock, scale, font, prompt_font, background):
    screen_w = screen.get_width()
    screen_h = screen.get_height()

    choices = ["Male", "Female"
               ]
    selected = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(choices)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(choices)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    return choices[selected]
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mx, my = event.pos
                    box_top_check = screen_h - screen_h // 4
                    line_h = font.get_height()
                    for i, label in enumerate(choices):
                        item_y = box_top_check + 10 + line_h * (i + 1)
                        if item_y <= my <= item_y + line_h:
                            return choices[i]
            if event.type == pygame.MOUSEMOTION:
                    mx, my = event.pos
                    box_top_check = screen_h - screen_h // 4
                    line_h = font.get_height()
                    for i, label in enumerate(choices):
                        item_y = box_top_check + 10 + line_h * (i + 1)
                        if item_y <= my <= item_y + line_h:
                            selected = i
        # --- drawing code goes RIGHT HERE ---
        screen.blit(background, (0, 0))

        text_box = pygame.Surface((screen_w, screen_h // 4))
        text_box.set_alpha(180)
        text_box.fill(BLACK)
        screen.blit(text_box, (0, screen_h - screen_h // 4))

        
        box_top = screen_h - screen_h // 4
        line_height = font.get_height()
        start_y = box_top + 10

        header = font.render("Choose your hero:", True, WHITE)
        header_rect = header.get_rect(centerx=screen_w // 2, y=start_y)
        screen.blit(header, header_rect)

        for i, label in enumerate(choices):
            if i == selected:
                color = CYAN_GLOW
            else:
                color = WHITE
            y = start_y + line_height * (i + 1)
            text = font.render(label, True, color)
            text_rect = text.get_rect(centerx=screen_w // 2, y=y)
            screen.blit(text, text_rect)
        pygame.display.flip()
        clock.tick(FPS)


def run_ashenvale_gate(screen, clock, scale):
    background = load_background(GATE_BG, scale)
    font = pygame.font.Font(None, 10 * scale)
    prompt_font = pygame.font.Font(None, 8 * scale)
    play_pages(screen, clock, scale, font, prompt_font, background, WAKE_UP)
    play_pages(screen, clock, scale, font, prompt_font, background, ASHENVALE_INTRO)
    sex = show_sex_menu(screen, clock, scale, font, prompt_font, background )
    if sex == "Male":
        play_pages(screen, clock, scale, font, prompt_font, background, ALDRIC_MALE_PAGES)
    else:
        play_pages(screen, clock, scale, font, prompt_font, background, ALDRIC_FEMALE_PAGES)
    if sex == "Male":
        play_pages(screen, clock, scale, font, prompt_font, background, ELWYN_MALE_PAGES)
    else:
        play_pages(screen, clock, scale, font, prompt_font, background, ELWYN_FEMALE_PAGES)
    return "day_one", sex
     
      





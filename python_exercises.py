# python_exercises.py — JTWH Learning Module
# Fill-in-the-blank exercises based on code worked on in sessions.
# Difficulty: ★ (beginner) through ★★★★★ (expert)
# Each exercise is SELF-CONTAINED — no codebase knowledge needed.
# DO NOT look at answers — work through them yourself!

# ============================================================
# SESSION: September 20, 2026
# Topics: D&D-style dice rolls, story flags (sets), random weighted
#         selection, Equipment attributes, combat state tracking
# ============================================================

# ── EXERCISE 1 ── ★★
# CONCEPT: Using sets for one-time event tracking (story flags)
#
# A game uses a set called `story_flags` to track events that
# should only happen once per run. Write a function that checks
# if a scene has played, and if not, marks it as played and
# returns True. If it already played, return False.
#
# Fill in the blanks:

def should_play_scene(story_flags, scene_name):
    if scene_name _____ story_flags:    # check if already in the set
        return _____
    story_flags._____(scene_name)       # add it to the set
    return _____


# ── EXERCISE 2 ── ★★
# CONCEPT: D20 dice rolls with modifiers (D&D-style checks)
#
# In D&D, a strength check rolls a 20-sided die and adds a
# modifier. The total is compared against a DC (difficulty class).
# If total >= DC, the check succeeds.
#
# Write a function that takes a modifier and a DC, rolls a d20,
# and returns a tuple of (roll, total, succeeded).
#
# Fill in the blanks:

import random

def strength_check(modifier, dc):
    roll = random._____(1, _____)       # roll 1-20
    total = roll _____ modifier         # add the modifier
    succeeded = total _____ dc          # compare against DC
    return (roll, total, succeeded)


# ── EXERCISE 3 ── ★★★
# CONCEPT: Deriving a modifier from a stat (lookup table pattern)
#
# Monsters don't have a STR stat, so we derive one from their
# max attack value. Low ATK = weak = negative modifier.
# High ATK = strong = positive modifier.
#
# Complete the function using if/elif/else:
#   ATK 1-4  → modifier -1
#   ATK 5-7  → modifier  0
#   ATK 8-11 → modifier +2
#   ATK 12+  → modifier +4

def get_str_modifier(max_atk):
    if max_atk _____ 4:
        return _____
    _____ max_atk <= 7:
        return _____
    elif max_atk _____ _____:
        return _____
    _____:
        return _____


# ── EXERCISE 4 ── ★★★
# CONCEPT: Weighted random selection (trick-or-treat mechanic)
#
# A candy has a 70% chance of giving a buff and a 30% chance
# of giving a debuff. If it's a buff, pick a random stat from
# a weighted list. If it's a debuff, pick a random core stat.
#
# Fill in the blanks:

def eat_candy_corn():
    roll = random._____()                    # random float 0.0-1.0
    if roll _____ 0.70:                       # 70% chance
        # Buff — pick from weighted options
        buff_table = ["hp", "hp", "hp",       # 30% weight (3/10)
                      "atk", "atk",            # 20% weight
                      "def", "def",            # 20% weight
                      "ap", "ap",              # 20% weight
                      "magic_res"]             # 10% weight
        stat = random._____(buff_table)        # pick one at random
        return ("buff", stat)
    else:
        # Debuff — equal chance across 4 core stats
        core = ["hp", "atk", "def", "ap"]
        stat = random._____(core)
        return ("_____", stat)


# ── EXERCISE 5 ── ★★★★
# CONCEPT: Multi-turn combat state machine (entangle mechanic)
#
# An entangle effect lasts multiple turns. Each turn:
#   - Turn 1: enemy is locked, no damage
#   - Turn 2+: deal vine damage, then enemy tries to break free
#   - If turns run out, entangle ends automatically
#
# Fill in the blanks to process one tick of entangle:

def tick_entangle(enemy_hp, current_turn, turns_remaining, vine_dmg, dc):
    """
    Returns: (new_hp, new_turn, new_remaining, result)
    result is 'skip', 'broke_free', or 'expired'
    """
    current_turn _____ 1                        # increment turn counter
    turns_remaining _____ 1                      # decrement remaining

    if current_turn == _____:                    # first turn = pure lockdown
        if turns_remaining <= 0:
            return (enemy_hp, current_turn, 0, "expired")
        return (enemy_hp, current_turn, turns_remaining, "_____")

    # Turns 2+: vine damage first
    enemy_hp _____ vine_dmg                      # subtract vine damage

    # Strength check to break free
    roll = random.randint(1, 20)
    if roll _____ dc:                            # meet or beat DC = escape
        return (enemy_hp, current_turn, 0, "_____")

    # Failed check
    if turns_remaining _____ 0:                  # out of turns
        return (enemy_hp, current_turn, 0, "expired")

    return (enemy_hp, current_turn, turns_remaining, "skip")


# ── EXERCISE 6 ── ★★★★★
# CONCEPT: Charge-based item with rarity scaling
#
# A Pumpkin Vine Totem has charges that scale with rarity.
# The player can reload charges for 1 candy each.
# Write a function that tries to reload N charges, spending
# candy, without exceeding max_charges.
# Returns (charges_added, candy_spent).

def reload_totem(current_charges, max_charges, requested, candy_available):
    # Can't add more than max allows
    room = max_charges _____ current_charges     # how many slots are open
    # Can't add more than player can afford
    affordable = _____(requested, candy_available) # min of requested and affordable
    # Can't add more than room allows
    actual = _____(affordable, _____)             # min of affordable and room
    return (actual, _____)                         # charges added = candy spent


# ============================================================
# SESSION: September 25, 2026
# Topics: range() function, accumulator pattern (running totals),
#         modulus operator (%), FizzBuzz logic, if/elif ordering
# ============================================================

# ── EXERCISE 7 ── ★
# CONCEPT: range() bounds — inclusive lower, exclusive upper
#
# The range(a, b) function gives numbers from a up to but NOT
# including b. Fill in the range so this loop prints 1 through 50
# (including 50).
#
# Fill in the blanks:

# for number in range(_____, _____):
#     print(number)


# ── EXERCISE 8 ── ★★
# CONCEPT: Accumulator pattern — building a running total
#
# You need a variable OUTSIDE the loop that survives between
# iterations. The loop adds to it each pass.
#
# Calculate the sum of all numbers from 1 to 200 (inclusive).
# Fill in the blanks:

# total = _____                        # start the bucket at zero
# for number in range(1, _____):       # include 200
#     total _____ number               # add current number to bucket
# print(total)


# ── EXERCISE 9 ── ★★
# CONCEPT: Modulus operator — checking divisibility
#
# The % operator gives the REMAINDER of division.
# A number is divisible by another when the remainder is 0.
#
# Write a function that returns True if a number divides evenly
# by a given divisor, False otherwise.
#
# Fill in the blanks:

def is_divisible(number, divisor):
    return number _____ divisor _____ 0    # remainder equals zero?


# ── EXERCISE 10 ── ★★★
# CONCEPT: FizzBuzz — ordering conditional checks correctly
#
# Print numbers 1-30. If divisible by 3, print "Fizz".
# If divisible by 7, print "Buzz". If divisible by BOTH
# 3 and 7, print "FizzBuzz".
#
# IMPORTANT: The order of checks matters! The hardest
# condition to satisfy must be checked FIRST.
#
# Fill in the blanks:

# for number in range(1, _____):
#     if number % _____ == 0:           # check BOTH first (hardest)
#         print("_____")
#     _____ number % 3 == 0:            # then check 3
#         print("Fizz")
#     _____ number % _____ == 0:        # then check 7
#         print("Buzz")
#     _____:                            # everything else
#         print(number)


# ── EXERCISE 11 ── ★★★
# CONCEPT: Accumulator + conditional — counting specific items
#
# Count how many numbers between 1 and 100 are divisible by
# BOTH 3 and 5. Use the accumulator pattern but only add to
# the counter when the condition is met.
#
# Fill in the blanks:

# count = _____
# for number in range(_____, _____):
#     if number % _____ == 0 _____ number % _____ == 0:
#         count _____ 1
# print(f"There are {count} numbers divisible by both 3 and 5")


# ── EXERCISE 12 ── ★★★★
# CONCEPT: Combining range, accumulator, and modulus
#
# A Halloween vendor charges candy based on monster tier.
# Given a list of defeated monster tiers, calculate the
# total candy earned. Rules:
#   - Tier 1 monsters: 1 candy each
#   - Tier 2 monsters: 2 candy each
#   - Tier 3 monsters: 3 candy each
#   - Bonus: if the kill number is divisible by 5 (every
#     5th kill), award 1 extra candy
#
# Fill in the blanks:

def calculate_candy(tier_list):
    total_candy = _____
    for kill_number in range(_____, len(tier_list) + _____):
        tier = tier_list[kill_number _____ 1]     # lists are 0-indexed
        total_candy _____ tier                     # add tier-based candy
        if kill_number _____ 5 == _____:           # every 5th kill
            total_candy += _____                   # bonus candy
    return total_candy


# ============================================================
# SESSION: September 29, 2026
# Topics: for loops with functions, attribute name matching,
#         flag-based flow control, getattr with defaults,
#         conditional display (HUD pattern)
# ============================================================

# ── EXERCISE 13 ── ★
# CONCEPT: for loops calling functions (Reeborg's World pattern)
#
# You have a function `harvest_row()` that picks all the crops
# in one row of a farm. Write a for loop that calls it for
# every row in a 6-row field. Use the variable name `row`.
#
def harvest_row():
    pass  # pretend this picks crops

for _____ in _____(6):
    _____()


# ── EXERCISE 14 ── ★★
# CONCEPT: getattr with defaults for safe attribute access
#
# A player object might or might not have a `halloween_candy`
# attribute. Write code that safely reads it (defaulting to 0)
# and prints "🎃 Halloween Candy: X" ONLY if they have some.
# Use getattr.
#
class Player:
    pass

p = Player()
p.halloween_candy = 12

candy = _____(p, "_____", _____)
if _____ > _____:
    print(f"🎃 Halloween Candy: {_____}")


# ── EXERCISE 15 ── ★★★
# CONCEPT: Flag-based flow control (Halloween tournament pattern)
#
# A game picks enemies from a normal pool OR a special pool
# based on a flag. Fill in the blanks so the function returns
# "Goblin" normally, but "Pumpkin" when the warrior has
# `halloween_mode` set to True.
#
def pick_enemy(warrior):
    if _____(warrior, "___________", _____):
        pool = ["Pumpkin", "Ghost", "Witch"]
    _____:
        pool = ["Goblin", "Rat", "Wolf"]
    import random
    return random.choice(_____)


# ── EXERCISE 16 ── ★★★
# CONCEPT: Attribute name consistency (the Vine Totem bug)
#
# A weapon builder sets `vine_dc` on an item, but the combat
# code checks `entangle_dc`. This is a real bug pattern.
# Fix the combat function to check the CORRECT attribute name.
#
class Weapon:
    def __init__(self):
        self.vine_dc = 15       # builder sets this
        self.vine_charges = 3   # builder sets this

def try_entangle(weapon, enemy):
    # BUG: these attribute names don't match the builder!
    dc = getattr(weapon, "entangle_dc", 0)
    charges = getattr(weapon, "entangle_charges", 0)
    if charges > 0 and dc > 0:
        print(f"Entangle at DC {dc}!")
        return True
    print("No entangle available.")
    return False

# Fix: change the getattr calls to use "________" and "_____________"


# ── EXERCISE 17 ── ★★★★
# CONCEPT: Building something AND using it (import + call pattern)
#
# This is the pattern you hit THREE times this session:
# importing but not calling, building but not printing.
# Fill in the blanks to make the set bonus actually apply.
#
def apply_wolf_bonus(warrior):
    warrior.defence += 2

def apply_halloween_bonus(warrior):
    warrior.max_hp += 6

def apply_all_bonuses(warrior):
    apply_wolf_bonus(warrior)
    # Import the Halloween bonus (pretend it's in another file)
    # For this exercise, it's already defined above.
    # The mistake is: we reference it but never CALL it.
    # Fill in the blank to actually run it:
    _____(warrior)

class Warrior:
    def __init__(self):
        self.defence = 5
        self.max_hp = 30

w = Warrior()
apply_all_bonuses(w)
# After running: w.defence should be 7, w.max_hp should be 36
# print(f"DEF: {w.defence}, HP: {w.max_hp}")


# ============================================================
# SESSION: October 13, 2026
# Topics: .index() method, for loops over strings, parameters
#         vs arguments, string building with +=, Caesar cipher,
#         monster class inheritance, MONSTER_TYPES format,
#         decaying DoT formula design
# ============================================================

# ── EXERCISE 18 ── ★
# CONCEPT: .index() — finding a position in a list
#
# The .index() method finds WHERE something is in a list.
# It returns the position number (starting from 0).
#
# Given a list of potions, find the position of "fire_resist"
# and print it.
#
# Fill in the blanks:

potions = ["heal", "mana", "fire_resist", "antidote", "strength"]
position = potions._____(_____)
# print(position)  # should print 2


# ── EXERCISE 19 ── ★★
# CONCEPT: for loop over a string — one character at a time
#
# A for loop can iterate through a string letter by letter.
# Count how many vowels are in a word.
#
# Fill in the blanks:

def count_vowels(word):
    vowels = "aeiou"
    count = _____
    for _____ in word:
        if letter _____ vowels:
            count _____ 1
    return count

# count_vowels("hobgoblin") should return 3


# ── EXERCISE 20 ── ★★
# CONCEPT: String building with += (Caesar cipher pattern)
#
# Build a new string one character at a time using +=.
# Write a function that takes a word and returns it with
# every other letter capitalized: "archer" → "aRcHeR"
#
# Fill in the blanks:

def alternating_caps(word):
    result = _____                          # start with empty string
    for i in range(len(word)):
        if i % 2 == 0:
            result _____ word[i].lower()    # even positions: lowercase
        else:
            result _____ word[i]._____()    # odd positions: uppercase
    return result

# alternating_caps("archer") should return "aRcHeR"


# ── EXERCISE 21 ── ★★★
# CONCEPT: Parameters vs arguments
#
# Parameters are the NAMES in a function definition.
# Arguments are the VALUES you pass when calling it.
#
# This function is defined with parameters but called wrong.
# Fix the CALL (not the function) so it works.
#
# Function definition — do NOT change this:
def create_monster(name, hp, attack):
    return f"{name}: {hp}HP, {attack}ATK"

# Fix these calls — the arguments are in the wrong order
# or using the wrong values:
# result1 = create_monster(25, "Goblin", 6)     # name should be first!
# result2 = create_monster("Slime", 8, 18)      # hp and atk are swapped!

# Corrected calls (fill in the blanks):
# result1 = create_monster(_____, _____, _____)  # "Goblin", 25hp, 6atk
# result2 = create_monster(_____, _____, _____)  # "Slime", 18hp, 8atk


# ── EXERCISE 22 ── ★★★
# CONCEPT: .index() + list lookup (the Caesar cipher 3-step)
#
# The Caesar cipher uses three steps:
#   1. Find WHERE the letter is (.index)
#   2. Add the shift to that position
#   3. Look up the NEW letter at the shifted position
#
# Shift each letter in a word forward by `shift` positions
# in the alphabet. Wrap around using % 26.
#
# Fill in the blanks:

alphabet = "abcdefghijklmnopqrstuvwxyz"

def shift_word(word, shift):
    result = ""
    for letter in _____:
        position = alphabet._____(letter)         # step 1: find position
        new_position = (position + _____) % 26    # step 2: shift + wrap
        new_letter = alphabet[_____]              # step 3: look up new letter
        result += _____                           # add to result
    return result

# shift_word("abc", 3) should return "def"
# shift_word("xyz", 2) should return "zab"


# ── EXERCISE 23 ── ★★★
# CONCEPT: Monster class inheritance (JTWH pattern)
#
# All monsters subclass Monster and call super().__init__()
# with their stats. Fill in the blanks to create a
# "Swamp Toad" monster with 15 HP, 3-5 ATK, 1 DEF, 3 AP.
#
# Fill in the blanks:

# class Swamp_Toad(_____):
#     def __init__(self):
#         _____.__init__(
#             name="_____",
#             hp=_____,
#             min_atk=_____,
#             max_atk=_____,
#             gold=0,
#             xp=12,
#             essence=["swamp toad essence"],
#             defence=_____,
#             ap=_____
#         )


# ── EXERCISE 24 ── ★★★★
# CONCEPT: MONSTER_TYPES tuple format and difficulty exclusivity
#
# MONSTER_TYPES uses 3-tuples: (ClassName, tier, difficulty)
# - tier is a weight number (1=common, 2=uncommon, etc.)
# - difficulty is None for all players, or a string like
#   "warrior" to restrict to that difficulty
#
# Which of these entries are CORRECT? Mark True or False:

# entry_a = (Swamp_Toad, 1, None)           # T2 common, all difficulties
# entry_b = (Swamp_Toad, 2, "warrior")      # T2 uncommon, warrior only
# entry_c = (Swamp_Toad, "2", "warrior")    # tier as string — wrong type?
# entry_d = (Swamp_Toad, 2, "warrior",)     # trailing comma — valid tuple?

# a_correct = _____   # True or False?
# b_correct = _____   # True or False?
# c_correct = _____   # True or False?
# d_correct = _____   # True or False?


# ── EXERCISE 25 ── ★★★★★
# CONCEPT: Decaying DoT formula (arcane archer design)
#
# A decaying DoT works like this:
#   - Initial DoT = hit_damage // 2 (rounded up using -(-x//y))
#   - Duration = initial DoT value (in turns)
#   - Each tick, damage halves (minimum 1)
#
# Example: 8 damage arrow → 4 DoT → ticks: 4, 2, 1, 1
#
# Write a function that takes hit damage and returns a list
# of DoT tick values.
#
# Fill in the blanks:

def calculate_dot_ticks(hit_damage):
    initial_dot = -(-hit_damage _____ 2)     # ceiling division
    duration = _____                          # duration = initial value
    ticks = []
    current = initial_dot
    for turn in range(_____):                 # loop for duration turns
        ticks._____(current)                  # add current tick to list
        current = _____(current // 2, _____)  # halve it, minimum 1
    return ticks

# calculate_dot_ticks(8) should return [4, 2, 1, 1]
# calculate_dot_ticks(6) should return [3, 2, 1]
# calculate_dot_ticks(7) should return [4, 2, 1, 1]


# ── EXERCISE 26 ── ★★★
# CONCEPT: The "variable = None" refactoring pattern
#
# When an if/else both do the same work (like picking a random element
# and printing a message), you can refactor by setting a variable to None
# BEFORE the if/else, then checking it AFTER.
#
# BAD (duplicated code):
#   if first_turn:
#       element = random.choice(ELEMENTS)
#       print(f"Magic {element} arrow!")
#   else:
#       if random.random() < 0.5:
#           element = random.choice(ELEMENTS)  # same code repeated!
#           print(f"Magic {element} arrow!")
#       else:
#           print("No magic.")
#
# Refactor the BAD version above using element = None.
# Fill in the blanks:

# element = _____
# if first_turn:
#     element = random.choice(ELEMENTS)
# _____ random.random() < 0.5:      # what keyword goes here?
#     element = random.choice(ELEMENTS)
#
# if element is _____:               # check: did we NOT pick an element?
#     print("No magic.")
# _____:                             # what keyword?
#     print(f"Magic {element} arrow!")


# ── EXERCISE 27 ── ★★★★
# CONCEPT: getattr() with defaults — safe attribute checking
#
# getattr(obj, "attr", default) returns obj.attr if it exists,
# otherwise returns default. This prevents AttributeError crashes.
#
# In our codebase we use it to check flags that might not exist yet:
#   getattr(warrior, "turn_stop", 0)           → 0 if no turn_stop
#   getattr(warrior, "magic_resistance", 0)    → 0 if no MR
#   getattr(enemy, "alpha_regular", False)     → False if not set
#
# What does each expression return? Fill in the answers:

class FakeWarrior:
    def __init__(self):
        self.hp = 50
        self.defence = 5
        # Note: no magic_resistance attribute!
        # Note: no turn_stop attribute!

# w = FakeWarrior()
# result_a = getattr(w, "hp", 0)                    # → _____
# result_b = getattr(w, "magic_resistance", 0)      # → _____
# result_c = getattr(w, "shield", None)              # → _____
# result_d = hasattr(w, "defence")                   # → _____
# result_e = hasattr(w, "magic_resistance")          # → _____
# result_f = getattr(w, "defence", 0) > 0            # → _____


# ── EXERCISE 28 ── ★★★★★
# CONCEPT: Guard clauses — preventing chain-stuns
#
# When applying a turn-skip effect (paralyze, freeze, stun),
# we need to check multiple guard conditions first. If ANY guard
# is active, the effect doesn't apply.
#
# The pattern from arcane_shot's ice slow:
#   if not (getattr(warrior, "turn_stop", 0) > 0
#           or getattr(warrior, "turn_stop_chain_guard", False)
#           or getattr(warrior, "post_paralyze_guard", False)):
#       apply_turn_stop(warrior, turns=1, reason="Frozen")
#
# Given these warrior states, does the freeze apply? True or False:

# Warrior A: turn_stop=0, no chain_guard, no post_paralyze_guard
# freeze_applies_a = _____   # True or False?

# Warrior B: turn_stop=2, no chain_guard, no post_paralyze_guard
# freeze_applies_b = _____   # True or False?

# Warrior C: turn_stop=0, turn_stop_chain_guard=True, no post_paralyze_guard
# freeze_applies_c = _____   # True or False?

# Warrior D: turn_stop=0, turn_stop_chain_guard=False, post_paralyze_guard=True
# freeze_applies_d = _____   # True or False?


# ── EXERCISE 29 ── ★★★★
# CONCEPT: Dictionary lookups for flavour text
#
# Instead of long if/elif chains, we use a dict to map elements
# to their display data. The .get() method provides a fallback.
#
# Fill in the blanks:

# FLAVOUR = {
#     "fire":   ("🔥", "blazing"),
#     "poison": ("🟢", "venomous"),
#     "acid":   ("🧪", "corrosive"),
#     "ice":    ("❄️", "freezing"),
# }
#
# # Get icon and adjective for "fire":
# icon, adj = FLAVOUR._____("fire", ("✨", "arcane"))     # what method?
#
# # What happens with an unknown element?
# icon2, adj2 = FLAVOUR.get("lightning", ("✨", "arcane"))
# # icon2 = _____    # what value?
# # adj2  = _____    # what value?
#
# # What would FLAVOUR["lightning"] do? (no .get())
# # Answer: _____ (crash? return None? return empty tuple?)


# ============================================================
# SESSION: October 28, 2026
# Topics: dictionary looping (key → value lookup), if/elif/else
#         chains for range-based classification, building a new
#         dictionary from an existing one, >= top-down pattern
# ============================================================

# ── EXERCISE 30 ── ★
# CONCEPT: Accessing a dictionary value using its key
#
# Given a dictionary of item prices, use bracket notation
# to look up the price of "health_potion" and store it in
# a variable called `cost`.
#
# Fill in the blanks:

shop = {"health_potion": 25, "mana_potion": 30, "antidote": 15}
cost = _____[_____]
# print(cost)  # should print 25


# ── EXERCISE 31 ── ★★
# CONCEPT: Looping through a dictionary gives you KEYS
#
# When you write `for x in some_dict:`, x holds each KEY
# (not the value). You then use brackets to grab the value.
#
# Loop through this inventory and print each item name
# and its quantity. Fill in the blanks:

inventory = {"arrows": 30, "bombs": 5, "potions": 12}

# for item in _____:
#     qty = _____[_____]
#     print(f"{item}: {qty}")


# ── EXERCISE 32 ── ★★
# CONCEPT: Two variables, two jobs
#
# When looping through a dictionary to build a new one,
# you need the KEY for storage and the VALUE for comparison.
# They are different variables — don't mix them up!
#
# This code has a bug — the variable names are swapped.
# Fix it so the if-check uses the NUMBER and the storage
# uses the NAME.
#
# BUGGY VERSION (fix the 4 blanks):

enemy_hp = {"Goblin": 20, "Dragon": 150, "Rat": 5}
enemy_tier = {}

# for name in enemy_hp:
#     hp = enemy_hp[name]
#     if _____ >= 100:                  # check the NUMBER, not the name
#         enemy_tier[_____] = "Boss"    # store under the NAME, not the number
#     else:
#         enemy_tier[_____] = "Normal"  # same here — use the NAME


# ── EXERCISE 33 ── ★★★
# CONCEPT: >= top-down chain for range classification
#
# Start at the highest threshold and work DOWN.
# Always use >=. Each elif only runs if the checks
# above it already failed, so you only need the lower bound.
#
# Classify weapon damage into tiers:
#   20+ : "Legendary"
#   12-19: "Rare"
#   5-11: "Common"
#   Below 5: "Broken"
#
# Fill in the blanks:

weapon_damage = {"Excalibur": 25, "Iron Sword": 8, "Twig": 2, "War Axe": 15}
weapon_tiers = {}

# for weapon in weapon_damage:
#     dmg = weapon_damage[weapon]
#     if dmg _____ _____:
#         weapon_tiers[weapon] = "Legendary"
#     _____ dmg _____ _____:
#         weapon_tiers[weapon] = "Rare"
#     _____ dmg _____ _____:
#         weapon_tiers[weapon] = "Common"
#     _____:
#         weapon_tiers[weapon] = "Broken"


# ── EXERCISE 34 ── ★★★
# CONCEPT: .items() — getting key AND value in one shot
#
# Instead of looking up the value with brackets, .items()
# gives you both the key and value as two loop variables.
#
# Rewrite this using .items() instead of bracket lookup:
#
# ORIGINAL:
# for monster in monster_xp:
#     xp = monster_xp[monster]
#     print(f"{monster} gives {xp} XP")
#
# REWRITE with .items() (fill in the blanks):

monster_xp = {"Skeleton": 15, "Wraith": 40, "Slime": 5}

# for _____, _____ in monster_xp._____():
#     print(f"{_____} gives {_____} XP")


# ── EXERCISE 35 ── ★★★★
# CONCEPT: Full pattern — loop + classify + build new dictionary
#
# Players in a tournament have kill counts. Build a new
# dictionary called `rankings` that assigns a rank string
# to each player.
#
#   25+ kills:   "Champion"
#   15-24 kills: "Elite"
#   5-14 kills:  "Contender"
#   Below 5:     "Recruit"
#
# Fill in ALL the blanks:

kill_counts = {
    "Umbra": 32,
    "Frostmage": 18,
    "Noob_Steve": 2,
    "DragonSlayer": 14,
    "ShadowKnight": 25
}

rankings = _____

for _____ in kill_counts:
    _____ = kill_counts[_____]
    if _____ _____ _____:
        _____[_____] = "Champion"
    _____ _____ _____ _____:
        _____[_____] = "Elite"
    _____ _____ _____ _____:
        _____[_____] = "Contender"
    _____:
        _____[_____] = "Recruit"


# ============================================================
# SESSION: October 29, 2026
# Topics: Function side effects (premature mutation),
#         debugging duplicate items, deep copy vs reference,
#         set membership checks for gating systems
# ============================================================

# ── EXERCISE 36 ── ★★
# CONCEPT: Function side effects — appending inside a function
#
# This function creates a loot drop and adds it to the hero's
# inventory. But the caller ALSO adds it to inventory after
# calling this function. Spot the duplication and fix it.
#
# Which line should be REMOVED to prevent the item appearing
# twice in the inventory?

def roll_drop(hero, monster_name):
    import copy
    base_item = {"name": "Magic Sword", "atk": 5}
    dropped = copy.deepcopy(base_item)
    hero["inventory"].append(dropped)    # Line A
    return dropped

def handle_loot(hero, item):
    hero["inventory"].append(item)       # Line B
    print(f"Added {item['name']} to bag.")

hero = {"inventory": []}
loot = roll_drop(hero, "Goblin")
if loot:
    handle_loot(hero, loot)

# Q: How many copies of "Magic Sword" are in hero["inventory"]? _____
# Q: Which line (A or B) should be removed to fix it? _____
# Q: Why is that line the better one to remove? (one sentence)
# A: _____


# ── EXERCISE 37 ── ★★★
# CONCEPT: copy.deepcopy vs direct reference
#
# A game stores a template weapon as a module-level variable.
# Two enemies each need their own copy. Fill in the blanks
# so modifying one enemy's weapon does NOT affect the other.

# import copy
#
# TEMPLATE_SWORD = {"name": "Iron Sword", "atk": 5, "durability": 100}
#
# enemy_1_weapon = copy._____(TEMPLATE_SWORD)
# enemy_2_weapon = copy._____(TEMPLATE_SWORD)
#
# enemy_1_weapon["durability"] = 50
#
# # After the line above:
# # Q: What is enemy_2_weapon["durability"]? _____
# # Q: What is TEMPLATE_SWORD["durability"]? _____
# # Q: If we had used `= TEMPLATE_SWORD` instead of deepcopy,
# #    what would enemy_2_weapon["durability"] be? _____


# ── EXERCISE 38 ── ★★
# CONCEPT: Set membership — checking if something is allowed
#
# A crafting system uses a set to track which items can be
# socketed into weapons. Write a function that returns True
# if the item name is in the allowed set, False otherwise.

SOCKETABLE_ITEMS = {"Poison Sac", "Fire Sac", "Acid Sac", "Javelina Tusk", "Soul Pendant"}

def can_socket_into_weapon(item_name):
    return item_name _____ _____

# Q: can_socket_into_weapon("Poison Sac") returns _____
# Q: can_socket_into_weapon("ATK Crystal") returns _____
# Q: can_socket_into_weapon("poison sac") returns _____
#    (Hint: sets are case-sensitive!)


# ── EXERCISE 39 ── ★★★
# CONCEPT: Tracing inventory flow — equip vs bag
#
# A loot function offers the player a choice. Trace through
# the code and answer the questions.

def offer_loot(hero, item):
    choice = input("Equip? (y/n): ")
    if choice == "y":
        hero["equipped"] = item
    elif choice == "n":
        hero["inventory"].append(item)

# Scenario: hero starts with inventory = [] and equipped = None
# The player fights 2 goblins. Each drops a "Rusty Sword".
# Fight 1: player chooses "y" (equip)
# Fight 2: player chooses "n" (bag)
#
# Q: After both fights, what is hero["equipped"]["name"]? _____
# Q: How many items are in hero["inventory"]? _____
# Q: If offer_loot had ALSO done hero["inventory"].append(item)
#    at the TOP of the function (before the choice), how many
#    items would be in inventory after both fights? _____


# ── EXERCISE 40 ── ★★★★
# CONCEPT: Filtering a list with multiple conditions
#
# A monster roster uses tuples of (MonsterName, tier, exclusive_difficulty).
# exclusive_difficulty is None (available to all) or a string like "warrior".
# Write a function that returns only monsters matching a given tier
# AND available on the given difficulty.

ROSTER = [
    ("Young Goblin", 1, None),
    ("Imp", 1, None),
    ("Giant Rat", 1, "noob"),
    ("Red Slime", 2, None),
    ("Arcane Archer", 2, "warrior"),
    ("Goblin Archer", 2, None),
    ("Dire Wolf Pup", 2, None),
]

def get_monsters(tier, difficulty):
    return [
        name for name, t, excl in ROSTER
        if _____ == _____ and (_____ is _____ or _____ == _____)
    ]

# Q: get_monsters(2, "warrior") returns _____ names (how many?)
# Q: get_monsters(2, "noob") returns _____ names (how many?)
# Q: get_monsters(1, "warrior") returns _____ names (how many?)
# Q: Why does "Giant Rat" NOT appear for difficulty "warrior"? (one sentence)
# A: _____


# ============================================================
# SESSION: November 3, 2026
# Topics: Rarity-scaled stat dictionaries, class __init__ with
#         super(), getattr with defaults, max/min clamping,
#         Equipment kwargs, dictionary lookups with fallbacks
# ============================================================

# ── EXERCISE 18 ── ★★
# CONCEPT: Dictionary as a rarity-scaled stat table
#
# Games often store stat progressions in a dict keyed by rarity.
# Given a stats table for a magic ring, write a function that
# returns the damage range tuple (min, max) for a given rarity.
# If the rarity isn't found, return the "normal" stats as fallback.
#
# Fill in the blanks:

RING_STATS = {
    "poor":      {"min_dmg": 2,  "max_dmg": 5},
    "normal":    {"min_dmg": 3,  "max_dmg": 6},
    "uncommon":  {"min_dmg": 5,  "max_dmg": 9},
    "rare":      {"min_dmg": 6,  "max_dmg": 10},
}

def get_damage_range(rarity):
    stats = RING_STATS._____(rarity, RING_STATS[_____])   # lookup with fallback
    return (stats[_____], stats[_____])

# Q: get_damage_range("rare") returns _____
# Q: get_damage_range("mythril") returns _____ — why?


# ── EXERCISE 19 ── ★★★
# CONCEPT: getattr with a default for optional stats
#
# In combat, magic damage is reduced by magic_resistance.
# But most characters don't have that stat at all. Write a
# function that calculates actual magic damage after MR.
# Use getattr to safely read magic_resistance (default 0).
# Damage can never go below 1.
#
# Fill in the blanks:

def calc_magic_damage(raw_damage, defender):
    mr = int(_____(defender, _____, _____) or 0)   # safe read, default 0
    actual = _____(1, raw_damage - mr)              # floor of 1
    return actual

# Q: If raw_damage=7 and defender has no magic_resistance attr, actual = _____
# Q: If raw_damage=5 and defender.magic_resistance = 8, actual = _____
# Q: Why do we wrap getattr in int(... or 0)?


# ── EXERCISE 20 ── ★★★
# CONCEPT: Class __init__ with super() and extra attributes
#
# Seasonal monsters inherit from Monster but add their own
# special flags. Fill in the Frost_Sprite class so it:
# 1) Calls the parent __init__ with the given stats
# 2) Sets loot_drop to "frost_ring"
# 3) Sets special_move to the ice_bolt function
# 4) Sets a new flag always_first to True
#
# Fill in the blanks:

class Monster:
    def __init__(self, name, hp, min_atk, max_atk, gold, xp, essence, defence, ap):
        self.name = name
        self.hp = hp
        self.min_atk = min_atk
        self.max_atk = max_atk
        self.gold = gold
        self.xp = xp
        self.essence = essence
        self.defence = defence
        self.ap = ap

def ice_bolt(enemy, warrior):
    pass  # placeholder

class Frost_Sprite(_____):
    def __init__(self):
        _____.__init__(
            name=_____,
            hp=_____,
            min_atk=1,
            max_atk=3,
            gold=0,
            xp=10,
            essence=[_____],
            defence=_____,
            ap=_____
        )
        self._____ = "frost_ring"
        self._____ = ice_bolt
        self._____ = True

# Q: What does super().__init__(...) do?
# Q: Why is essence a list instead of a string?
# Q: If you forgot to set self.always_first, what value would
#    getattr(sprite, "always_first", False) return? _____


# ── EXERCISE 21 ── ★★★★
# CONCEPT: Rarity-scaled item construction with deepcopy
#
# When a monster drops loot, we deepcopy a template item and
# override its stats based on the rolled rarity. Fill in the
# function that creates a Frost Ring with the correct stats
# for the given rarity.
#
# Fill in the blanks:

import copy

FROST_RING_STATS = {
    "poor":      {"capacity": 1, "start": 1, "min_dmg": 2,  "max_dmg": 5},
    "normal":    {"capacity": 2, "start": 1, "min_dmg": 3,  "max_dmg": 6},
    "uncommon":  {"capacity": 3, "start": 2, "min_dmg": 5,  "max_dmg": 9},
}

class FrostRingTemplate:
    def __init__(self):
        self.name = "Frost Ring"
        self.rarity = "normal"
        self.max_charges = 2
        self.charges = 1
        self.min_dmg = 3
        self.max_dmg = 6

def create_frost_ring(rarity):
    ring = copy._____(FrostRingTemplate())          # full independent copy
    stats = FROST_RING_STATS._____(rarity, FROST_RING_STATS["normal"])
    ring.rarity = _____
    ring.max_charges = stats[_____]
    ring.charges = stats[_____]
    ring.min_dmg = stats[_____]
    ring.max_dmg = stats[_____]
    return ring

# Q: Why deepcopy instead of regular copy or assignment?
# Q: create_frost_ring("uncommon").charges returns _____
# Q: create_frost_ring("epic").max_charges returns _____ — why?


# ============================================================
# SESSION: November 6, 2026
# Topics: isinstance() type checking, dict.get() safe extraction,
#         nonlocal variable scope, conditional display branching
# ============================================================

# ── EXERCISE 22 ── ★★
# CONCEPT: isinstance() for type-safe return value handling
#
# Problem: A function may return an int OR a dict. We need
# the int either way. (Based on enemy_attack() dict fix)

def process_attack_result(result):
    """
    result is either an int (plain damage)
    or a dict like {"damage": 5, "special": True}.
    Return the integer damage in both cases.
    """
    if result is None:
        return 0
    if _____(result, _____):       # check if result is a dictionary
        return result._____(_____, 0)  # safely extract "damage" key, default 0
    return result                   # already an int

# Test yourself:
# process_attack_result(7)                          → _____
# process_attack_result({"damage": 12, "special": True}) → _____
# process_attack_result(None)                        → _____
# process_attack_result({"special": True})           → _____


# ── EXERCISE 23 ── ★★★
# CONCEPT: nonlocal for tracking state inside a nested function
#
# Problem: A parent function needs to accumulate a total across
# multiple calls to an inner function. (Based on MR tracking)

def collect_damage_ticks(ticks, flat_resist):
    """
    ticks: list of int damage values
    flat_resist: flat damage reduction per tick
    Returns: (total_damage_dealt, total_absorbed)
    """
    total_absorbed = _____   # start at zero

    def apply_resist(amount):
        _____ total_absorbed       # ← keyword to modify parent's variable
        if amount > 0 and flat_resist > 0:
            reduced = _____(flat_resist, amount)    # can't absorb more than the tick
            amount = max(0, amount - flat_resist)
            total_absorbed _____ reduced            # accumulate with +=
        return amount

    total_damage = 0
    for tick in ticks:
        total_damage += apply_resist(tick)

    return total_damage, total_absorbed

# Test yourself:
# collect_damage_ticks([5, 3, 4], 2)  → (_____, _____)
#   Tick 5: absorb 2 → 3 dealt. Tick 3: absorb 2 → 1 dealt. Tick 4: absorb 2 → 2 dealt.
#   total_damage = 6, total_absorbed = 6
# collect_damage_ticks([1, 1], 5)     → (_____, _____)
#   Each tick: absorb all → 0 dealt... but max(0, 1-5)=0, reduced=min(5,1)=1
# Q: What happens if you remove the 'nonlocal' keyword?


# ── EXERCISE 24 ── ★★
# CONCEPT: Conditional display branching based on item properties
#
# Problem: Two items share a "charges" system but need different
# stat displays. (Based on Frost Ring vs melee weapon stat_lines)

class ChargedItem:
    def __init__(self, name, slot, max_charges, base_atk=0,
                 ring_min_dmg=0, ring_max_dmg=0):
        self.name = name
        self.slot = slot
        self.max_charges = max_charges
        self.charges = max_charges
        self.base_atk = base_atk
        self.ring_min_dmg = ring_min_dmg
        self.ring_max_dmg = ring_max_dmg

    def stat_lines(self):
        lines = []
        if self.max_charges > 0:
            if self._____ == "ring" and _____(self, "ring_min_dmg", 0) > 0:
                # Ring-specific display
                lines.append(f"  Magic: {self.ring_min_dmg}-{self.ring_max_dmg} dmg")
                lines.append(f"  Charges: {self.charges}/{self._____}")
            _____:
                # Melee weapon display
                lines.append(f"  +1 ATK per charge (max {self.max_charges})")
        return lines

# Test yourself:
frost_ring = ChargedItem("Frost Ring", "ring", 4, ring_min_dmg=5, ring_max_dmg=7)
# frost_ring.stat_lines() → ["  Magic: 5-7 dmg", "  Charges: 4/4"]

war_axe = ChargedItem("War Axe", "weapon", 3, base_atk=5)
# war_axe.stat_lines() → ["  +1 ATK per charge (max 3)"]

# Q: What would happen without the ring_min_dmg > 0 check?
# Q: A ring with max_charges=0 would show _____ lines. Why?


# ── EXERCISE 25 ── ★★
# CONCEPT: Preventing duplicate equipment with name checking
#
# Problem: Only one Frost Ring allowed at a time.
# (Based on equip_item duplicate blocking)

class Equipment:
    def __init__(self, name, slot):
        self.name = name
        self.slot = slot

def can_equip_ring(new_ring, ring_slot_1, ring_slot_2):
    """
    Returns True if the ring can be equipped, False if blocked.
    Rule: can't equip a ring if another ring with the SAME NAME
    is already in either slot.
    """
    other = ring_slot_1 _____ ring_slot_2    # pick whichever slot has a ring (or)
    if other and other._____ == new_ring._____:    # compare names
        return _____
    return True

# Test yourself:
r1 = Equipment("Frost Ring", "ring")
r2 = Equipment("Frost Ring", "ring")
r3 = Equipment("Fire Ring", "ring")
# can_equip_ring(r2, r1, None)  → _____   (same name blocked)
# can_equip_ring(r3, r1, None)  → _____   (different name allowed)
# can_equip_ring(r1, None, None) → _____  (no ring equipped)


# ════════════════════════════════════════════════════════════════
# SESSION: Winter Solstice — Frost Bolt & Arcane Proficiency
# ════════════════════════════════════════════════════════════════

# ── EXERCISE 26 ── ★
# CONCEPT: Dictionary .get() with default values
#
# Problem: Look up frost bolt damage from a rank table.
# If the rank isn't in the table, return a safe default.
# (Based on FROST_BOLT_DAMAGE lookup in combat.py)

FROST_BOLT_DAMAGE = {
    1: (6,  10),
    2: (7,  12),
    3: (8,  14),
    4: (9,  16),
    5: (10, 17),
}

def get_damage_for_rank(rank):
    """Return (min_dmg, max_dmg) for the given rank.
    If rank is not in the table, return (6, 10) as default."""
    return FROST_BOLT_DAMAGE._____(rank, _____)

# Test yourself:
# get_damage_for_rank(3)   → _____
# get_damage_for_rank(5)   → _____
# get_damage_for_rank(99)  → _____   (not in table — default)


# ── EXERCISE 27 ── ★★
# CONCEPT: Percentage-based multiplier from a rank value
#
# Problem: Arcane Proficiency gives +10% damage per rank.
# Write a function that returns the multiplier as a float.
# Rank 0 = 1.0 (no bonus), Rank 3 = 1.3 (+30%), Rank 5 = 1.5 (+50%)
# (Based on _arcane_proficiency_multiplier in combat.py)

def arcane_multiplier(rank):
    """Return damage multiplier: 1.0 + (rank * 0.10)"""
    return _____ + (_____ * _____)

# Test yourself:
# arcane_multiplier(0) → _____
# arcane_multiplier(3) → _____
# arcane_multiplier(5) → _____


# ── EXERCISE 28 ── ★★★
# CONCEPT: Applying a multiplier and converting to int
#
# Problem: A frost bolt does raw_dmg damage. Arcane Proficiency
# multiplies it. The result must be an integer (int()).
# (Based on Frost Bolt damage calculation in player_frost_bolt)

import random

def calculate_frost_damage(rank, arcane_rank):
    """
    1. Look up (min_dmg, max_dmg) from FROST_BOLT_DAMAGE for `rank`
    2. Roll random.randint(min_dmg, max_dmg)
    3. Calculate multiplier: 1.0 + (arcane_rank * 0.10)
    4. Return int(roll * multiplier)
    """
    min_dmg, max_dmg = FROST_BOLT_DAMAGE._____(rank, (6, 10))
    roll = random._____(min_dmg, _____)
    multiplier = 1.0 + (_____ * 0.10)
    return _____(roll * multiplier)

# Test: calculate_frost_damage(5, 5) should return a number
# between int(10 * 1.5) = 15 and int(17 * 1.5) = 25


# ── EXERCISE 29 ── ★★
# CONCEPT: getattr() with defaults for safe attribute access
#
# Problem: Check if a hero has learned frost bolt before allowing
# them to cast it. Use getattr() so it works even if the
# attribute doesn't exist on older save files.
# (Based on the guard check in player_frost_bolt)

class OldHero:
    """A hero from an old save — no frost_bolt_learned attribute."""
    def __init__(self):
        self.name = "Warrior"

class NewHero:
    """A hero with the new winter attributes."""
    def __init__(self):
        self.name = "Warrior"
        self.frost_bolt_learned = True

def can_cast_frost_bolt(hero):
    """Return True only if the hero has learned Frost Bolt.
    Must work safely on old heroes without the attribute."""
    return _____(hero, "_____", _____)

# Test yourself:
# can_cast_frost_bolt(OldHero())  → _____  (attribute missing, default)
# can_cast_frost_bolt(NewHero())  → _____  (attribute exists and True)


# ── EXERCISE 30 ── ★★★
# CONCEPT: Calculating trade-in credit and remaining cost
#
# Problem: Learning Frost Bolt costs 10 shards total.
# Your Frost Ring gives shard credit based on its rarity.
# Calculate how many MORE shards the player needs.
# (Based on _lady_learn_frost_bolt in collectibles.py)

RARITY_SHARD_CREDIT = {
    "poor": 1, "normal": 2, "uncommon": 3, "rare": 4,
    "epic": 5, "legendary": 6, "mythril": 7,
}
LEARN_COST = 10

def shards_still_needed(ring_rarity, shards_owned):
    """
    1. Look up the credit for ring_rarity
    2. Subtract credit from LEARN_COST to get shards_needed
    3. Use max() so it's never negative
    4. Return how many MORE the player needs (shards_needed - shards_owned),
       again using max() to never go negative
    """
    credit = RARITY_SHARD_CREDIT._____(ring_rarity, _____)
    shards_needed = _____(0, LEARN_COST - _____)
    return max(_____, shards_needed - _____)

# Test yourself:
# shards_still_needed("rare", 3)     → _____  (need 6, have 3 → 3 more)
# shards_still_needed("mythril", 10) → _____  (need 3, have 10 → 0)
# shards_still_needed("poor", 0)     → _____  (need 9, have 0 → 9)


# ── EXERCISE 31 ── ★★★★
# CONCEPT: requires_learned gate pattern with SKILL_DEFS
#
# Problem: Some skills should only appear in the skill tree
# after the hero has learned them from a vendor. The SKILL_DEFS
# dict has a "requires_learned" flag. Write the visibility check.
# (Based on skill_visible() update in hero.py)

SKILL_DEFS_SAMPLE = {
    "power_strike": {
        "name": "Power Strike",
        "min_level": 1,
        "max_rank": 5,
    },
    "frost_bolt": {
        "name": "Frost Bolt",
        "min_level": 1,
        "max_rank": 5,
        "requires_learned": True,
    },
}

class SampleHero:
    def __init__(self, level, frost_learned):
        self.level = level
        self.frost_bolt_learned = frost_learned
        self.skill_ranks = {"power_strike": 0, "frost_bolt": 0}

def skill_visible(hero, key):
    """
    If the skill has 'requires_learned' set to True,
    return hero.frost_bolt_learned.
    Otherwise return True if hero.level >= min_level OR rank > 0.
    """
    data = SKILL_DEFS_SAMPLE[key]
    if data._____(_____, False):              # check requires_learned flag
        return hero._____                      # return the learned attribute
    req = data["_____"]                        # get min_level
    rank = hero.skill_ranks.get(key, 0)
    return hero._____ >= req _____ rank > 0    # level check OR rank check

# Test yourself:
# skill_visible(SampleHero(1, False), "frost_bolt")    → _____
# skill_visible(SampleHero(1, True),  "frost_bolt")    → _____
# skill_visible(SampleHero(1, False), "power_strike")  → _____


# ============================================================
# SESSION: December 2, 2026
# Topics: AP cost = rank scaling, percentage-based damage,
#         R5 capstone proc logic (25% chance), turn order
#         manipulation with flags, getattr() safety
# ============================================================

# ── EXERCISE 32 ── ★★
# CONCEPT: AP cost = rank with clamping (min/max)
#
# In a skill system, AP cost equals the skill's rank (1-5).
# If the rank somehow goes below 1, cost should be 1.
# If rank somehow exceeds 5, cost should cap at 5.
# After computing the base cost, apply an "inflation"
# multiplier (from a drown mechanic) using math.ceil.
#
# Fill in the blanks:

import math

def skill_ap_cost(rank, inflation):
    """Return AP cost = rank, clamped 1-5, then inflated."""
    base = _____(1, _____(rank, 5))   # clamp: at least 1, at most 5
    return math._____(base * inflation)

# Test yourself:
# skill_ap_cost(3, 1.0)   → _____
# skill_ap_cost(5, 1.5)   → _____
# skill_ap_cost(0, 1.0)   → _____
# skill_ap_cost(7, 2.0)   → _____


# ── EXERCISE 33 ── ★★★
# CONCEPT: Percentage-based scaling with guaranteed minimum
#
# Power Strike deals bonus damage as a percentage of the
# attack roll. The percentage is 50% at rank 1, increasing
# by 10% per rank (so 50/60/70/80/90%). The result is
# converted to int (truncated) with a minimum of 1.
#
# Fill in the blanks:

def power_strike_bonus(base_roll, rank):
    """Return bonus damage = (50 + 10*(rank-1))% of base_roll."""
    rank = int(rank)
    pct = _____ + _____ * (min(rank, 5) - 1)   # 0.50 base + 0.10 per rank
    scaled = _____(base_roll * pct)              # convert to int
    return _____(1, scaled)                      # at least 1

# Test yourself:
# power_strike_bonus(20, 1)  → _____   (20 * 0.50 = 10)
# power_strike_bonus(20, 3)  → _____   (20 * 0.70 = 14)
# power_strike_bonus(20, 5)  → _____   (20 * 0.90 = 18)
# power_strike_bonus(1, 1)   → _____   (1 * 0.50 = 0.5 → 0 → clamped to 1)


# ── EXERCISE 34 ── ★★★
# CONCEPT: R5 capstone proc — conditional bonus with random chance
#
# At rank 5, a skill has a 25% chance to trigger a bonus effect.
# The proc only fires if the rank is at least 5 AND the target
# is still alive (hp > 0). If it procs, return the bonus value;
# otherwise return 0.
#
# This pattern is used for ALL R5 capstones in JTWH:
#   First Aid   → 50% AP restore
#   War Cry     → extra turn
#   Death Defier → +3 AP
#   Power Strike → double strike
#
# Fill in the blanks:

import random

def r5_ap_restore(rank, current_ap, max_ap, target_alive):
    """
    At rank >= 5, 25% chance to restore 50% of max AP.
    Returns the amount of AP restored (0 if no proc).
    """
    if rank _____ 5 and target_alive and random._____ < _____:
        ap_heal = _____(1, int(max_ap * _____))   # 50% of max, at least 1
        new_ap = _____(max_ap, current_ap + ap_heal)  # don't exceed max
        return new_ap - current_ap                     # actual amount restored
    return _____

# Test yourself (assuming the random proc hits):
# r5_ap_restore(5, 3, 10, True)  → _____ (50% of 10 = 5, 3+5=8, restored 5)
# r5_ap_restore(4, 3, 10, True)  → _____ (rank too low, always 0)
# r5_ap_restore(5, 9, 10, True)  → _____ (50% of 10 = 5, but cap at 10, so 1)


# ── EXERCISE 35 ── ★★★★
# CONCEPT: Turn order manipulation with a flag (War Cry extra turn)
#
# In a combat loop, a boolean `player_turn` alternates between
# True (player's turn) and False (enemy's turn).
# If the player has used War Cry R5 and triggered an extra turn,
# a flag `extra_turn` is set to True. At the end of the turn,
# instead of flipping `player_turn`, we skip the flip — giving
# the player another turn. The flag is consumed (reset to False).
#
# Fill in the blanks:

def resolve_turn_order(player_turn, extra_turn):
    """
    At the end of a turn, decide the next turn's player_turn value.
    Returns (new_player_turn, new_extra_turn).
    """
    if _____(player, "extra_turn", _____) and player_turn:
        # Consume the flag, DON'T flip — player goes again
        return _____, _____        # player_turn stays True, extra_turn → False
    else:
        return _____ player_turn, extra_turn   # normal flip

# Wait — this exercise uses getattr! Here's the corrected version
# using simple variables instead, since it's self-contained:

def resolve_turn_order_v2(player_turn, has_extra_turn):
    """
    At end of turn, decide next turn.
    Returns (new_player_turn, new_has_extra_turn).
    """
    if has_extra_turn _____ player_turn:   # both must be True
        return _____, _____                # stay on player, consume flag
    _____:
        return not _____, has_extra_turn   # normal flip

# Test yourself:
# resolve_turn_order_v2(True, True)   → (_____, _____)   player goes again
# resolve_turn_order_v2(True, False)  → (_____, _____)   normal enemy turn
# resolve_turn_order_v2(False, False) → (_____, _____)   back to player


# ── EXERCISE 36 ── ★★★★★
# CONCEPT: Defence shatter vs percentage reduction (branching logic)
#
# Defence Break R5 has two paths: 25% chance to shatter DEF to 0,
# or the normal path that reduces DEF by a percentage based on rank.
# Normal reduction uses math.floor and has a minimum of 1.
#
# The percentage scale: R1=10%, R2=20%, R3=30%, R4=40%, R5=50%
# Duration: R1-2 = 2 turns, R3-5 = 3 turns
#
# Fill in the blanks:

def defence_break_calc(rank, enemy_def):
    """
    Returns (new_def, reduction, duration, was_shattered).
    """
    # Duration: ranks 1-2 = 2 turns, ranks 3+ = 3 turns
    duration = _____ if rank >= 3 else _____

    # R5 shatter check
    r5_shatter = (rank >= _____ and random.random() < _____)

    if r5_shatter:
        reduction = _____              # remove ALL defence
        new_def   = _____              # down to zero
    else:
        pct = _____ * rank             # 0.10 per rank
        reduction = max(_____, math._____(enemy_def * pct))
        new_def   = max(_____, enemy_def - reduction)

    return new_def, reduction, duration, r5_shatter

# Test yourself (no shatter proc):
# defence_break_calc(3, 20)  → (_____, _____, 3, False)
#   pct = 0.30, reduction = floor(20*0.30) = 6, new_def = 14
# defence_break_calc(1, 5)   → (_____, _____, 2, False)
#   pct = 0.10, reduction = max(1, floor(5*0.10)) = max(1,0) = 1, new_def = 4


# ============================================================
# SESSION: December 9, 2026
# Topics: Dictionary lookup tables for variant scaling, DoT
#         stacking with max_dots caps, anti-chain guard logic,
#         flat vs decaying DoT tick handlers
# ============================================================

# ── EXERCISE 42 ── ★★
# CONCEPT: Using dictionaries as lookup tables for per-level scaling
#
# A monster has 4 variant levels (1-4). Each level has different
# odds for using its special move. Instead of a chain of if/elif,
# you store the values in a dictionary and look them up.
#
# Given the lookup table, write a function that returns whether
# the monster uses its special this turn.
#
# Fill in the blanks:

import random

def should_use_special(level):
    """Return True if the monster uses its special move this turn."""
    SPECIAL_ODDS = {1: 0.50, 2: 0.55, 3: 0.60, 4: 0.70}

    chance = SPECIAL_ODDS._____(level, _____)   # get value, default 0.50
    return random.random() _____ chance          # compare roll to chance

# Test yourself:
# If level=3, what is the chance?  → _____
# If level=99 (not in dict), what does .get() return?  → _____


# ── EXERCISE 43 ── ★★★
# CONCEPT: DoT stacking with a max_dots cap
#
# A weapon applies a damage-over-time effect. It can stack up to
# max_dots times. When at the cap, instead of adding a new stack,
# it refreshes the one with the shortest remaining duration.
#
# Fill in the blanks:

def apply_frost_dot(target, dot_dmg, dot_turns, max_dots):
    """
    Apply a frost DoT stack to the target.
    Returns a string: "applied", "stacked", or "refreshed".
    """
    if not hasattr(target, "frost_dots"):
        target.frost_dots = _____              # initialize empty list

    cur_dots = _____(target.frost_dots)         # how many stacks exist

    if cur_dots < _____:                        # room for a new stack?
        target.frost_dots._____(               # add to the list
            {"current_dmg": dot_dmg,
             "turns_left":  dot_turns,
             "skip":        True}
        )
        return "stacked" if cur_dots > _____ else "applied"
    else:
        # At cap — find the dot with the smallest turns_left
        shortest = _____(target.frost_dots,
                         key=lambda d: d["_____"])
        shortest["current_dmg"] = dot_dmg
        shortest["turns_left"]  = dot_turns
        shortest["skip"]        = True
        return "_____"

# Test yourself:
# target has 0 dots, max_dots=2:  apply returns → _____
# target has 1 dot,  max_dots=2:  apply returns → _____
# target has 2 dots, max_dots=2:  apply returns → _____


# ── EXERCISE 44 ── ★★★
# CONCEPT: Flat DoT tick handler (ticking, expiring, removing)
#
# Each turn, every active frost DoT deals its current_dmg (reduced
# by magic resistance). Unlike decaying DoTs, the damage stays
# constant. When turns_left hits 0, remove it. Dots with skip=True
# skip their first tick (applied same turn as the hit).
#
# Fill in the blanks:

def tick_frost_dots(target):
    """
    Tick all frost DoTs on the target. Returns total damage dealt.
    """
    dots = getattr(target, "frost_dots", [])
    if not dots:
        return _____                            # nothing to tick

    mr = int(getattr(target, "magic_resistance", 0) or 0)
    total_dmg = 0
    new_dots = []

    for dot in dots:
        if dot.get("_____", False):             # check skip flag
            dot["_____"] = _____                # clear it for next turn
            new_dots.append(dot)
            _____                               # skip to next iteration

        tick = max(_____, dot["current_dmg"] - mr)   # min 0 after MR
        total_dmg _____ tick                         # accumulate damage

        dot["_____"] -= 1                       # count down duration
        if dot["turns_left"] _____ 0:           # still has turns?
            new_dots._____(dot)                  # keep it
        # else: expired — don't add to new_dots

    target.frost_dots = _____                   # replace with survivors
    target.hp = max(0, target.hp - _____)       # apply total damage
    return total_dmg

# Test yourself:
# A dot with current_dmg=3, turns_left=2, skip=False, MR=1:
#   tick damage this turn = max(0, 3 - 1) = _____
#   turns_left after tick = _____
#   dot still active? → _____


# ── EXERCISE 45 ── ★★★★
# CONCEPT: Anti-chain guard preventing consecutive stuns
#
# A freeze mechanic should never lock the player out of two turns
# in a row. The system uses three flags:
#   turn_stop       — turns of stun remaining
#   turn_stop_chain_guard — True if they just recovered from a stun
#   post_paralyze_guard   — True after recovering (blocks re-freeze)
#
# The chain guard is set when the stun expires and cleared after
# the target gets one free action. This means:
# - If chain_guard is True, the freeze is blocked
# - After the target acts freely, chain_guard resets to False
#
# Fill in the blanks:

def try_freeze(target, freeze_chance):
    """
    Attempt to freeze the target. Returns True if frozen, False if
    blocked by chain guard or the roll failed.
    """
    # Chain guard blocks consecutive freezes
    if getattr(target, "_____", False):         # check guard flag
        return _____                            # blocked!

    if random.random() < _____:                 # roll against chance
        target.turn_stop = _____               # freeze for 1 turn
        target.turn_stop_reason = "_____"      # label it
        return True
    return False

def on_stun_expires(target):
    """Called when a stun/freeze wears off."""
    target.turn_stop = _____
    target.turn_stop_chain_guard = _____        # activate the guard

def on_free_action(target):
    """Called after the target gets one free (unstunned) turn."""
    target.turn_stop_chain_guard = _____        # deactivate the guard

# Trace through this scenario:
# 1. try_freeze(hero, 1.0) → hero.turn_stop = ?, chain_guard = ?
#    Answer: turn_stop = _____, chain_guard = _____ (wasn't set)
# 2. Stun expires → on_stun_expires(hero)
#    Answer: turn_stop = _____, chain_guard = _____
# 3. Enemy tries try_freeze(hero, 1.0) again immediately
#    Answer: returns _____ (chain guard blocks it)
# 4. Hero acts freely → on_free_action(hero)
#    Answer: chain_guard = _____
# 5. Now try_freeze(hero, 1.0) → returns _____


# ── EXERCISE 46 ── ★★
# CONCEPT: Calculating DoT from weapon stats only (not total damage)
#
# In JTWH, the Frost Sword's DoT is based on the weapon's own ATK
# (average of min and max), NOT the total damage dealt. This keeps
# DoT predictable and prevents hero stats from inflating it.
# The formula: base_dot = max(1, weapon_avg // 2)
#
# This matters for balance: if a hero has 7 ATK and a Poor Frost
# Sword adds 3-4, the total hit might be 10+ but the DoT should
# only reflect the sword's 3-4 range, not the full 10.
#
# Fill in the blanks:

def calc_weapon_dot(atk_min, atk_max):
    """
    Calculate base DoT damage from weapon ATK stats only.
    Returns the base DoT per tick (before any skill multipliers).
    """
    # Step 1: average the weapon's min and max ATK
    # (integer division — we want a whole number)
    wep_avg = (atk_min _____ atk_max) _____ 2

    # Step 2: half of the average, minimum 1
    base_dot = _____(1, wep_avg _____ 2)

    return base_dot

# Test yourself:
# calc_weapon_dot(3, 4)   → avg=3, dot = max(1, 3//2) = _____
# calc_weapon_dot(9, 10)  → avg=9, dot = max(1, 9//2) = _____
# calc_weapon_dot(1, 1)   → avg=1, dot = max(1, 1//2) = _____
#   (Why is the last one still 1 and not 0? → _____)


# ── EXERCISE 47 ── ★★★
# CONCEPT: Applying a skill multiplier to elemental DoT damage
#
# Arcane Proficiency boosts elemental DoTs (frost, fire, acid,
# arcane) but NOT physical DoTs (bleed, rot). The multiplier
# scales with rank: 1.0 + (rank * 0.10), so R0=1.0x, R5=1.5x.
#
# The key detail: after multiplying, we use int() to floor it,
# then max(1, ...) to guarantee at least 1 damage. This means
# low base DoTs (like 1) won't benefit until higher ranks.
#
# Fill in the blanks:

ELEMENTAL_DOT_TYPES = {"frost", "fire", "acid", "_____"}
PHYSICAL_DOT_TYPES  = {"bleed", "_____"}

def apply_arcane_boost(base_dot, rank, dot_type):
    """
    Apply Arcane Proficiency multiplier to a DoT's base damage.
    Only boosts elemental types. Returns final DoT damage per tick.
    """
    # Only boost if the dot_type is elemental
    if dot_type not in _____:
        return base_dot                 # physical DoTs unchanged

    # Calculate the multiplier: 1.0 + (rank * 0.10)
    multiplier = 1.0 + (_____ * _____)

    # Apply: floor the result, minimum 1
    boosted = _____(1, _____(base_dot * multiplier))

    return boosted

# Test yourself:
# apply_arcane_boost(1, 0, "frost")  → 1.0 * 1 = 1.0 → int → _____
# apply_arcane_boost(1, 5, "frost")  → 1.5 * 1 = 1.5 → int(1.5)=1 → max(1,1) = _____
# apply_arcane_boost(4, 5, "frost")  → 1.5 * 4 = 6.0 → int → _____
# apply_arcane_boost(4, 3, "frost")  → 1.3 * 4 = 5.2 → int(5.2)=5 → _____
# apply_arcane_boost(3, 5, "bleed")  → returns _____ (physical, no boost)
#
# Why does base_dot=1 at R5 still return 1 instead of 1.5?
# → Because int(1.5) = _____ and max(1, _____) = _____


# ============================================================
# SESSION: December 10, 2026 (Session 42)
# Topics: Keyword arguments with defaults (bypass_defence),
#         min()/max() capping pattern, two-hit combo attacks,
#         dual-file sync (combat.py + shared.py), getattr()
#         for anti-stacking guards
# ============================================================

# ── EXERCISE 48 ── ★★
# CONCEPT: Keyword arguments with default values
#
# Python lets you add optional parameters with defaults using
# name=value in the function definition. Callers that don't
# pass the argument get the default; callers that DO pass it
# override it.
#
# Pattern from monster_deal_damage():
#   def monster_deal_damage(attacker, defender, raw_roll, *,
#                           bypass_defence=False):
#
# The * means everything after it MUST be passed by name.
#
# Fill in the blanks:

def calculate_damage(raw_roll, defence, _____ bypass=_____):
    """
    If bypass is True, ignore defence (true damage).
    Otherwise subtract defence from raw_roll (min 0).
    """
    if _____:                              # check the keyword arg
        return raw_roll                    # full damage, no reduction
    return _____(0, raw_roll - defence)    # normal: reduce by defence

# Test yourself:
# calculate_damage(10, 5)                 → _____  (default bypass=False)
# calculate_damage(10, 5, bypass=True)    → _____  (bypass active)
# calculate_damage(3, 8)                  → _____  (defence > roll)
# calculate_damage(3, 8, bypass=True)     → _____  (bypass ignores defence)


# ── EXERCISE 49 ── ★★★
# CONCEPT: The min()/max() capping pattern
#
# min() picks the SMALLER value → use it to CAP (ceiling).
# max() picks the LARGER value → use it to FLOOR (minimum).
# Combined: max(floor, min(value, ceiling)) clamps a value.
#
# This pattern appears everywhere in JTWH:
#   heal = min(max_hp, hp + heal_amount)       — cap at max HP
#   actual = max(1, raw_roll // 2)             — at least 1
#   rank = max(1, min(rank, 5))                — clamp 1-5
#
# Fill in the blanks:

def heal_monster(current_hp, max_hp, heal_amount):
    """Heal the monster but don't exceed max HP. Return new HP."""
    new_hp = _____(max_hp, current_hp + heal_amount)  # cap at max
    actual_heal = new_hp - current_hp                  # how much actually healed
    return new_hp, actual_heal

def halve_damage(raw_roll):
    """Halve the roll, minimum 1. Used for followup attacks."""
    return _____(1, raw_roll _____ 2)

def clamp_rank(rank):
    """Force rank into the range 1-5."""
    return _____(1, _____(rank, 5))

# Test yourself:
# heal_monster(25, 31, 10)   → new_hp=_____, actual_heal=_____
# heal_monster(30, 31, 10)   → new_hp=_____, actual_heal=_____
# halve_damage(9)            → _____
# halve_damage(1)            → _____
# clamp_rank(0)              → _____
# clamp_rank(7)              → _____


# ── EXERCISE 50 ── ★★★★
# CONCEPT: Two-hit combo attack pattern (Wolf Pup Rider)
#
# A combo attack does two hits in sequence:
#   Hit 1: Full ATK roll, defence applies. Heal attacker for half RAW roll.
#   Hit 2: Half of Hit 1's raw roll, defence applies. Apply a debuff.
#
# This pattern creates a "primary + secondary" structure where
# Hit 2's damage scales off Hit 1, keeping them linked.
#
# Fill in the blanks:

def combo_attack(attacker_atk, attacker_hp, attacker_max_hp,
                 defender_def):
    """
    Returns (total_damage, heal_amount).
    """
    # Hit 1: full ATK roll
    bite_roll = attacker_atk
    bite_dealt = _____(0, bite_roll - defender_def)   # defence applies

    # Heal for half RAW roll (before defence, not after)
    heal = max(1, _____ // 2)                        # half of RAW roll
    old_hp = attacker_hp
    new_hp = _____(attacker_max_hp, attacker_hp + heal)  # cap at max
    actual_heal = new_hp - _____

    # Hit 2: half of Hit 1's raw roll
    strike_roll = max(1, bite_roll _____ 2)           # halve, min 1
    strike_dealt = max(0, strike_roll - _____)        # defence applies again

    total = bite_dealt _____ strike_dealt
    return total, actual_heal

# Test yourself (attacker_atk=8, hp=25, max_hp=31, defender_def=3):
# Hit 1: bite_roll=8, bite_dealt = max(0, 8-3) = _____
# Heal:  max(1, 8//2) = _____, new_hp = min(31, 25+4) = _____
# Hit 2: strike_roll = max(1, 8//2) = _____, dealt = max(0, 4-3) = _____
# Total damage = _____, actual_heal = _____


# ── EXERCISE 51 ── ★★★
# CONCEPT: getattr() guard checks for anti-stacking
#
# Before applying a debuff (like blind), you need to check
# if it's already active. Use getattr() with a default of 0
# to safely check attributes that might not exist.
#
# The blind anti-stacking pattern from blinding_charge:
#   if getattr(warrior, "blind_turns", 0) > 0:
#       # already blinded — skip reapplying
#
# Fill in the blanks:

def try_apply_blind(target, duration):
    """
    Apply blind for `duration` turns, but only if not already blinded.
    Returns "applied", "already_blinded", or "immune".
    """
    # Check immunity first
    if _____(target, "blind_immune", _____):    # default False
        return "immune"

    # Check if already blinded
    if getattr(target, "_____", _____) > 0:     # default 0
        return "already_blinded"

    # Apply it
    target.blind_turns = _____
    return "applied"

# Test yourself:
# target has no attributes set at all:
#   getattr(target, "blind_immune", False) → _____
#   getattr(target, "blind_turns", 0)      → _____
#   result: → "_____"
#
# target has blind_turns = 2:
#   result: → "_____"


# ── EXERCISE 52 ── ★★★★★
# CONCEPT: Dual-file function sync (the shared.py lesson)
#
# This is the architecture bug we hit today. A function exists
# in TWO files: combat.py and shared.py. Monsters.py imports
# from shared.py. If you update combat.py but forget shared.py,
# monsters.py crashes with TypeError.
#
# Given this setup, answer the questions:

# --- file: shared.py ---
# def monster_deal_damage(attacker, defender, raw_roll, *,
#                         extra_parts=None, tag=None):
#     ...
#
# --- file: combat.py ---
# def monster_deal_damage(attacker, defender, raw_roll, *,
#                         extra_parts=None, tag=None,
#                         bypass_defence=False):
#     ...
#
# --- file: monsters.py ---
# from shared import monster_deal_damage
#
# def psychic_shred(enemy, warrior):
#     dealt = monster_deal_damage(enemy, warrior, roll,
#                                 tag="Psychic Shred",
#                                 bypass_defence=True)
#
# Q1: When psychic_shred() calls monster_deal_damage(), which
#     file's version does it use?
#     Answer: _____ (combat.py or shared.py?)
#
# Q2: What error does this cause?
#     Answer: TypeError: monster_deal_damage() got an unexpected
#             keyword argument '_____'
#
# Q3: Why does the error say "unexpected keyword argument"?
#     Answer: Because shared.py's version doesn't have the _____
#             parameter in its definition.
#
# Q4: What's the fix?
#     Answer: Add _____ = _____ to shared.py's version of the
#             function too, with the same logic.
#
# Q5: What's the long-term architectural fix?
#     Answer: Have only _____ copy of the function, not two.


# ============================================================
# SESSION: December 14, 2026 (Session 43)
# Topics: Dictionary-based stat tables, Equipment rarity scaling,
#         two-phase damage (physical + magic bypass), anti-chain
#         stun guards, seasonal monster registration
# ============================================================

# ── EXERCISE 53 ── ★★
# CONCEPT: Dictionary lookup with .get() fallback
#
# A shield has different stats at each rarity. Write a function
# that looks up the stats for a given rarity, falling back to
# "normal" stats if the rarity isn't found in the table.
#
# Fill in the blanks:

SHIELD_STATS = {
    "poor":   {"defence": 3, "magic_res": 0},
    "normal": {"defence": 3, "magic_res": 1},
    "rare":   {"defence": 4, "magic_res": 2},
}

def get_shield_stats(rarity):
    stats = SHIELD_STATS._____(rarity, SHIELD_STATS[_____])
    return stats

# What does get_shield_stats("epic") return?
# Answer: _____


# ── EXERCISE 54 ── ★★★
# CONCEPT: Two-phase damage — physical (reduced by DEF) + magic (reduced by MR)
#
# A monster's special attack deals physical damage first (reduced
# by the target's defence), then ice damage (only reduced by
# magic_resistance, ignoring defence). Fill in the blanks:

import random

def frost_bash(target_hp, target_defence, target_magic_res):
    # Phase 1: Physical hit
    phys_raw = random.randint(8, 12)
    phys_reduced = max(_____, phys_raw - _____)   # at least 1 dmg

    # Phase 2: Ice burst — ignores DEF, only MR applies
    ice_raw = random.randint(4, 6)
    ice_reduced = max(_____, ice_raw - _____)      # at least 1 dmg

    total = phys_reduced + ice_reduced
    target_hp = max(0, target_hp - _____)
    return target_hp

# If target has 5 DEF and 2 MR, and rolls are phys=10, ice=5:
# Physical after DEF: max(1, 10 - 5) = _____
# Ice after MR: max(1, 5 - 2) = _____
# Total damage: _____


# ── EXERCISE 55 ── ★★★
# CONCEPT: Anti-chain guard pattern (preventing repeated stuns)
#
# A monster has a 50% chance to stun the player. But we don't
# want the player stunned two turns in a row. Three guard flags
# prevent chaining. Fill in the blanks:

def try_stun(target):
    # Guard check — skip stun if ANY of these are True
    if getattr(target, "_____", False):        # already stunned
        return False
    if getattr(target, "turn_stop_chain_guard", _____):  # just recovered
        return False
    if getattr(target, "post_paralyze_guard", _____):    # paralyze cooldown
        return False

    # 50% chance
    if random.random() < _____:
        target.turn_stop = _____
        target.turn_stop_reason = "Stunned"
        return True
    return False

# Q: Why do we check THREE separate flags instead of just one?
# Answer: Because _____ prevents being stunned while already
#         stunned, _____ prevents being re-stunned the turn
#         after recovering, and _____ prevents stun right
#         after a paralyze effect ends.


# ── EXERCISE 56 ── ★★
# CONCEPT: Registering a seasonal monster in a list of tuples
#
# Seasonal monsters are stored as (Class, tier_weight, season_tag)
# tuples. A function loops through and injects matching ones
# into the main monster pool. Fill in the blanks:

SEASONAL_MONSTERS = [
    # (MonsterClass, tier_weight, season_tag)
    # ("FrostSprite",  1, "winter_solstice"),  # pretend these are classes
    # ("FrostGoblin",  2, "winter_solstice"),
    # ("FrostDuergar", 3, "winter_solstice"),
]

def inject_seasonal(monster_pool, current_season):
    for cls, weight, _____ in SEASONAL_MONSTERS:
        if _____ == current_season:
            monster_pool.append((cls, _____, None))

# Q: If current_season is "winter_solstice", how many monsters
#    get added from the list above (if uncommented)?
# Answer: _____
#
# Q: What does the `weight` value (1, 2, 3) represent?
# Answer: The monster's _____, which affects how likely it is
#         to be selected from the weighted pool.


# ── EXERCISE 57 ── ★★★★
# CONCEPT: Applying rarity-scaled stats to an equipment drop
#
# When a monster drops equipment, we roll a rarity, then look up
# stats from a table and apply them to the dropped item.
# Fill in the blanks:

def apply_frost_shield_rarity(dropped_item, rarity):
    STATS = {
        "poor":      {"defence": 3, "magic_res": 0},
        "normal":    {"defence": 3, "magic_res": 1},
        "uncommon":  {"defence": 4, "magic_res": 1},
        "rare":      {"defence": 4, "magic_res": 2},
        "epic":      {"defence": 5, "magic_res": 2},
        "legendary": {"defence": 5, "magic_res": 3},
        "mythril":   {"defence": 6, "magic_res": 3},
    }

    stats = STATS.get(rarity, STATS[_____])
    dropped_item._____ = rarity
    dropped_item.defence   = stats[_____]
    dropped_item.magic_res = stats[_____]
    dropped_item.flavour = (
        f"An ancient duergar shield. "
        f"DEF +{stats['defence']}, M.RES +{stats[_____]}. "
    )
    return dropped_item

# Q: Why do we use STATS.get(rarity, STATS["normal"]) instead
#    of just STATS[rarity]?
# Answer: Because .get() provides a _____ value if the rarity
#         key doesn't exist, preventing a _____.


# ── EXERCISE 58 ── ★★★
# CONCEPT: Forwarding parameters instead of hardcoding defaults
#
# SESSION 43 — December 14, 2026
# When seasonal loot called roll_rarity(), it was hardcoded to
# monster_level=1 and round_num=0, so difficulty never mattered.
# We fixed it by forwarding the actual values.
#
# BEFORE (broken):
#   def roll_seasonal_drop(hero, monster_name):
#       rarity = roll_rarity(monster_level=1, round_num=0)
#       ...
#
# Fix this function so it forwards the ACTUAL values:

def roll_seasonal_drop(hero, monster_name, _____=1, _____=0):
    """Roll a seasonal equipment drop with proper rarity scaling."""
    rarity = roll_rarity(
        monster_level=_____,
        round_num=_____,
    )
    return rarity

# Q: Why do the new parameters have default values (=1, =0)?
# Answer: So that any _____ call sites that don't pass these
#         arguments yet won't _____.

# Q: At the call site in combat, what do we pass for monster_level?
#    roll_seasonal_drop(warrior, enemy.name, monster_level=_____)
# Answer: getattr(enemy, "_____", 1)
#    We use getattr with a fallback of 1 because not all monsters
#    may have a _____ attribute.


# ── EXERCISE 59 ── ★★
# CONCEPT: Conditional menu options (seasonal shop)
#
# SESSION 43 — December 14, 2026
# The crafter only sells Blackfrost Shards in December.
# Fill in the blanks to show/hide a menu option conditionally:

def crafter_menu(warrior, is_december):
    print("1) Forge a weapon")
    print("2) Upgrade armor")
    print("3) Leave")

    if _____:
        shards = getattr(warrior, "blackfrost_shards", 0)
        print(f"4) Buy Blackfrost Shards (10g each — you have {_____})")

    choice = input("> ")

    if choice == "1":
        print("Forging...")
    elif choice == "2":
        print("Upgrading...")
    elif choice == "3":
        print("Goodbye!")
    elif choice == "4" and _____:
        buy_shards(warrior)
    else:
        print("Invalid choice.")

# Q: Why do we check `and is_december` in the elif for choice "4"?
# Answer: Because even if the option isn't _____ on screen,
#         the player could still _____ "4" — the guard prevents
#         accessing it outside _____.

# Q: What does getattr(warrior, "blackfrost_shards", 0) do if
#    warrior has no blackfrost_shards attribute yet?
# Answer: It returns _____ instead of raising an _____.


# ── EXERCISE 60 ── ★★★
# CONCEPT: Set detection — counting equipped pieces from a named set
#
# SESSION 44 — December 14, 2026
# The Winter Gear set has 4 pieces. We need a function that counts
# how many a player has equipped. Fill in the blanks:

WINTER_GEAR_PIECES_60 = {"Frost Ring", "Frost Sword", "Frost Shield", "Winter Cloak"}

def count_set_pieces(warrior, piece_names):
    count = 0
    for slot, item in warrior._____.items():
        if item is not None and getattr(item, "_____", "") in _____:
            count += 1
    return count

# Q: Why use getattr(item, "name", "") instead of item.name?
# Answer: Because item might be _____ or might not have a _____
#         attribute, so getattr gives us a safe _____.

# Q: Why is WINTER_GEAR_PIECES_60 a set {} instead of a list []?
# Answer: Checking membership with `in` on a set is _____
#         (O(1)) compared to a list which is _____ (O(n)).


# ── EXERCISE 61 ── ★★★★
# CONCEPT: Tiered set bonuses with remove-old / apply-new pattern
#
# SESSION 44 — December 14, 2026
# Set bonuses change as pieces are added/removed. We must remove
# the OLD bonus before applying the NEW one. Fill in the blanks:

def apply_set_bonus(warrior, pieces_equipped):
    # Step 1 — Remove any previously applied bonus
    old_bonus = getattr(warrior, "_set_bonus_applied", {})
    warrior.max_hp    -= old_bonus.get("_____", 0)
    warrior.defence   -= old_bonus.get("_____", 0)

    new_bonus = {}
    if pieces_equipped >= 2:
        new_bonus["max_hp"]  = 4
        new_bonus["defence"] = 1
    if pieces_equipped >= 4:
        new_bonus["max_hp"]  = 8  # replaces the 2-piece value
        new_bonus["defence"] = _____

    # Step 2 — Apply the new bonus
    warrior.max_hp    += new_bonus.get("max_hp", 0)
    warrior.defence   += new_bonus.get("defence", 0)
    warrior._____ = new_bonus  # store for next removal

# Q: What happens if we skip Step 1 (removing the old bonus)?
# Answer: Stats would _____ every time the function runs —
#         equipping 4 pieces and re-entering the zone would keep
#         _____ HP and DEF infinitely.

# Q: Why do we store new_bonus on the warrior object?
# Answer: So the _____ call knows exactly what to _____ before
#         applying updated values.


# ── EXERCISE 62 ── ★★★
# CONCEPT: Vendor purchase with currency check and duplicate guard
#
# SESSION 44 — December 14, 2026
# The Lady of Winter sells a Winter Cloak for shards. Fill in the
# blanks to implement the purchase:

def buy_vendor_item(warrior, item_name, cost_shards, slot):
    # Duplicate check — scan all equipment slots
    for s, item in warrior.equipment._____():
        if item is not None and getattr(item, "name", "") == _____:
            print("You already own this item!")
            return _____

    # Currency check
    if warrior.blackfrost_shards < _____:
        print(f"Not enough shards! Need {cost_shards}, have {warrior.blackfrost_shards}.")
        return False

    # Deduct cost
    warrior._____ -= cost_shards

    # Equip to slot
    warrior.equipment[_____] = create_item(item_name)
    print(f"Equipped {item_name}!")
    return True

# Q: Why return False/True instead of just printing?
# Answer: The _____ code can check the return value to decide
#         whether to trigger follow-up logic like _____
#         tracking or set bonus recalculation.


# ── EXERCISE 63 ── ★★★
# CONCEPT: Collection completion — checking discovered items against
#          a required pieces list
#
# SESSION 44 — December 14, 2026
# The COLLECTIONS dict defines sets of items. When all pieces are
# discovered, the player earns a score multiplier.
# Fill in the blanks:

COLLECTIONS_63 = {
    "winter_gear": {
        "name": "Frostborn",
        "pieces": ["frost_ring", "frost_sword", "frost_shield", "winter_cloak"],
        "multiplier": 0.25,
    },
}

def check_collection_complete(discovered_keys, collection_id):
    collection = COLLECTIONS_63.get(collection_id)
    if collection is None:
        return _____

    required = collection["_____"]
    for piece in required:
        if piece not in _____:
            return False
    return _____

# Q: What's the difference between the COLLECTIONS tracker and
#    the set bonus system (apply_winter_gear_set_bonus)?
# Answer: The set bonus gives _____ stat boosts based on what's
#         currently _____. The collection gives a _____
#         score multiplier tracked in seasonal_data.json based on
#         what has ever been _____.


# ── EXERCISE 64 ── ★★★
# CONCEPT: Flag + charge pattern — a combat buff that persists across
#          multiple hits and self-expires when charges run out
#
# SESSION 44 — December 14, 2026
# The Potion of Frost coats your weapon in ice: +3 ice damage per hit,
# reduced only by magic_resistance (ignores DEF). It lasts for a set
# number of charges (3 normal, 2 vs bosses). Charges decrement on each
# landed hit, and the buff clears when charges hit 0.
# Fill in the blanks:

def apply_frost_potion(warrior, enemy):
    """Called during basic attack after a hit lands."""
    if not getattr(warrior, "frost_potion_active", _____):
        return

    charges = getattr(warrior, "frost_potion_charges", 0)
    if charges <= 0:
        return

    ice_raw = 3
    mr = getattr(enemy, "_____", 0)
    ice_actual = max(0, ice_raw - _____)

    if ice_actual > 0:
        enemy.hp = max(0, enemy._____ - ice_actual)

    warrior.frost_potion_charges -= _____
    remaining = warrior.frost_potion_charges

    if remaining <= 0:
        warrior.frost_potion_active = _____
        warrior.frost_potion_charges = 0
        print("The frost on your blade fades away...")

# Q: Why does ice damage ignore DEF and only check magic_resistance?
# Answer: This follows the two-phase damage model: _____ damage is
#         reduced by DEF, but _____ / ice damage bypasses DEF and is
#         reduced only by _____.


# ── EXERCISE 65 ── ★★
# CONCEPT: Comprehensive ailment clearing — resetting all status
#          effect flags and counters in one go
#
# SESSION 44 — December 14, 2026
# Ye Olde Nog fully restores HP and AP, then clears EVERY ailment.
# This is more powerful than a Cure-All — it handles everything.
# Fill in the blanks to clear the ailment states:

def ye_olde_nog_effect(hero):
    """Full restore: HP, AP, and all ailments."""
    # Full HP
    hero.hp = hero._____
    # Full AP
    hero.ap = hero._____

    # Clear poison
    hero.poison_active = _____
    hero.poison_amount = 0
    hero.poison_turns = 0

    # Clear fire
    if hasattr(hero, "fire_stacks"):
        hero.burns = _____
        hero.fire_stacks = 0

    # Clear acid
    hero.acid_stacks = []

    # Clear paralysis
    hero.paralyzed = _____
    hero.turn_stop = _____
    hero.turn_stop_reason = ""

    # Clear blindness
    hero.blind_turns = 0

    # Clear bleed
    hero.bleed_turns = 0
    hero.warrior_bleed_dots = []

    # Clear frost dots
    hero.frost_dots = _____

# Q: Why does Ye Olde Nog set hero.hp = hero.max_hp instead of
#    adding a fixed amount like a regular potion?
# Answer: Regular potions heal a _____ of max HP (like 25% or 50%).
#         Ye Olde Nog is a _____ restore, so it sets HP directly to
#         the _____ value regardless of current HP.


# ── EXERCISE 66 ── ★★★★
# CONCEPT: Weighted random selection with two independent pools —
#          using random.choices() to roll from different categories
#
# SESSION 44 — December 14, 2026
# The Solstice Present gives one random buff from each of two pools
# (the same pools used in the level_up system), plus a 20% bonus
# chance for +1 Magic Resistance.
# Fill in the blanks:

import random as _rng_66

def open_solstice_present(hero):
    """Open a Solstice Present for two random buffs + bonus MR chance."""
    # --- Part 1: Random stat buff ---
    p1_options = ["hp", "atk", "def", "adr"]
    p1_weights = [50, 30, 30, _____]  # adrenaline is rarest

    buff = _rng_66._____(p1_options, weights=p1_weights)[0]
    if buff == "hp":
        hero.max_hp += _____
        hero.hp += 5
    elif buff == "atk":
        hero.min_atk += 1
        hero._____ += 1
    elif buff == "def":
        hero.defence += 1
    elif buff == "adr":
        hero.perm_special += _____

    # --- Part 2: Random specialization ---
    p2_options = ["skill", "stat", "ap", "berserk", "magic_res"]
    p2_weights = [25, 25, 20, _____, 15]

    spec = _rng_66.choices(_____, weights=p2_weights)[0]
    if spec == "skill":
        hero._____ += 1
    elif spec == "stat":
        hero.stat_points += 1
    elif spec == "ap":
        hero.max_ap += 1
    elif spec == "berserk":
        hero.berserk_bonus += _____
    elif spec == "magic_res":
        hero.magic_resistance += 1

    # --- Bonus: 20% chance for extra MR ---
    if _rng_66._____() < 0.20:
        hero.magic_resistance += 1

# Q: Why does the Solstice Present use the same weights as level_up()
#    instead of equal weights?
# Answer: Using the same weights keeps the _____ consistent — HP is
#         still the most _____ buff and adrenaline is still the
#         _____, just like in a real level-up.


# ── EXERCISE 67 ── ★★
# CONCEPT: Vendor menu expansion — adding a new purchasable item
#          with shard cost validation
#
# SESSION 44 — December 14, 2026
# Each item at the Lady of Winter's shop follows the same pattern:
# check if player has enough shards, deduct, add to inventory,
# show flavor text. Fill in the blanks:

SOLSTICE_PRESENT_COST_67 = 15

def buy_solstice_present(warrior):
    cost = SOLSTICE_PRESENT_COST_67
    if warrior._____ < cost:
        print(f"You need {cost} shards. You have: {warrior.blackfrost_shards}")
        return

    warrior.blackfrost_shards -= _____
    warrior._____["solstice_present"] = warrior.potions.get("solstice_present", 0) + _____

    count = warrior.potions["_____"]
    print(f"Solstice Present acquired! (You now have {count})")
    print(f"Shards remaining: {warrior._____}")

# Q: Why do we use warrior.potions.get("solstice_present", 0) + 1
#    instead of just warrior.potions["solstice_present"] += 1?
# Answer: The .get() method with a default of _____ is safer because
#         if the key doesn't _____ yet in the dict, it won't raise
#         a _____. Though in JTWH potions are pre-initialized to 0
#         in hero.py, this pattern is a good _____ practice.


# ═══════════════════════════════════════════════════════════════════
# SESSION 45 — December 28, 2026
# Orc Private monster build — Blood Frenzy Charm trinket system
# ═══════════════════════════════════════════════════════════════════

# ── EXERCISE 68 ── ★
# CONCEPT: Dictionary lookup with per-rarity stats
#
# In JTWH, trinket stats scale by rarity. The stats dict maps
# lowercase rarity strings to inner dicts of values. Fill in
# the blanks to build a Blood Frenzy Charm from the stats dict:

BLOOD_FRENZY_CHARM_STATS_68 = {
    "poor":      {"def_convert_pct": 0.20, "cooldown": 3},
    "normal":    {"def_convert_pct": 0.30, "cooldown": 3},
    "rare":      {"def_convert_pct": 0.50, "cooldown": 2},
    "legendary": {"def_convert_pct": 0.70, "cooldown": 1},
}

def get_charm_stats(rarity):
    stats = BLOOD_FRENZY_CHARM_STATS_68[_____]    # look up the rarity
    convert = stats["_____"]                        # get the DEF conversion %
    cooldown = stats[_____]                         # get the cooldown turns
    print(f"Rarity: {rarity}")
    print(f"  DEF conversion: {_____ * 100:.0f}%")  # show as percentage
    print(f"  Cooldown: {_____} turns")
    return convert, cooldown

# Q: What happens if you pass rarity="epic" to this function?
# Answer: It raises a _____ because "epic" is not a _____ in the dict.


# ── EXERCISE 69 ── ★★
# CONCEPT: Percentage-based stat conversion with a minimum floor
#
# The Blood Frenzy Charm converts a percentage of the player's
# current DEF into bonus ATK, but always guarantees at least +1.
# Fill in the blanks:

def calculate_frenzy_bonus(current_def, convert_pct):
    # Calculate raw conversion
    raw_bonus = _____(current_def * convert_pct)   # int() truncates to whole number
    # Guarantee minimum +1 ATK even if DEF is very low
    atk_bonus = _____(1, raw_bonus)                 # which built-in ensures at least 1?
    # DEF lost equals the ATK gained
    def_lost = max(_____, int(current_def * convert_pct))  # same minimum floor
    return atk_bonus, def_lost

# Test: calculate_frenzy_bonus(10, 0.30) should return (3, 3)
# Test: calculate_frenzy_bonus(1, 0.20) should return (1, 1) — minimum floor kicks in
# Test: calculate_frenzy_bonus(0, 0.50) should return (1, 1) — zero DEF still gives +1


# ── EXERCISE 70 ── ★★★
# CONCEPT: getattr() for safe attribute access + cooldown state machine
#
# In JTWH, trinkets use getattr() to safely read attributes that
# might not exist on every Equipment object. The charm has a
# cooldown that ticks down each turn. Fill in the blanks:

class MockCharm:
    def __init__(self):
        self.name = "Blood Frenzy Charm"
        self.charm_cd_left = 0
        self.charm_cooldown = 3
        self.charm_active = False
        self.charm_def_lost = 0

def is_charm_ready(trinket_item):
    # Safe check: not all trinkets have charm_cooldown
    has_cooldown = _____(trinket_item, "charm_cooldown", 0) > 0  # safe attribute check
    if not has_cooldown:
        return False
    cd_remaining = getattr(trinket_item, "_____", 0)  # check turns left
    return cd_remaining _____ 0                         # what comparison means "ready"?

def tick_cooldown(charm):
    if getattr(charm, "charm_cd_left", 0) _____ 0:    # only tick if on cooldown
        charm.charm_cd_left _____ 1                     # reduce by 1

# Q: Why use getattr(item, "charm_cooldown", 0) instead of item.charm_cooldown?
# Answer: Because not every trinket has that attribute. A Waterlogged Stone
#         or Charged Jagged Rock would raise an _____ if you tried to access
#         .charm_cooldown directly. The third argument to getattr() is the
#         _____ value returned when the attribute doesn't exist.


# ── EXERCISE 71 ── ★★★★
# CONCEPT: Temporary stat modification with cleanup — the boost-then-restore pattern
#
# The Blood Frenzy Charm temporarily boosts ATK and lowers DEF for
# one attack, then must restore DEF afterward. This is the same
# pattern used for berserk, iron guard, and other temporary buffs.
# Fill in the blanks to implement the full activate → attack → restore cycle:

class MockWarrior71:
    def __init__(self):
        self.min_atk = 5
        self.max_atk = 10
        self.defence = 8
        self.equipment = {}

def activate_charm(warrior, charm):
    convert_pct = charm.def_convert_pct
    current_def = warrior._____                              # read current defence

    # Calculate bonus (minimum +1)
    atk_bonus = max(1, int(current_def * _____))             # apply the percentage
    def_lost  = max(1, int(current_def * convert_pct))

    # Apply temporary changes
    warrior.min_atk _____ atk_bonus                          # increase min attack
    warrior.max_atk += _____                                 # increase max attack
    warrior.defence _____ def_lost                            # decrease defence

    # Store what we need to undo later
    charm.charm_def_lost = _____                              # save for restore
    charm.charm_active = _____                                # flag as active
    charm.charm_cd_left = charm._____                         # start cooldown

    print(f"ATK: {warrior.min_atk}-{warrior.max_atk}, DEF: {warrior.defence}")
    return atk_bonus

def restore_after_attack(warrior, charm, atk_bonus):
    # Remove ATK bonus (it only lasted for one attack)
    warrior.min_atk -= _____
    warrior.max_atk -= atk_bonus

def restore_def_next_turn(warrior, charm):
    # Called at start of next turn — restore the lost DEF
    if getattr(charm, "charm_active", _____):                 # check if debuff is active
        def_lost = getattr(charm, "charm_def_lost", _____)
        warrior.defence _____ def_lost                        # add DEF back
        charm.charm_active = _____                            # clear the flag
        charm.charm_def_lost = _____                          # reset stored loss

# Q: Why do we remove the ATK bonus immediately after the attack,
#    but wait until next turn to restore DEF?
# Answer: The ATK bonus only applies to the _____ attack roll — it's
#         a one-hit power spike. The DEF penalty is the _____ — you're
#         vulnerable for the rest of the turn until your next turn starts.
#         This creates meaningful risk: if the enemy hits you while your
#         DEF is _____, you take more damage.

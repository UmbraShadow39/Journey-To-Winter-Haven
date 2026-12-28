# combat_core.py
# Core combat mechanics: damage calc, DoT/status, potions, rest, loot,
# fatigue, defensive blocks, death defier, AP inflation, trinkets.
# Split from combat.py during v0.8 modular refactor.

import random
import math
import time

from ui_bars import hp_line, ap_line, sp_line

from shared import (
    WIDTH, wrap, space, clear_screen, continue_text, show_health,
    WHITE, RED, GREEN, YELLOW, RESET,
    DEFENCE_BREAK_STATS, SPECIAL_MOVE_NAMES,
    RestartException, QuickCombatException,
)
from combat_log import COMBAT_LOG, log, log_attack, log_dot, log_battle_summary, reset_battle_stats, view_combat_log
from gold import calculate_gold_reward, display_gold_earned, award_pending_gold, bookie_encounter, award_gold
from score import record_fight_score, show_run_score
from titles import award_title, award_title_with_buff, check_jack_of_all_trades, check_true_jack_of_all_trades, switch_title_menu
from equipment import equip_item, make_loot, RARITY_ORDER, inventory_menu, _make_weapon_core, get_main_hand_only_atk, get_off_hand_only_atk
from ui import berserk_meter, xp_bar, cjr_bar, animate_xp_results, refresh_special_state, _cjr_rock, _cjr_absorb, _flayed_charge_tick, _flayed_apply_player_debuff
from hero import SKILL_DEFS, show_skill_tree, skill_menu, compute_adrenaline_bonus, check_berserk_trigger, next_skill_cost
from monsters import (
    monster_ai_check, fallen_warp_should_trigger, Young_Chimera, Patronus,
    _apply_psychic_debuff_to_stats, _clear_psychic_debuff, _clear_psychic_drown,
    psychic_shred, trigger_pressure_feedback, _restore_chaos_breath_stats,
    _restore_patronus_def, _tick_patronus_war_cry, _tick_patronus_def_break,
    _tick_patronus_passive_first_aid, patronus_ai, patronus_war_cry,
    _tick_arcane_dot, _clear_arcane_dot, ELEMENTAL_TYPES,
    patronus_double_strike, patronus_power_charge, patronus_first_aid,
    patronus_defence_break, patronus_smite, _restore_patronus_smite_def,
    CHIMERA_PASSIVE_HEAL_PCT,
    tick_disease, clear_disease,
)
from crafter import pack_hunter_active, apex_predator_active, get_weapon_socket_procs
from leaderboard import display_at_end_of_run
# --- Runtime callbacks injected by main (avoids circular imports) ---
DIFFICULTY              = "warrior"
DIFFICULTY_BOSS_MULT    = {"noob": 0.80, "warrior": 1.20, "champion": 1.50}  # v0.7.11: champion 1.30 → 1.50
DIFFICULTY_MONSTER_MULT = {"noob": 0.80, "warrior": 1.0,  "champion": 1.20}
DIFFICULTY_SCORE_MULT   = {"noob": 0.75, "warrior": 1.0,  "champion": 1.50}
DIFFICULTY_GOLD_MULT    = {"noob": 0.75, "warrior": 1.0,  "champion": 1.50}  # v0.7.11: champion 1.25 → 1.50
DIFFICULTY_XP_MULT      = {"noob": 0.75, "warrior": 1.0,  "champion": 1.25}
COMBAT_DETAIL           = "summary"  # overwritten by main's injection at load time

def _xp_with_difficulty_mult(base_xp):
    """Scale awarded XP by the current difficulty's XP multiplier."""
    mult = DIFFICULTY_XP_MULT.get(DIFFICULTY, 1.0)
    if mult == 1.0:
        return base_xp
    return max(1, round(base_xp * mult))


# Additional stubs for main-resident functions used in battle context
show_end_summary = None
prompt_play_again = None
intro_story = None
handle_monster_select_shortcut = None
DEBUG = False
GAME_WARRIOR = None

# main.py sets these after importing combat
spend_points_menu = None
has_unspent_points = lambda hero: (getattr(hero, 'stat_points', 0) + getattr(hero, 'skill_points', 0)) > 0
_stone_usable = lambda hero: None
debug_menu = None
confirm_continue_if_points_left = lambda hero, prompt='Continue?': True
_real_input = input



def get_damage_bonuses(attacker, context="general", *, ps_rank: int = 1):
    parts = {
        "adrenaline": 0,
        "berserk": 0,
        "war_cry": 0,
        "equipment": 0,
    }

    # ✅ CHANGE: Pull from the new universal container
    # This automatically uses the Warrior's Adrenaline or a Mage's Surge
    parts["adrenaline"] = int(getattr(attacker, "total_special", 0))

    if getattr(attacker, "berserk_active", False):
        parts["berserk"] = int(getattr(attacker, "berserk_bonus", 0))

    if getattr(attacker, "war_cry_turns", 0) > 0:
        parts["war_cry"] = int(getattr(attacker, "war_cry_bonus", 0))

    parts["equipment"] = int(getattr(attacker, "equipment_bonus_damage", 0))

    # --- Context rules (where we prevent broken stacking) -------
    if context == "power_strike_scaling":
        # Never let Berserk participate in the scaling base
        parts["berserk"] = 0

        # For NOW: while Berserk is active, force adrenaline contribution to 3.
        # Later: replace this with level/rank scaling or softcap logic.
        if getattr(attacker, "berserk_active", False):
            parts["adrenaline"] = 3

        # Optional: if War Cry / equipment ever become a PS scaling problem,
        # you can disable them for scaling too by uncommenting:
        # parts["war_cry"] = 0
        # parts["equipment"] = 0

    # --- Future hook (not used yet) -----------------------------
    # if BONUS_POLICY_MODE == "SCALE":
    #     lvl = int(getattr(attacker, "level", 1))
    #     # example: slowly scale berserk
    #     if getattr(attacker, "berserk_active", False):
    #         parts["berserk"] += lvl // 4
    #     # example: scale adrenaline investment
    #     adr_rank = int(getattr(attacker, "adrenaline_rank", 0))
    #     parts["adrenaline"] += adr_rank

    total = sum(parts.values())
    return total, parts


def bonus_parts_to_text(parts: dict):
    """Turns the parts dict into your UI-style list for print lines."""
    out = []
    if parts.get("adrenaline", 0):
        out.append(f"Adrenaline {parts['adrenaline']}")
    if parts.get("berserk", 0):
        out.append(f"Berserk {parts['berserk']}")
    if parts.get("war_cry", 0):
        out.append(f"War Cry {parts['war_cry']}")
    if parts.get("equipment", 0):
        out.append(f"Equipment {parts['equipment']}")
    return out

def monster_math_breakdown(attacker, defender, raw_roll, actual_physical, *,
                             extra_parts=None, tag=None, ignore_defence=False):
    """
    Prints one clear line that includes:
      - Physical impact (roll -> actual)
      - Blocked amount (from the physical roll) — suppressed if ignore_defence=True
      - Extra/true damage parts (poison/fire/acid/etc.) that bypass defence
      - Total immediate damage

    extra_parts: list of tuples like [("Poison", 2), ("Fire", 3)]
    ignore_defence: set True for moves that bypass defence entirely (e.g. Chaos Breath)
    """
    extra_parts = extra_parts or []

    blocked = 0 if ignore_defence else max(0, int(raw_roll) - int(actual_physical))
    extra_total = sum(int(x) for _, x in extra_parts)
    total = int(actual_physical) + extra_total

    eq_parts = [f"Hit {actual_physical}"]
    for name, amt in extra_parts:
        eq_parts.append(f"{name} {amt}")

    line = f"{attacker.name} hits you for {total} damage! (Roll {raw_roll} → " + " + ".join(eq_parts) + ")"
    if blocked > 0:
        line += f" [Blocked {blocked}]"
    if tag:
        line += f"  [{tag}]"

    print(wrap(line) if "wrap" in globals() else line)

def monster_deal_damage(attacker, defender,
                        raw_roll,
                        *,
                        extra_parts=None,
                        tag=None,
                        bypass_defence=False):
    """
    Universal monster damage handler.

    Handles:
    - defence calculation (skipped when bypass_defence=True — psychic attacks)
    - HP subtraction
    - true damage parts
    - math breakdown output
    """

    extra_parts = extra_parts or []

   # 1) Physical damage (defence applies unless bypassed)
    if raw_roll and raw_roll > 0:
        # Passive — Chimera Carapace: reduce player raw ATK by 20% base (35% if Flayed draw)
        reduction = getattr(defender, "chimera_atk_reduction", 0.0)
        if reduction:
            raw_roll = max(1, int(raw_roll * (1.0 - reduction)))
        if bypass_defence:
            # v0.08: Psychic attacks ignore armour — true damage
            actual_physical = raw_roll
        else:
            actual_physical = defender.apply_defence(raw_roll, attacker=attacker)
    else:
        actual_physical = 0

    # 2) Extra true damage
    extra_total = sum(int(x) for _, x in extra_parts)

    # 3) TOTAL DAMAGE
    total = actual_physical + extra_total

    # v0.7.11: Natural berserk halves ALL incoming damage (min 0 if blocked fully).
    # Trinket berserk does NOT reduce damage — artificial aggression, no survival instinct.
    if getattr(defender, "berserk_natural", False) and total > 0:
        total = total // 2

    # 4) Apply HP ONCE (single source of truth)
    defender.hp = max(0, defender.hp - total)

    # 4b) Lycanthropy charge — werewolf damage converts the player
    if attacker.name == "Female Werewolf" and total > 0:
        _lycanthropy_tick(defender, total)

    # 5) Print math line
    monster_math_breakdown(
        attacker,
        defender,
        raw_roll,
        actual_physical,
        extra_parts=extra_parts,
        tag=tag
    )

    # 6) Flayed One charge tick — fills on actual damage through defence
    if actual_physical > 0 and hasattr(attacker, "flayed_charges"):
        _flayed_charge_tick(attacker, defender, actual_physical)

    return total


def _lycanthropy_tick(warrior, damage):
    """
    Track lycanthropy conversion from werewolf damage.
    Every point of damage = 1% conversion. At 100%: forced transformation.
    Only fires when the attacker is a Female Werewolf.
    """
    if damage <= 0:
        return False
    if not hasattr(warrior, "lycanthropy_charge"):
        warrior.lycanthropy_charge = 0
    warrior.lycanthropy_charge = min(100, warrior.lycanthropy_charge + damage)
    bar_filled = int(warrior.lycanthropy_charge / 10)
    bar = "█" * bar_filled + "░" * (10 - bar_filled)
    print(f"      🐺 Lycanthropy: [{bar}] {warrior.lycanthropy_charge}%")
    if warrior.lycanthropy_charge >= 100:
        print(wrap(
            "\n🐺🌙 Your body convulses. Bones crack and reshape. "
            "Fur erupts from your skin. The curse is complete — "
            "you are no longer teraan."
        ))
        print("\n   🐺 You have become a Werewolf Youngling.")
        print("   The arena falls silent as the crowd backs away.")
        print("   Your adventure ends here... but something new begins.")
        log(f"  [LYCANTHROPY] {warrior.name} transformed at 100% — run over")
        return True
    if warrior.lycanthropy_charge >= 75:
        print("      ⚠️  The curse is taking hold — find a cure!")
    elif warrior.lycanthropy_charge >= 50:
        print("      ⚠️  You feel the wolf clawing at your mind...")
    return False

# ── ENTANGLE SYSTEM — Pumpkin Vine Totem ──────────────────────────

def _get_str_modifier(enemy):
    """
    Derive a D&D-style STR modifier from enemy's max ATK.
    10 is the baseline (modifier +0).
    """
    max_atk = getattr(enemy, 'max_atk', 5)
    if max_atk <= 2:
        return -2
    elif max_atk <= 4:
        return -1
    elif max_atk <= 6:
        return 0
    elif max_atk <= 7:
        return 1
    elif max_atk <= 9:
        return 2
    elif max_atk <= 11:
        return 3
    elif max_atk <= 14:
        return 4
    else:
        return 5


def apply_entangle(enemy, dc, vine_dmg, max_turns):
    """
    Apply entangle effect to an enemy. Called when player uses
    the Pumpkin Vine Totem accessory attack.
    """
    import random as _rng
    enemy.entangled = True
    enemy.entangle_dc = dc
    enemy.entangle_vine_dmg = vine_dmg
    enemy.entangle_turns_remaining = max_turns
    enemy.entangle_current_turn = 0  # 0 = hasn't ticked yet

    print()
    print(f"   🌿 ENTANGLE!")
    print(wrap(
        f"    Twisted vines erupt from the totem and coil around "
        f"{enemy.display_name}! They are rooted in place!"
    ))
    log(f"  [ENTANGLE] {enemy.display_name} entangled — DC {dc}, "
        f"vine dmg {vine_dmg}, max {max_turns} turns")


def tick_entangle(enemy):
    """
    Called at the start of the enemy's turn. Returns:
        'skip'  — enemy loses their entire turn
        'half'  — enemy broke free, attack at half damage
        None    — not entangled, proceed normally
    """
    import random as _rng
    if not getattr(enemy, 'entangled', False):
        return None

    enemy.entangle_current_turn += 1
    enemy.entangle_turns_remaining -= 1

    # Turn 1: pure lockdown, no damage
    if enemy.entangle_current_turn == 1:
        print(f"\n   🌿 {enemy.display_name} struggles against the vines!")
        print(f"       Entangled — loses their attack!")
        log(f"  [ENTANGLE] Turn 1 — {enemy.display_name} fully locked")
        if enemy.entangle_turns_remaining <= 0:
            _clear_entangle(enemy)
        return 'skip'

    # Turns 2+: vine damage, then strength check
    vine_dmg = enemy.entangle_vine_dmg
    enemy.hp -= vine_dmg
    print(f"\n   🌿 Vines crush {enemy.display_name} for {vine_dmg} damage! "
          f"(HP: {max(0, enemy.hp)}/{enemy.max_hp})")

    if enemy.hp <= 0:
        log(f"  [ENTANGLE] Vines killed {enemy.display_name} ({vine_dmg} dmg)")
        _clear_entangle(enemy)
        return 'skip'

    # D20 + STR modifier vs DC
    str_mod = _get_str_modifier(enemy)
    roll = _rng.randint(1, 20)
    total = roll + str_mod
    dc = enemy.entangle_dc
    mod_str = f"+{str_mod}" if str_mod >= 0 else str(str_mod)

    print(f"       🎲 Strength check: d20({roll}) {mod_str} = {total} vs DC {dc}")

    if total >= dc:
        # Broke free — halved attack this turn
        print(f"       💪 {enemy.display_name} tears free! (attack halved this turn)")
        log(f"  [ENTANGLE] {enemy.display_name} broke free — roll {roll}{mod_str}={total} vs DC {dc}")
        _clear_entangle(enemy)
        return 'half'
    else:
        # Failed — skip attack
        print(f"       🌿 {enemy.display_name} cannot break free!")
        log(f"  [ENTANGLE] {enemy.display_name} failed check — roll {roll}{mod_str}={total} vs DC {dc}")
        if enemy.entangle_turns_remaining <= 0:
            print(f"       The vines wither and release their hold.")
            _clear_entangle(enemy)
        return 'skip'


def _clear_entangle(enemy):
    """Remove all entangle tracking from an enemy."""
    enemy.entangled = False
    enemy.entangle_dc = 0
    enemy.entangle_vine_dmg = 0
    enemy.entangle_turns_remaining = 0
    enemy.entangle_current_turn = 0


def collect_dot_ticks(hero, is_player=False):
    """
    Returns (total_dot:int, parts:list[tuple[str,int]])
    Also updates duration/stack lists (burns/acid) and expires poison.

    IMPORTANT: This does NOT subtract HP.
    Caller subtracts once.
    """
    parts = []
    total = 0
    fade_msgs = []  # Collected fade messages — printed AFTER damage line

    # v0.7.19: Elemental resistance — read live from the player's equipped
    # armor sockets (Poison/Fire/Acid Sacs). Only ever non-zero for the
    # player (monsters don't have .equipment), regardless of the is_player
    # flag passed in — checked via hasattr so it can't misfire on a monster.
    _resist_poison = _resist_fire = _resist_acid = 0.0
    if hasattr(hero, "equipment"):
        from crafter import get_hero_element_resistance
        _resist_poison = get_hero_element_resistance(hero, "poison")
        _resist_fire   = get_hero_element_resistance(hero, "fire")
        _resist_acid   = get_hero_element_resistance(hero, "acid")

    # v0.8: flat magic_resistance stat — reduces elemental damage by 1/point
    _flat_mr = int(getattr(hero, "magic_resistance", 0) or 0)
    _mr_total_absorbed = 0   # track total damage absorbed by MR this tick phase

    def _apply_resist(amount, resist):
        """Reduce a tick amount by a resistance fraction (0.0-1.0), then flat MR."""
        nonlocal _mr_total_absorbed
        original = amount
        if amount > 0 and resist:
            amount = max(0, round(amount * (1 - resist)))
        if amount > 0 and _flat_mr > 0:
            reduced = min(_flat_mr, amount)
            amount = max(0, amount - _flat_mr)
            _mr_total_absorbed += reduced
        return amount

    # ==========================
    # POISON (flat)
    # ==========================
    if getattr(hero, "poison_active", False):
        if getattr(hero, "poison_skip_first_tick", False):
            hero.poison_skip_first_tick = False
        else:
            dmg = int(getattr(hero, "poison_amount", 0))
            dmg = _apply_resist(dmg, _resist_poison)
            if dmg > 0:
                parts.append(("Poison", dmg))
                total += dmg
            hero.poison_turns -= 1
            if hero.poison_turns <= 0:
                hero.poison_active = False
                if is_player:
                    fade_msgs.append("💨 The poison fades from your body.")
                else:
                    fade_msgs.append(f"💨 The poison fades from {hero.name}.")

    # ==========================
    # EXTRA POISON DOTS (rare+ sac multi-dot)
    # ==========================
    poison_dots = getattr(hero, "poison_dots", [])
    if poison_dots:
        new_pdots = []
        for idx, dot in enumerate(poison_dots, start=1):
            if dot.get("skip", False):
                dot["skip"] = False
                new_pdots.append(dot)
                continue
            ddmg = int(dot.get("dmg", 0))
            ddmg = _apply_resist(ddmg, _resist_poison)
            if ddmg > 0:
                parts.append((f"Poison dot {idx}", ddmg))
                total += ddmg
            dot["turns_left"] -= 1
            if dot["turns_left"] > 0:
                new_pdots.append(dot)
        hero.poison_dots = new_pdots
        if not new_pdots and poison_dots:
            if is_player:
                fade_msgs.append("💨 The extra poison fades.")
            else:
                fade_msgs.append(f"💨 The extra poison fades from {hero.name}.")

    # ==========================
    # BURN STACKS (show ticks)
    # ==========================
    burns = getattr(hero, "burns", [])
    if burns:
        new_burns = []

        for idx, burn in enumerate(burns, start=1):
            if burn.get("skip", False):
                burn["skip"] = False
                new_burns.append(burn)
                continue

            tick = int(burn.get("bonus", 0)) if burn.get("flat", False) else random.randint(1, 3) + int(burn.get("bonus", 0))
            tick = _apply_resist(tick, _resist_fire)

            # ✅ record each tick separately (skip a zero-damage line — can
            # happen now that high fire resistance can round a tick to 0)
            if tick > 0:
                parts.append((f"Burn tick {idx}", tick))
                total += tick

            burn["turns_left"] -= 1
            if burn["turns_left"] > 0:
                new_burns.append(burn)

        hero.burns = new_burns
        hero.fire_stacks = len(new_burns)

        if not new_burns and burns:
            expired_count = len(burns)
            verb = "fade" if expired_count != 1 else "fades"
            fade_msgs.append(f"💨 The flames finally die out ({expired_count} burn stack{'s' if expired_count != 1 else ''} {verb}).")

    # ==========================
    # ACID STACKS (show ticks)
    # ==========================
    acid_stacks = getattr(hero, "acid_stacks", [])
    if acid_stacks:
        new_acid = []

        # Your existing “effective_def is gone → tick harder” logic
        # v0.6.14: fatigue_def_loss now also reduces effective DEF here so acid
        # ticks see the same fully-drained DEF the player feels in combat.
        acid_loss    = getattr(hero, "acid_defence_loss", 0)
        fatigue_loss = getattr(hero, "fatigue_def_loss", 0)
        effective_def = max(0, hero.defence - acid_loss - fatigue_loss)

        for idx, stack in enumerate(acid_stacks, start=1):
            if stack.get("skip", False):
                stack["skip"] = False
                new_acid.append(stack)
                continue

            # Flat tick (player sac) vs random tick (monster acid)
            if stack.get("flat", False):
                tick = int(stack.get("bonus", acid_loss))
            else:
                # v0.6.14: hardened (non-chimera) Hydra Hatchling rolls a softer
                # 2-4 bracket. Standard hydras still hit 3-5. Chimera ignores
                # the hardened flag entirely (it has its own x2 multiplier path).
                if stack.get("hardened", False):
                    base_tick = random.randint(2, 4)
                else:
                    base_tick = random.randint(3, 5) if effective_def == 0 else random.randint(3, 5)
                multiplier = stack.get("multiplier", 1)
                tick = base_tick * multiplier

            tick = _apply_resist(tick, _resist_acid)
            if tick > 0:
                parts.append((f"Acid tick {idx}", tick))
                total += tick

            stack["turns_left"] -= 1

            # Handle restore_in countdown (player sac defence restore)
            if "restore_in" in stack:
                stack["restore_in"] -= 1
                if stack["restore_in"] <= 0:
                    restored = getattr(hero, "acid_defence_loss", 0)
                    hero.defence           = hero.defence + restored
                    hero.acid_defence_loss = 0
                    if is_player:
                        fade_msgs.append("\U0001f9ea The acid dissolves \u2014 your defence recovers!")
                    else:
                        fade_msgs.append(f"\U0001f9ea The acid dissolves \u2014 {hero.name}'s defence recovers!")

            if stack["turns_left"] > 0:
                new_acid.append(stack)

        hero.acid_stacks = new_acid

        if not new_acid and acid_stacks:
            expired_count = len(acid_stacks)
            fade_msgs.append(f"💨 The sizzling finally stops ({expired_count} acid stack{'s' if expired_count > 1 else ''} fade).")

    # ==========================
    # BLEED (variable dmg/turn, ignores defence, no stacking)
    # ==========================
    bleed = getattr(hero, "bleed_turns", 0)
    if bleed > 0:
        if getattr(hero, "bleed_skip", False):
            hero.bleed_skip = False   # first tick: skip damage, activate next turn
        else:
            dmg_min  = getattr(hero, "bleed_dmg_min", 2)
            dmg_max  = getattr(hero, "bleed_dmg_max", dmg_min)
            bleed_dmg = random.randint(dmg_min, dmg_max) if dmg_max > dmg_min else dmg_min
            parts.append(("Bleed", bleed_dmg))
            total += bleed_dmg
            hero.bleed_turns -= 1
            if hero.bleed_turns <= 0:
                if is_player:
                    fade_msgs.append("🩸 Your wound stops bleeding.")
                else:
                    fade_msgs.append(f"🩸 {hero.name}'s wound stops bleeding.")

    # ==========================
    # WARRIOR BLEED DOTS (Goblin Warrior Savage Slash — variable dmg, multi-stack)
    # ==========================
    warrior_bleed_dots = getattr(hero, "warrior_bleed_dots", [])
    if warrior_bleed_dots:
        new_wbdots = []
        for idx, dot in enumerate(warrior_bleed_dots, start=1):
            if dot.get("skip", False):
                dot["skip"] = False
                new_wbdots.append(dot)
                continue
            tick = random.randint(dot.get("dmg_min", 3), dot.get("dmg_max", 5))
            tick = max(1, tick)
            parts.append((f"Savage Bleed {idx}", tick))
            total += tick
            dot["turns_left"] -= 1
            if dot["turns_left"] > 0:
                new_wbdots.append(dot)
        hero.warrior_bleed_dots = new_wbdots
        if not new_wbdots and warrior_bleed_dots:
            if is_player:
                fade_msgs.append("🩸 The savage wounds stop bleeding.")
            else:
                fade_msgs.append(f"🩸 {hero.name}'s savage wounds stop bleeding.")

    # ==========================
    # TRICKSTER BLEED STACKS (Lollipop Flurry — 1-turn bleeds with vampiric heal)
    # ==========================
    trickster_bleeds = getattr(hero, "bleed_stacks", [])
    if trickster_bleeds:
        new_tbleeds = []
        trickster_heal_total = 0
        for idx, bleed in enumerate(trickster_bleeds, start=1):
            if bleed.get("skip", False):
                bleed["skip"] = False
                new_tbleeds.append(bleed)
                continue
            tick = bleed.get("damage", 2)
            parts.append((f"🍭 Lollipop Bleed {idx}", tick))
            total += tick
            # Track heal from trickster-sourced bleeds
            if bleed.get("source") == "trickster":
                trickster_heal_total += tick
            bleed["turns_left"] -= 1
            if bleed["turns_left"] > 0:
                new_tbleeds.append(bleed)
        hero.bleed_stacks = new_tbleeds

        # Lollipop Lick — Trickster heals 50% of bleed damage dealt
        if trickster_heal_total > 0 and not is_player:
            # hero is the player, attacker (enemy) heals — but we don't have
            # enemy ref here. The heal is applied in battle_inner instead.
            pass
        elif trickster_heal_total > 0 and is_player:
            # The player is bleeding from Trickster jabs — store the heal
            # amount on the hero so battle_inner can heal the Trickster
            hero._trickster_heal_pending = int(trickster_heal_total * 0.50)

        if not new_tbleeds and trickster_bleeds:
            if is_player:
                fade_msgs.append("🍭 The lollipop wounds stop bleeding.")
            else:
                fade_msgs.append(f"🍭 {hero.name}'s lollipop wounds stop bleeding.")

    # ==========================
    # ARCANE DOTS (Player Imbue Arrow → enemy, or Monster Arcane Shot → player)
    # Decaying DoT: current_dmg halves each tick (min 1), reduced by magic_resistance.
    # ==========================
    arcane_dots = getattr(hero, "arcane_dots", [])
    if arcane_dots:
        new_adots = []
        for dot in arcane_dots:
            if dot.get("skip", False):
                dot["skip"] = False
                new_adots.append(dot)
                continue
            tick = max(0, dot["current_dmg"] - _flat_mr)
            elem = dot.get("element", "arcane")
            if tick > 0:
                parts.append((f"{elem.title()} burn", tick))
                total += tick
            # Decay for next tick
            dot["current_dmg"] = max(1, dot["current_dmg"] // 2)
            dot["turns_left"] -= 1
            if dot["turns_left"] > 0:
                new_adots.append(dot)
            else:
                if is_player:
                    fade_msgs.append(f"💨 The {elem} burns fade from your body.")
                else:
                    fade_msgs.append(f"💨 The {elem} burns fade from {hero.name}.")
        hero.arcane_dots = new_adots

    # ==========================
    # FROST DOTS (Frost Goblin Frost Slash → player, or Frost Sword → enemy)
    # Flat DoT: current_dmg stays constant each tick (no decay).
    # ==========================
    frost_dots = getattr(hero, "frost_dots", [])
    if frost_dots:
        new_fdots = []
        for dot in frost_dots:
            if dot.get("skip", False):
                dot["skip"] = False
                new_fdots.append(dot)
                continue
            tick = max(0, dot["current_dmg"] - _flat_mr)
            if tick > 0:
                parts.append(("Frostburn", tick))
                total += tick
            dot["turns_left"] -= 1
            if dot["turns_left"] > 0:
                new_fdots.append(dot)
            else:
                if is_player:
                    fade_msgs.append("💨 The frost burns fade from your body.")
                else:
                    fade_msgs.append(f"💨 The frost burns fade from {getattr(hero, 'display_name', hero.name)}.")
        hero.frost_dots = new_fdots

    # ==========================
    # DISEASE (Giant Diseased Rat — Plague Bite)
    # ==========================
    if getattr(hero, "disease_stacks", 0) > 0:
        disease_dmg, disease_parts = tick_disease(hero, is_player=is_player)
        parts.extend(disease_parts)
        total += disease_dmg

    # ==========================
    # PSYCHIC DEBUFF COUNTDOWN
    # (not a damage DoT — counts down duration, handles skip, clears on expiry)
    # ==========================
    if getattr(hero, "psychic_debuff_turns", 0) > 0:
        if getattr(hero, "psychic_debuff_skip", False):
            # First tick: activate the debuff now (it was applied last enemy turn)
            hero.psychic_debuff_skip = False
            _apply_psychic_debuff_to_stats(hero)
            pct = int(getattr(hero, "psychic_atk_debuff", 0) * 100)
            if is_player:
                fade_msgs.append(f"🧠 Psychic Shred takes hold — your ATK and DEF are reduced by {pct}%!")
        else:
            hero.psychic_debuff_turns -= 1
            if hero.psychic_debuff_turns <= 0:
                _clear_psychic_debuff(hero)
                if is_player:
                    fade_msgs.append("🧠 The psychic haze lifts — your ATK and DEF return to normal.")
                else:
                    fade_msgs.append(f"🧠 The psychic haze lifts from {hero.name}.")

    # ==========================
    # PSYCHIC DROWN COUNTDOWN
    # (AP inflation — not a damage DoT, just counts down and clears on expiry)
    # ==========================
    if getattr(hero, "drown_turns", 0) > 0:
        hero.drown_turns -= 1
        if hero.drown_turns <= 0:
            _clear_psychic_drown(hero)
            if is_player:
                fade_msgs.append("💧 The phantom drowning fades — your lungs clear and AP costs return to normal.")
            else:
                fade_msgs.append(f"💧 The drowning effect fades from {hero.name}.")

    # Difficulty DoT scaling — applied to total and each part  — v0.7.11
    # Noob: 80% damage (min 1 per part), Champion: 120% damage (min +1 per part)
    import sys
    _main = sys.modules.get("__main__")
    _diff = getattr(_main, "DIFFICULTY", "warrior") if _main else "warrior"
    if _diff == "noob" and total > 0:
        scaled_parts = []
        new_total = 0
        for name, amt in parts:
            scaled = max(1, round(amt * 0.80))
            scaled_parts.append((name, scaled))
            new_total += scaled
        parts = scaled_parts
        total = new_total
    elif _diff == "champion" and total > 0:
        scaled_parts = []
        new_total = 0
        for name, amt in parts:
            scaled = max(amt + 1, round(amt * 1.20))
            scaled_parts.append((name, scaled))
            new_total += scaled
        parts = scaled_parts
        total = new_total

    # v0.7.11: Natural berserk halves DoT damage too — same survival instinct
    if getattr(hero, "berserk_natural", False) and total > 0:
        halved_parts = [(name, max(0, amt // 2)) for name, amt in parts]
        parts  = halved_parts
        total  = sum(amt for _, amt in parts)

    # v0.8.11: Show magic resistance absorption so player sees it working
    if _mr_total_absorbed > 0 and is_player:
        fade_msgs.insert(0, f"🔮 Elemental Resistance absorbed {_mr_total_absorbed} damage!")

    return total, parts, fade_msgs

DMG_EMOJI = {
    "Hit": "🗡️",
    "Physical": "🗡️",   # optional alias
    "Fire": "🔥",
    "Burn": "🔥",
    "Poison": "☠️",
    "Acid": "🧪",
    "Bleed": "🩸",
    "Frostburn": "❄️",
    "DOT": "🩸",        # fallback
}

def fmt_part(name, amt):
    """
    Clean readable damage formatting.
    Example:
        Burn tick 1 -> 🔥 Burn #1: 2
        Acid tick 2 -> 🧪 Acid #2: 3
        Poison -> ☠️ Poison: 2
    """
    words = name.split()

    base = words[0]
    emo = DMG_EMOJI.get(base, "💥")

    # Convert "Burn tick 2" -> "Burn #2"
    if len(words) >= 3 and words[1].lower() == "tick":
        label = f"{base} #{words[2]}"
    else:
        label = base

    return f"{emo} {label}: {amt} dmg"

def dot_math_breakdown(defender, parts, tag="DoT"):
    if not parts:
        return

    total = sum(int(v) for _, v in parts)
    eq = " + ".join(fmt_part(name, amt) for name, amt in parts)

    # Pick an icon for the front based on first part type
    base0 = parts[0][0].split()[0]
    icon = DMG_EMOJI.get(base0, DMG_EMOJI.get("DOT", "🩸"))

    # If the defender is the enemy (has display_name but not burns on player),
    # say "hits <enemy>" instead of "hits you"
    is_enemy = hasattr(defender, "display_name") and not hasattr(defender, "inventory")
    if is_enemy:
        line = f"{icon} {tag} hits {defender.display_name} for {total} damage! ({eq})"
    else:
        line = f"{icon} {tag} hits you for {total} damage! ({eq})"
    print(wrap(line) if "wrap" in globals() else line)
# ===============================
# [ARENA_LEVEL_CAP and GAME_WARRIOR remain in main — global game state]


# 🎭 RANDOM REST EVENTS
# ----------------------------------------------------------
REST_EVENTS = [
    "Two goblins in the stands start arguing about their bets. One throws a mug at the other.",
    "A tired ogre janitor sweeps monster guts off the sand. He gives you a respectful nod.",
    "A hooded creature whispers: 'You're lasting longer than most... interesting.'",
    "A kobold courier rushes by carrying a sack of coins twice his size.",
    "The crowd chants your name… mixed with loud booing.",
    "A medic monster offers you foul-smelling herbs, then shrugs and eats them himself.",
    "The arena floor rumbles faintly. Something ancient stirs beneath the sand."
]


# ----------------------------------------------------------
# 🧪 USE POTION MENU
# ----------------------------------------------------------
def heal_percent(hero, percent):
    heal_amount = math.ceil(hero.max_hp * percent)
    old_hp = hero.hp
    # If already overhealed, don't reduce HP — just cap at max_hp on the way up
    effective_base = min(hero.hp, hero.max_hp)
    hero.hp = min(hero.max_hp, effective_base + heal_amount)
    actual = hero.hp - old_hp
    if actual > 0:
        print(f"You recover {actual} HP! ({int(percent*100)}% heal)")
    else:
        print(f"You are already at full HP!")

def ap_percent(hero, percent):
    amount = max(1, int(hero.max_ap * percent))
    old_ap = hero.ap
    hero.ap = min(hero.max_ap, hero.ap + amount)
    return hero.ap - old_ap

def mana_percent(hero, percent):
    if not hasattr(hero, "mana") or hero.max_mana == 0:
        print("You don't have a mana pool yet.")
        return

    mana_amount = math.ceil(hero.max_mana * percent)
    old_mana = hero.mana
    hero.mana = min(hero.max_mana, hero.mana + mana_amount)
    actual = hero.mana - old_mana
    print(f"You restore {actual} MP! ({int(percent * 100)}% mana)")


def use_potion_menu(hero, in_combat=False):
    clear_screen()
    print("🧪 Potion Bag\n")

    # Bonus action tracker
    bonus_available = not getattr(hero, "bonus_action_used", False)
    if bonus_available:
        print("⚡ Bonus Action: AVAILABLE — first potion this fight is FREE (no turn cost)")
    else:
        print("⚡ Bonus Action: USED — using a potion will cost your turn")
    print()

    # Count all potions
    total_potions = sum(hero.potions.values())
    if total_potions == 0:
        print("🧪 You reach for your potion bag… but it's empty.")
        print("You have no potions left to use.")
        space()
        input("\n(Press ENTER to continue)")
        return False


    # Build dynamic menu showing ONLY potions you actually have
    available_potions = [
        (name, count) for name, count in hero.potions.items() if count > 0
    ]

    

    for i, (potion, count) in enumerate(available_potions, start=1):
        label = potion.replace("_", " ").title()

        # Rename only for display
        if potion == "heal":
            label = "Potion"
        elif potion == "birthday_cake":
            label = "🎂 Birthday Cake"
        elif potion == "book_of_lost_secrets":
            label = "📖 Book of Lost Secrets"
        elif potion == "nobs_secret_sauce":
            label = "🧪 Nob's Secret Sauce"
        elif potion == "swift_potion":
            label = "⚡ Swift Potion"
        elif potion == "frost_potion":
            label = "❄️ Potion of Frost"
        elif potion == "ye_olde_nog":
            label = "🍺 Ye Ole Nog"
        elif potion == "solstice_present":
            label = "🎁 Solstice Present"
        elif potion == "hot_cocoa":
            label = "☕ Hot Cocoa"

        print(f"{i}) {label} x{count}")
    print(f"{len(available_potions) + 1}) Go back")

    # Choose potion
    choice = input("\nChoose: ").strip()

    # Exit
    if choice == str(len(available_potions) + 1):
        print("You close your potion bag.")
        space()
        return False

    # Validate input
    if not choice.isdigit():
        print("Invalid choice.")
        space()
        return False
        

    index = int(choice) - 1
    if index < 0 or index >= len(available_potions):
        print("Invalid choice.")
        space()
        return False

    # Identify potion
    potion_type, _ = available_potions[index]

    # Warn if using an HP potion at full health
    hp_potions = ("heal", "super_potion", "mega_potion", "full_potion")
    if potion_type in hp_potions and hero.hp >= hero.max_hp:
        print(wrap("⚠️  You are already at full HP! Use the potion anyway?"))
        confirm = _real_input("(y/n) > ").strip().lower()
        if confirm != "y":
            print("You put the potion away.")
            space()
            return False

    # Consume potion ONCE
    hero.potions[potion_type] -= 1

    # Track bonus action
    is_bonus = not getattr(hero, "bonus_action_used", False)
    if is_bonus:
        hero.bonus_action_used = True


    # ---------- Potion Effects ----------
        
    if potion_type == "heal":       
        heal_percent(hero, 0.25)
        print(hp_line(hero.name, hero.hp, hero.max_hp, icon="\U0001F49B"))
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "super_potion":  # 50% heal
        heal_percent(hero, 0.50)
        print(hp_line(hero.name, hero.hp, hero.max_hp, icon="\U0001F49B"))
        continue_text()
        space()
        return "bonus" if is_bonus else True
    
    elif potion_type == "mega_potion":
        heal_percent(hero, 0.75)
        print(hp_line(hero.name, hero.hp, hero.max_hp, icon="\U0001F49B"))
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "full_potion":
        heal_percent(hero, 1.00)
        print(hp_line(hero.name, hero.hp, hero.max_hp, icon="\U0001F49B"))
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "ap":
        recovered = ap_percent(hero, 0.25)
        print(f"\n⚡ You drink an AP potion and recover {recovered} AP!")
        print(ap_line(hero.ap, hero.max_ap))
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "super_ap":
        recovered = ap_percent(hero, 0.50)
        print(f"\n⚡ You drink a Super AP potion and recover {recovered} AP!")
        print(ap_line(hero.ap, hero.max_ap))
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "mega_ap":
        recovered = ap_percent(hero, 0.75)
        print(f"\n⚡ You drink a Mega AP potion and recover {recovered} AP!")
        print(ap_line(hero.ap, hero.max_ap))
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "full_ap":
        recovered = ap_percent(hero, 1.00)
        print(f"\n⚡ You drink a Full AP potion and recover {recovered} AP!")
        print(ap_line(hero.ap, hero.max_ap))
        continue_text()
        space()
        return "bonus" if is_bonus else True
    
    # 🔵 Weak Mana Potion (+5 MP)
    elif potion_type == "mana":
        if hasattr(hero, "mana"):
            old = hero.mana
            hero.mana = min(hero.max_mana, hero.mana + 5)
            print(f"\n🔵 You drink a mana potion and restore {hero.mana - old} MP!")
        else:
            print("\n🔵 You drink a mana potion... but you have no mana pool yet.")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # 🔵 Greater Mana Potion (25%)
    elif potion_type == "greater_mana":
        mana_percent(hero, 0.25)
        print(f"Current MP: {hero.mana}/{hero.max_mana}")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # 💧 Antidote (cure poison)
    elif potion_type == "antidote":
        if hero.poison_active:
            hero.poison_active = False
            hero.poison_amount = 0
            hero.poison_turns = 0
            hero.poison_skip_first_tick = False
            print("\n💧 You drink an antidote — poison cured!")
        else:
            print("\n💧 You drink an antidote... but you're not poisoned.")
        continue_text()
        space()
        return "bonus" if is_bonus else True


    # 🔥🧴 Burn cream (cure fire stacks)
    elif potion_type == "burn_cream":
        if hasattr(hero, "fire_stacks") and hero.fire_stacks > 0:
            hero.burns = []
            hero.fire_stacks = 0
            print("\n🔥🧴 You apply burn cream — all fire stacks removed!")
        else:
            print("\n🔥🧴 You apply burn cream... but you're not burning.")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # 🧪 Cure-All Tonic — clears all physical status effects (NOT psychic)
    # Removes: poison, burn/fire stacks, acid stacks, paralysis, blindness, bleed
    # Does NOT remove: psychic charge, turn_stop reasons that aren't paralysis
    elif potion_type == "cure_all":
        cleared = []
        if hero.poison_active:
            hero.poison_active = False
            hero.poison_amount = 0
            hero.poison_turns = 0
            hero.poison_skip_first_tick = False
            cleared.append("poison")
        if hasattr(hero, "fire_stacks") and hero.fire_stacks > 0:
            hero.burns = []
            hero.fire_stacks = 0
            cleared.append("burns")
        if getattr(hero, "acid_stacks", []):
            hero.acid_stacks = []
            cleared.append("acid")
        if getattr(hero, "paralyzed", False):
            hero.paralyzed = False
            # Only clear turn_stop if it was caused by paralysis — leave psychic-source stops alone
            if getattr(hero, "turn_stop_reason", "") == "paralyzed":
                hero.turn_stop = 0
                hero.turn_stop_reason = ""
            cleared.append("paralysis")
        if getattr(hero, "blind_turns", 0) > 0:
            hero.blind_turns = 0
            hero.blind_long = False
            cleared.append("blindness")
        # v0.7.x BUG FIX: bleed was missing from Cure-All's clear list too —
        # same omission as Frostpine. Covers both regular bleed_turns and
        # Goblin War Blade-style stacked warrior_bleed_dots.
        if getattr(hero, "bleed_turns", 0) > 0 or getattr(hero, "warrior_bleed_dots", []):
            hero.bleed_turns = 0
            hero.bleed_dmg_min = 0
            hero.bleed_dmg_max = 0
            hero.warrior_bleed_dots = []
            cleared.append("bleed")
        if getattr(hero, "disease_stacks", 0) > 0:
            clear_disease(hero, restore_stats=True)
            cleared.append("disease")

        if cleared:
            print(f"\n🧪 The Cure-All burns clean. Cleared: {', '.join(cleared)}.")
        else:
            print("\n🧪 You drink the Cure-All Tonic, but had no afflictions to cure.")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # ⚗️ Elixir — 50% HP and 50% AP in one potion (premium combo restore)
    elif potion_type == "elixir":
        print("\n⚗️ You drink the Elixir.")
        heal_percent(hero, 0.50)        # prints its own "+N HP" line
        recovered_ap = ap_percent(hero, 0.50)
        print(f"⚡ +{recovered_ap} AP recovered.")
        print(hp_line(hero.name, hero.hp, hero.max_hp, icon="💛"))
        print(ap_line(hero.ap, hero.max_ap))
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # 🌿❄️ Frostpine Tonic — Elwyn's gift (40% HP + clear all status + 2 AP)
    elif potion_type == "frostpine_tonic":
        print(wrap(
            "\nYou uncork the small flask. The scent of pine and frost hits you "
            "— it smells like home. You feel your wounds close and your strength return.",
            WIDTH
        ))
        # v0.6.15 BUG FIX: Frostpine was designed (per v0.6.07 patch notes and
        # DEVLOG entry) to fully clear rot BEFORE the 40% heal, so the heal
        # calculates against restored max HP. "Mom's recipe beats the rot every
        # time." This was documented but never actually implemented in the
        # handler. Now it is. Order matters: clear_rot first, then heal_percent.
        clear_rot(hero, restore_hp=False, source="frostpine_tonic")
        heal_percent(hero, 0.40)
        # Clear all status effects
        hero.poison_active = False
        hero.poison_amount = 0
        hero.poison_turns = 0
        hero.poison_skip_first_tick = False
        if hasattr(hero, "fire_stacks"):
            hero.burns = []
            hero.fire_stacks = 0
        hero.acid_stacks = []
        hero.paralyzed = False
        hero.turn_stop = 0
        hero.turn_stop_reason = ""
        hero.blind_turns = 0
        hero.blind_long = False
        # v0.7.x BUG FIX: bleed was missing from the "clear all status" block —
        # Frostpine's own comment/design says it clears everything, but
        # bleed_turns and warrior_bleed_dots were never reset here.
        hero.bleed_turns = 0
        hero.bleed_dmg_min = 0
        hero.bleed_dmg_max = 0
        hero.warrior_bleed_dots = []
        if getattr(hero, "disease_stacks", 0) > 0:
            clear_disease(hero, restore_stats=True)
        # Lycanthropy cure
        if getattr(hero, "lycanthropy_charge", 0) > 0:
            hero.lycanthropy_charge = 0
            print("🐺 The werewolf curse recedes — lycanthropy cured!")
        # Restore 2 AP
        hero.ap = min(hero.max_ap, hero.ap + 2)
        print(f"🌿 HP restored to {hero.hp}/{hero.max_hp}")
        print(f"❄️  All status effects cleared.")
        print(f"⚡ +2 AP restored. ({hero.ap}/{hero.max_ap})")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # ============================================================
    # 🌟 PROGRESSION POTIONS (v0.6.13) — out-of-combat only
    # ============================================================
    # These three potions interact with the level-up / skill systems.
    # They cannot be used during combat — they'd interrupt the turn flow
    # and the prompt menus would feel out of place mid-fight. If a player
    # tries to use one in combat, refund it and bail.

    elif potion_type == "skill_rank_up":
        if in_combat:
            hero.potions[potion_type] += 1  # refund — bail before consumption sticks
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🌟 You can't use a Skill Rank-Up Potion in the middle of a fight.")
            print("    Save it for between battles.")
            continue_text()
            space()
            return False

        # Build list of skills the hero has actually learned (rank >= 1)
        # that aren't already at max rank
        learned = []
        for key, rank in hero.skill_ranks.items():
            if rank <= 0:
                continue
            max_rank = SKILL_DEFS[key]["max_rank"]
            if rank >= max_rank:
                continue
            learned.append(key)

        if not learned:
            hero.potions[potion_type] += 1  # refund — nothing to upgrade
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🌟 The potion shimmers, but you have no learned skills that")
            print("    aren't already maxed. You stow it away for later.")
            continue_text()
            space()
            return False

        print("\n🌟 You uncork the Skill Rank-Up Potion. The liquid glows faintly,")
        print("    waiting for your focus. Which skill do you want to advance?\n")
        for i, key in enumerate(learned, start=1):
            name     = SKILL_DEFS[key]["name"]
            rank     = hero.skill_ranks[key]
            max_rank = SKILL_DEFS[key]["max_rank"]
            print(f"  {i}) {name}  (Rank {rank} → {rank + 1} / {max_rank})")
        print(f"  {len(learned) + 1}) Cancel (don't drink)")

        pick = input("\nChoose: ").strip()
        if pick == str(len(learned) + 1) or not pick.isdigit():
            hero.potions[potion_type] += 1  # refund — cancelled
            if is_bonus:
                hero.bonus_action_used = False
            print("You re-cork the potion.")
            space()
            return False

        idx = int(pick) - 1
        if idx < 0 or idx >= len(learned):
            hero.potions[potion_type] += 1  # refund — invalid choice
            if is_bonus:
                hero.bonus_action_used = False
            print("Invalid choice. You re-cork the potion.")
            space()
            return False

        chosen_key = learned[idx]
        hero.skill_ranks[chosen_key] += 1
        hero.skills.add(chosen_key)
        # v0.7.17: leave hero.skill_progress[chosen_key] untouched — any SP
        # already banked toward this skill wasn't spent by the potion, so it
        # carries forward as partial progress toward the NEW next rank.
        print(f"\n✨ {SKILL_DEFS[chosen_key]['name']} advances to Rank {hero.skill_ranks[chosen_key]}!")
        carried = hero.skill_progress.get(chosen_key, 0)
        if carried > 0:
            new_cost = next_skill_cost(hero, chosen_key)
            if new_cost:
                print(f"   ({carried} SP already banked carries forward: {carried}/{new_cost} toward the next rank.)")
        # Check for cross-skill achievements (e.g. Jack of All Trades)
        if 'check_jack_of_all_trades' in globals():
            check_jack_of_all_trades(hero)
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "stat_point":
        if in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🌟 You can't use a Stat Point Potion in the middle of a fight.")
            print("    Save it for between battles.")
            continue_text()
            space()
            return False

        print("\n🌟 You drink the Stat Point Potion. Strength surges through you")
        print("    — you can feel your body adapting. (+2 stat points)\n")
        hero.stat_points += 2

        # Prompt immediately to assign — simple inline menu, no per-level cap
        # (the potion is rare and the player paid for it; let them dump both
        # points into one stat if they want).
        while hero.stat_points > 0:
            print(f"\nStat Points remaining: {hero.stat_points}")
            print(f"  1) +5 Max HP")
            print(f"  2) +1 Attack")
            print(f"  3) +1 Defense")
            print(f"  4) +1 Max AP")
            print(f"  5) Save remaining points for later")

            ch = input("\nChoose: ").strip()
            if ch == "1":
                hero.max_hp += 5
                hero.hp     += 5
                hero.max_overheal = int(hero.max_hp * 1.10)
                hero.stat_points -= 1
                print("  → Max HP increased!")
            elif ch == "2":
                hero.min_atk += 1
                hero.max_atk += 1
                hero.stat_points -= 1
                print("  → Attack increased!")
            elif ch == "3":
                hero.defence += 1
                # v0.7.17: also track in base_defence — see level_up_menu fix,
                # same reasoning: recalculate_defence() would otherwise wipe
                # this point after the very next fight.
                hero.base_defence = getattr(hero, "base_defence", 0) + 1
                hero.stat_points -= 1
                print("  → Defense increased!")
            elif ch == "4":
                hero.max_ap += 1
                hero.ap = min(hero.ap + 1, hero.max_ap)
                hero.stat_points -= 1
                print("  → Max AP increased!")
            elif ch == "5":
                print(f"  → Saved {hero.stat_points} stat point(s) for later.")
                break
            else:
                print("  Invalid choice.")

        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "skill_point":
        if in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🌟 You can't use a Skill Point Potion in the middle of a fight.")
            print("    Save it for between battles.")
            continue_text()
            space()
            return False

        print("\n🌟 You drink the Skill Point Potion. Insight blooms in your mind")
        print("    — techniques you've been chasing feel suddenly closer. (+2 skill points)")
        hero.skill_points += 2

        # Drop the player into the skill tree immediately to spend the points.
        # show_skill_tree handles partial investment, multi-rank, and progress
        # banking — exactly what we want. Player can also back out and save the
        # points for later via the tree's "0) Back" option.
        if 'show_skill_tree' in globals():
            show_skill_tree(hero)
        else:
            print(f"\n(You now have {hero.skill_points} skill point(s) banked.)")

        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "arcane_ward":
        if in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🔮 You can't use an Arcane Ward in the middle of a fight.")
            print("    Save it for between battles.")
            continue_text()
            space()
            return False

        hero.magic_resistance = getattr(hero, "magic_resistance", 0) + 1
        print("\n🔮 You drink the Arcane Ward. A faint shimmer ripples across your skin")
        print(f"    — elemental attacks feel less threatening. (+1 Elemental Resistance)")
        print(f"    🔮 Elemental Resistance: {hero.magic_resistance}")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "fort_draught":
        if in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🛡️ You can't use a Fortification Draught in the middle of a fight.")
            print("    Save it for between battles.")
            continue_text()
            space()
            return False

        hero.defence += 1
        print("\n🛡️ You drink the Fortification Draught. Your skin hardens")
        print(f"    — you feel tougher, more resilient. (+1 Defence)")
        print(f"    🛡️ Defence: {hero.defence}")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "silver_tonic":
        # Silver Tonic — cure lycanthropy. Usable in or out of combat.
        lyc = getattr(hero, "lycanthropy_charge", 0)
        if lyc <= 0:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🐺 You drink the Silver Tonic, but there's no curse to purge.")
            print("    The liquid burns going down for nothing.")
            continue_text()
            space()
            return False

        hero.lycanthropy_charge = 0
        print("\n🐺 You drink the Silver Tonic. Liquid silver courses")
        print("    through your veins — agonizing, but cleansing.")
        print(f"    The werewolf curse recedes completely. (Lycanthropy: 0%)")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "monster_candy":
        # Monster Candy — throw at enemy to fear them for 1 turn.
        # Only usable in combat.
        if not in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n👹 Monster Candy can only be used in combat!")
            continue_text()
            space()
            return False
        # Fear the enemy — they skip their next turn
        print("\n👹 You hurl the Monster Candy at your foe!")
        print("    It explodes in a burst of dark sugar and spectral faces!")
        # Set turn stop on enemy
        enemy = getattr(hero, "_current_enemy", None)
        if enemy:
            enemy.turn_stop = 1
            enemy.turn_stop_reason = "feared"
            print(f"    {enemy.display_name} is FEARED — they lose their next turn!")
            log(f"  [MONSTER CANDY] {enemy.display_name} feared for 1 turn")
        else:
            print("    Dark energy crackles but finds no target...")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # ── Seasonal collectibles (v0.8.04) ──

    elif potion_type == "birthday_cake":
        from collectibles import apply_birthday_cake
        result = apply_birthday_cake(hero, in_combat)
        if result:
            return "bonus" if is_bonus else True
        return False

    elif potion_type == "book_of_lost_secrets":
        if in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n📖 You can't study the Book in the middle of a fight.")
            print("    Save it for between battles.")
            continue_text()
            space()
            return False
        from collectibles import apply_book_of_lost_secrets
        result = apply_book_of_lost_secrets(hero)
        if result:
            return "bonus" if is_bonus else True
        return False

    # ── Speed potions (v0.8.05) ──

    elif potion_type == "nobs_secret_sauce":
        if not in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🧪 Nob's Secret Sauce is meant for the arena — save it for combat.")
            continue_text()
            space()
            return False
        print(wrap(
            "You uncork the dark vial and down its contents. The taste is foul — like burnt herbs "
            "and something you'd rather not identify. But the effect is immediate.",
        ))
        space()
        # Double attack flag
        hero.speed_potion_active = True
        # Stat buff: +15% ATK, +1 min ATK, +1 DEF, +1 AP for 2 turns
        hero.nobs_sauce_turns = 2
        atk_boost = max(1, math.ceil(hero.max_atk * 0.15))
        hero.nobs_sauce_atk_boost = atk_boost
        hero.nobs_sauce_min_boost = 1
        hero.min_atk += 1
        hero.max_atk += atk_boost
        hero.defence += 1
        hero.ap += 1
        print("🧪 Nob's Secret Sauce kicks in!")
        print(f"   ⚔️ +{atk_boost} ATK ({'+15%'}), +1 min ATK for 2 turns")
        print(f"   🛡️ +1 DEF for 2 turns")
        print(f"   ⚡ +1 AP restored")
        print(f"   💨 Double attack this turn!")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # ❄️ Potion of Frost — +3 ice damage on weapon for entire fight
    # 3 charges (2 against bosses). Each basic attack that lands consumes
    # one charge and deals +3 magic ice damage (ignores DEF, reduced by MR).
    elif potion_type == "frost_potion":
        if not in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n❄️ The Potion of Frost is meant for combat — save it for a fight.")
            continue_text()
            space()
            return False
        # v0.8.17: Frost Potion lasts the entire fight — no charges.
        print(wrap(
            "You uncork the frost-blue vial and pour it over your blade. "
            "Ice crystals bloom along the edge, radiating bitter cold."
        ))
        space()
        hero.frost_potion_active = True
        print("❄️ Potion of Frost active! +3 ice damage per hit (lasts entire fight)")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    # 🍺 Ye Ole Nog — full HP + full AP + clear all ailments
    elif potion_type == "ye_olde_nog":
        print(wrap(
            "You crack open a bottle of Ye Ole Nog. The rich, spiced eggnog "
            "warms your entire body — wounds close, strength returns, and every "
            "ailment melts away like frost in the sun."
        ))
        space()
        # Full HP
        hero.hp = hero.max_hp
        # Full AP
        hero.ap = hero.max_ap
        # Clear ALL ailments (same as Frostpine but comprehensive)
        hero.poison_active = False
        hero.poison_amount = 0
        hero.poison_turns = 0
        hero.poison_skip_first_tick = False
        if hasattr(hero, "fire_stacks"):
            hero.burns = []
            hero.fire_stacks = 0
        hero.acid_stacks = []
        hero.paralyzed = False
        hero.turn_stop = 0
        hero.turn_stop_reason = ""
        hero.blind_turns = 0
        hero.blind_long = False
        hero.bleed_turns = 0
        hero.bleed_dmg_min = 0
        hero.bleed_dmg_max = 0
        hero.warrior_bleed_dots = []
        if getattr(hero, "disease_stacks", 0) > 0:
            clear_disease(hero, restore_stats=True)
        if getattr(hero, "lycanthropy_charge", 0) > 0:
            hero.lycanthropy_charge = 0
            print("🐺 The werewolf curse recedes — lycanthropy cured!")
        # Clear rot too
        clear_rot(hero, restore_hp=False, source="ye_olde_nog")
        # Clear frost dots
        hero.frost_dots = []

        print(f"💛 HP fully restored: {hero.hp}/{hero.max_hp}")
        print(f"⚡ AP fully restored: {hero.ap}/{hero.max_ap}")
        print("✨ All ailments cleared!")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "hot_cocoa":
        print(wrap(
            "You sip a steaming mug of hot cocoa. Rich chocolate warmth "
            "spreads through your body, thawing frost from your veins."
        ))
        space()
        # 50% HP restore
        heal_amount = hero.max_hp // 2
        hero.hp = min(hero.hp + heal_amount, hero.max_hp)
        # 50% AP restore
        ap_amount = hero.max_ap // 2
        hero.ap = min(hero.ap + ap_amount, hero.max_ap)
        # Clear frost DoTs
        frost_cleared = len(getattr(hero, "frost_dots", []))
        hero.frost_dots = []
        print(f"💛 HP restored: +{heal_amount} ({hero.hp}/{hero.max_hp})")
        print(f"⚡ AP restored: +{ap_amount} ({hero.ap}/{hero.max_ap})")
        if frost_cleared > 0:
            print(f"❄️ {frost_cleared} frost effect{'s' if frost_cleared != 1 else ''} thawed away!")
        else:
            print("❄️ No frost effects to clear.")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "solstice_present":
        # Out-of-combat only — this is a progression gift, not a battle item
        if in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n🎁 This gift should be opened outside of combat — save it for after the fight.")
            continue_text()
            space()
            return False

        print(wrap(
            "You unwrap the Solstice Present. A warm golden light spills "
            "out, swirling around you. The blessings of Winter fill your being."
        ))
        space()

        # --- Part 1: One random stat buff (same weights as level_up) ---
        p1_options = ["hp", "atk", "def", "adr"]
        p1_weights = [50, 30, 30, 20]
        buff = random.choices(p1_options, weights=p1_weights)[0]
        if buff == "hp":
            hero.max_hp += 5
            hero.hp += 5
            print("💖 Winter's Gift: +5 Max HP")
        elif buff == "atk":
            hero.min_atk += 1
            hero.max_atk += 1
            print("⚔️ Winter's Gift: +1 Attack")
        elif buff == "def":
            hero.defence += 1
            hero.base_defence = getattr(hero, "base_defence", 0) + 1
            print("🛡️ Winter's Gift: +1 Defense")
        elif buff == "adr":
            hero.perm_special += 1
            print("🔥 Winter's Gift: Adrenaline +1 (Permanent Damage)")

        # --- Part 2: One random specialization buff (same weights as level_up) ---
        p2_options = ["skill", "stat", "ap", "berserk", "magic_res"]
        p2_weights = [25, 25, 20, 15, 15]
        spec = random.choices(p2_options, weights=p2_weights)[0]
        if spec == "skill":
            hero.skill_points += 1
            print("📜 Winter's Gift: +1 Bonus Skill Point")
        elif spec == "stat":
            hero.stat_points += 1
            print("📈 Winter's Gift: +1 Bonus Stat Point")
        elif spec == "ap":
            hero.max_ap += 1
            hero.ap = min(hero.ap + 1, hero.max_ap)
            print("⚡ Winter's Gift: +1 Max AP (+1 AP restored)")
        elif spec == "berserk":
            hero.berserk_bonus += 1
            print(f"🩸 Winter's Gift: +1 Berserk Power (Now +{hero.berserk_bonus} dmg)")
        elif spec == "magic_res":
            hero.magic_resistance += 1
            print(f"🔮 Winter's Gift: +1 Elemental Resistance (Now {hero.magic_resistance})")

        # --- Bonus: 20% chance for extra +1 Magic Resistance ---
        if random.random() < 0.20:
            hero.magic_resistance += 1
            print(f"\n❄️ ✨ The cold blesses you further! +1 Bonus Magic Resistance (Now {hero.magic_resistance})")

        print()
        print("🎁 The light fades. You feel stronger.")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    elif potion_type == "swift_potion":
        if not in_combat:
            hero.potions[potion_type] += 1  # refund
            if is_bonus:
                hero.bonus_action_used = False
            print("\n⚡ The Swift Potion is meant for combat — save it for a fight.")
            continue_text()
            space()
            return False
        print(wrap(
            "You drink the Swift Potion. Your limbs feel light, your reflexes sharpen.",
        ))
        space()
        hero.speed_potion_active = True
        print("⚡ Swift Potion active! Double attack this turn!")
        continue_text()
        space()
        return "bonus" if is_bonus else True

    else:
        print(f"\nYou used {potion_type}, but its effect isn't implemented yet.")
        space()



# ----------------------------------------------------------
# 📈 LEVEL-UP MENU
# ----------------------------------------------------------


def rest_phase(hero):
    clear_screen()
    print("🏟️ INTERMISSION — A Brief Respite\n")

    # ------------------------------------
    # 💖 10% HEAL USING round()
    # ------------------------------------
    round_heal = max(1, round(hero.max_hp * 0.10))
    hero.hp = min(hero.max_overheal, hero.hp + round_heal)

    print(wrap(
        f"You are allowed a brief respite in between rounds. "
        f"You recover {round_heal} HP.\n"
        f"Your HP is now {hero.hp}/{hero.max_hp}."
    ))
    space(2)

    # ------------------------------------
    # 🔵 AP RESTORATION LOGIC (Arena Rules)
    # ------------------------------------
    old_ap = hero.ap
    hero.ap = min(hero.max_ap, hero.ap + 1)
    print(f"🔵 You recover {hero.ap - old_ap} AP from resting.")
    print(ap_line(hero.ap, hero.max_ap))

    reset_between_rounds(hero)

    space(2)

    # ------------------------------------
    # 🎭 RANDOM REST EVENT
    # ------------------------------------
    event = random.choice(REST_EVENTS)
    print("🔸 During your rest…")
    print(wrap(event))
    space(2)

    # ------------------------------------
    # 🧭 REST MENU LOOP
    # ------------------------------------
    while True:
        clear_screen()
        print("What would you like to do before the next fight?")
        print("1) Use a potion")

        heal_rank = hero.skill_ranks.get("heal", 0)
        has_points = has_unspent_points(hero)

        option = 2
        heal_option = None
        spend_option = None
        status_option = None
        stats_option = None
        equip_option = None
        cont_option = None

        # Only show Heal if learned
        if heal_rank > 0:
            print(f"{option}) Use First Aid")
            heal_option = str(option)
            option += 1

        if has_points:
            print(f"{option}) Spend points (stats & skills)")
            spend_option = str(option)
            option += 1

        print(f"{option}) Check Status")
        status_option = str(option)
        option += 1

        print(f"{option}) View all game stats")
        stats_option = str(option)
        option += 1

        print(f"{option}) Inventory & Equipment")
        equip_option = str(option)
        option += 1

        log_option = None
        if COMBAT_LOG:
            print(f"{option}) Review Combat Log")
            log_option = str(option)
            option += 1

        # Only show title switcher if player has 2+ titles
        title_option = None
        if len(getattr(hero, "titles", set())) >= 2:
            print(f"{option}) Change Active Title")
            title_option = str(option)
            option += 1

        # Only show stone option if equipped and has charges
        stone_option = None
        _stone = _stone_usable(hero)
        if _stone:
            bonus_tag = " ⚡ FREE" if not getattr(hero, "bonus_action_used", False) else ""
            print(f"{option}) Use Waterlogged Stone ({_stone.stone_charges}/{_stone.stone_max_charges} charges) — restore AP{bonus_tag}")
            stone_option = str(option)
            option += 1

        print(f"{option}) Continue to next opponent")
        cont_option = str(option)

        raw = input("\nChoose: ")
        if isinstance(raw, tuple):
            print("Debug input ignored here.")
            continue

        choice = raw.strip()

        if choice == "1":
            use_potion_menu(hero)
            continue

        if heal_option and choice == heal_option:
            if hero.hp >= hero.max_hp:
                print("You're already at full health.")
                continue_text()
            else:
                from combat_skills import heal as _heal; _heal(hero)
                continue_text()
            continue

        if spend_option and choice == spend_option:
            spend_points_menu(hero)
            continue

        if choice == status_option:
            hero.show_combat_stats()
            input("\nPress Enter...")
            continue

        if choice == stats_option:
            hero.show_all_game_stats()
            input("\nPress Enter...")
            continue

        if choice == equip_option:
            inventory_menu(hero)
            space()
            continue

        if log_option and choice == log_option:
            view_combat_log()
            continue

        if title_option and choice == title_option:
            switch_title_menu(hero)
            continue

        if stone_option and choice == stone_option:
            use_waterlogged_stone(hero)
            input("\nPress Enter...")
            continue

        if choice == cont_option:
            if has_unspent_points(hero) and not confirm_continue_if_points_left(hero):
                spend_points_menu(hero)
                continue

            print("You steel yourself for the next battle...")
            space()
            break

        print("Invalid choice.\n")
        space()






       
            



def offer_loot(warrior, loot):
    """
    Show loot detail, ask player to equip now or save for later.
    Used after every enemy defeat so players never miss a drop.
    """
    print(f"\n🎁 Loot acquired!\n")
    print(loot.full_detail())
    print()

    # Check what's currently in that slot
    if loot.slot == "ring":
        f1 = warrior.equipment.get("finger_1")
        f2 = warrior.equipment.get("finger_2")
        if f1 and f2:
            print(wrap(f"Both fingers full: F1 {f1.short_label()} | F2 {f2.short_label()}"))
        elif f1:
            print(wrap(f"Finger 1: {f1.short_label()}  (Finger 2 is empty)"))
        elif f2:
            print(wrap(f"Finger 2: {f2.short_label()}  (Finger 1 is empty)"))
    else:
        current = warrior.equipment.get(loot.slot)
        if current:
            print(wrap(f"Currently equipped in {loot.slot} slot: {current.short_label()}"))

    while True:
        choice = _real_input(f"Equip {loot.name} now? (y/n): ").strip().lower()
        if choice == "y":
            # v0.6.19: equip_item returns False on cancel/block (e.g. 1H weapon
            # vs 2H equipped, two-handed confirm declined, ring cancel). Without
            # this fallback the loot was silently lost — the bug that ate a
            # tester's Javelina Tusk against a Walking Staff main_hand.
            if not equip_item(warrior, loot):
                warrior.inventory.append(loot)
                print(wrap(f"{loot.name} saved to your bag instead."))
            break
        elif choice == "n":
            warrior.inventory.append(loot)
            print(wrap(f"{loot.name} saved to your bag."))
            break
        else:
            print("Enter y or n.")

    log(f"  [LOOT] {loot.short_label()} dropped.")




def apply_turn_stop(hero, turns=1, reason="Stunned"):
    """
    Apply a turn-stopping status (stun/freeze/paralyze/etc.).
    Does not handle anti-chain logic; the combat loop does.
    """
    hero.turn_stop = max(getattr(hero, "turn_stop", 0), turns)
    hero.turn_stop_reason = reason
    if reason == "Paralyzed":
        hero.paralyzed = True   # lets First Aid R4+ detect and cure this


def resolve_player_turn_stop(hero):
    """
    Returns True if the player's action is blocked this turn.

    Paralyze rules:
      - Multi-turn paralyze (chimera): consecutive Lost turns with no breathe
        between them. Breathe turn only granted after ALL turns expire.
      - After the breathe turn, post_paralyze_guard = True so the enemy cannot
        re-paralyze until the player has landed one full free attack.

    Non-paralyze stuns: original behavior - max 1 consecutive lost turn.
    """
    # Backward safety
    if not hasattr(hero, "turn_stop"):
        hero.turn_stop = 0
    if not hasattr(hero, "turn_stop_reason"):
        hero.turn_stop_reason = ""
    if not hasattr(hero, "turn_stop_chain_guard"):
        hero.turn_stop_chain_guard = False
    if not hasattr(hero, "post_paralyze_guard"):
        hero.post_paralyze_guard = False

    if hero.turn_stop <= 0:
        hero.turn_stop_chain_guard = False
        return False

    is_paralyze = (hero.turn_stop_reason == "Paralyzed")

    # --- Breathe turn (chain guard fired last lost turn) ---
    if hero.turn_stop_chain_guard:
        if is_paralyze:
            # True consecutive lockdown: only grant breathe when all turns gone
            if hero.turn_stop > 0:
                # Still turns remaining - lock again, no breathe yet
                hero.turn_stop -= 1
                return True
            else:
                # All turns expired - grant breathe turn now
                # post_paralyze_guard blocks re-paralysis until player acts
                hero.turn_stop_chain_guard = False
                hero.paralyzed = False
                hero.turn_stop_reason = ""
                hero.post_paralyze_guard = True
        else:
            # Non-paralyze: original wipe behavior
            hero.turn_stop = 0
            hero.turn_stop_reason = ""
            hero.turn_stop_chain_guard = False
        return False

    # --- First lost turn ---
    hero.turn_stop -= 1
    hero.turn_stop_chain_guard = True
    return True

def simple_trainer_reaction_stub(hero):
    # NOTE: full implementation below near trainer_stat_point_scene
    pass

def tick_war_cry(hero):
    if getattr(hero, "war_cry_turns", 0) > 0:

        # ✅ Do not tick on the same turn it was applied
        if getattr(hero, "war_cry_skip_first_tick", False):
            hero.war_cry_skip_first_tick = False
            return

        hero.war_cry_turns -= 1
        if hero.war_cry_turns == 0:
            hero.war_cry_bonus = 0
            print("🗣️ Your War Cry fades.")




def deactivate_berserk(hero):
    hero.berserk_active   = False
    hero.berserk_bonus    = 0
    hero.berserk_turns    = 0
    hero.berserk_pending  = False
    hero.berserk_natural  = False   # v0.7.11: clear damage reduction flag

def clear_all_burns(hero):
    hero.burns = []
    hero.fire_stacks = 0
    hero.fire_turns = 0
    hero.fire_skip_first_tick = False

def clear_rot(hero, restore_hp=False, source="rest"):
    """Remove all rot from the player. Max HP is restored to pre-rot value.
    restore_hp=True also heals current HP back to the restored max (used for
    long rest / Patronus intervention / Chimera intervention).
    Regular rest clears rot but does NOT restore HP — player heals naturally."""
    loss = getattr(hero, "rot_max_hp_loss", 0)
    if loss <= 0:
        return
    hero.max_hp          += loss
    hero.max_overheal     = int(hero.max_hp * 1.10)
    hero.rot_max_hp_loss  = 0
    hero.rot_base_max_hp  = 0
    if restore_hp:
        hero.hp = hero.max_hp
        print(wrap(f"✨ The rot lifts — your vitality is fully restored! Max HP recovered (+{loss})."))
    else:
        print(wrap(f"🟫 The rot fades — your Max HP recovers (+{loss})."))


# ====================================================================
# COMBAT FATIGUE (v0.6.14)
# ====================================================================
# Long fights now apply a focus-streak save mechanic to prevent stalemates.
# Both player and monster roll independently against escalating DCs:
#   Save tier 0: d20 >= 10 to hold focus
#   Save tier 1: d20 >= 15 to hold focus
#   Save tier 2: d20 >= 20 to hold focus
# Pass -> advance one tier (tier 2 passing wraps back to tier 0).
# Fail -> lose 1 DEF if roll <= 13, lose 2 DEF if roll >= 14. Tier resets to 0.
# DEF loss is tracked in fatigue_def_loss (separate from acid_defence_loss so
# they stack independently). Both are subtracted from effective DEF in
# apply_defence and elsewhere.
#
# Thresholds:
#   Regular monsters: kicks in starting turn 10
#   Bosses (Young Chimera, Patronus): kicks in starting turn 15
# Reset on fight end via reset_after_battle / reset_between_rounds.
# ====================================================================

FATIGUE_DC_BY_TIER = {0: 10, 1: 15, 2: 20}

def init_fatigue(entity):
    """Make sure the entity has fatigue state. Safe to call repeatedly."""
    if not hasattr(entity, "fatigue_def_loss"):
        entity.fatigue_def_loss = 0
    if not hasattr(entity, "fatigue_save_tier"):
        entity.fatigue_save_tier = 0

def fatigue_threshold_for(enemy):
    """Bosses (Chimera/Patronus) get a higher threshold so scripted long
    fights aren't ground down by fatigue too early. Everyone else: turn 10."""
    name = getattr(enemy, "name", "")
    if name in ("Young Chimera", "Patronus"):
        return 15
    return 10

def roll_fatigue_save(entity, turn_count, enemy, is_player):
    """
    Roll a focus-streak save for one side. Called at the start of that side's
    turn after the threshold. Mutates entity.fatigue_def_loss and
    entity.fatigue_save_tier in place. Returns nothing.

    Silent rolls — narrate outcome only, no dice numbers shown (per design).
    """
    threshold = fatigue_threshold_for(enemy)
    if turn_count < threshold:
        return

    init_fatigue(entity)

    tier = entity.fatigue_save_tier
    dc   = FATIGUE_DC_BY_TIER.get(tier, 10)
    roll = random.randint(1, 20)

    if roll >= dc:
        # Pass — advance one tier, wrap from 2 back to 0
        entity.fatigue_save_tier = (tier + 1) % 3
        if is_player:
            # Only narrate on the harder saves so we're not spamming "focus holds"
            # every turn. Tier 0 -> tier 1 is the easy one; tier 1 -> tier 2 and
            # tier 2 -> 0 are the dramatic ones worth flagging.
            if tier == 1:
                print(wrap("\U0001f9d8  Your focus holds — you steady your stance."))
            elif tier == 2:
                print(wrap("\U0001f9d8  Through the haze of exhaustion, you find a second wind!"))
        return

    # Fail — lose DEF and reset tier
    loss = 2 if roll >= 14 else 1
    entity.fatigue_def_loss += loss
    entity.fatigue_save_tier = 0

    if is_player:
        if loss == 1:
            print(wrap(f"\U0001f4a8 Fatigue creeps in — your guard wavers. (-{loss} DEF)"))
        else:
            print(wrap(f"\U0001f4a8 The long fight catches up with you — your stance breaks! (-{loss} DEF)"))
    else:
        # Show monster fatigue too so the player feels the mutual pressure
        ename = getattr(enemy, "display_name", enemy.name)
        if loss == 1:
            print(wrap(f"\U0001f4a8 {ename}'s guard sags from the long fight. (-{loss} DEF)"))
        else:
            print(wrap(f"\U0001f4a8 {ename} stumbles, exhausted — its defence falters! (-{loss} DEF)"))


def clear_all_status_effects(hero):
    """Clears all harmful status effects"""
    clear_all_burns(hero)
    clear_rot(hero, restore_hp=True, source="intervention")

    hero.poison_active = False
    hero.poison_amount = 0
    hero.poison_turns = 0
    hero.poison_skip_first_tick = False
    hero.poison_dots = []

    hero.blind_turns = 0
    hero.blind_long = False

    hero.paralyzed = False
    hero.paralyze_turns = 0

    hero.acid_stacks = []
    hero.acid_defence_loss = 0
    hero.warrior_bleed_dots = []

    # Disease — full restore on intervention (stats AND current values)
    clear_disease(hero, restore_stats=True)

    # Arcane DoT (Hobgoblin Arcane Archer)
    _clear_arcane_dot(hero)

    # Frost DoT (Frost Goblin / Frost Sword)
    hero.frost_dots = []

    # Potion of Frost — clear weapon ice buff between fights
    hero.frost_potion_active = False   # v0.8.17: lasts entire fight, clears here

    # v0.6.14: combat fatigue — wipe on fight end, DEF auto-restores via the
    # effective_def calc (apply_defence subtracts fatigue_def_loss from base).
    hero.fatigue_def_loss  = 0
    hero.fatigue_save_tier = 0

    # v0.7.12: recalculate defence from scratch after warp — replaces the
    # broken delta-restore that failed with stacked title/gear bonuses.
    try:
        from equipment import recalculate_defence
        recalculate_defence(hero)
    except Exception:
        # Fallback: at least clear the warp attributes so they don't persist
        for attr in ("defence_warp_phase", "defence_warp_original_defence",
                     "defence_warp_snapshot"):
            if hasattr(hero, attr):
                delattr(hero, attr)

    # NOTE: Psychic debuffs are NOT cleared here — requires Triage (rank 6+)

def reset_between_rounds(hero, full_rest=False):
    """
    Cleanup between arena fights.

    full_rest=False (default): standard inter-round cleanup. Berserk carries
                               over while berserk_turns > 0 — fury is allowed
                               to ride into the next fight.
    full_rest=True:            true "a day passes" rest (round 4-5 interlude).
                               Berserk fully wipes, no matter how many charges
                               remain.
    """
    # DoTs / debuffs that should not persist between fights
    clear_all_burns(hero)
    clear_rot(hero, restore_hp=False, source="rest")  # rot clears, HP not restored

    hero.poison_active = False
    hero.poison_amount = 0
    hero.poison_turns = 0
    hero.poison_skip_first_tick = False   # ✅ add

    hero.fire_stacks = 0                  # ✅ add (if HUD uses it)

    # Adrenaline — clears between fights, rebuilds naturally from first hit taken
    hero.current_bonus_damage = 0
    hero.temp_special = 0
    hero.total_special = hero.perm_special   # perm stays, temp resets

    hero.war_cry_bonus = 0
    hero.war_cry_turns = 0

    # Iron Guard — clear between fights
    hero.iron_guard_pct = 0.0
    hero.iron_guard_turns = 0
    hero.iron_guard_impenetrable = False
    hero.iron_guard_skip_first_tick = False

    # Charismatic Speaker — strip the per-fight 15% ATK buff
    if "charismatic_speaker" in getattr(hero, "titles", set()):
        bonus = getattr(hero, "charismatic_speaker_bonus", 2)
        hero.min_atk = max(1, hero.min_atk - bonus)
        hero.max_atk = max(hero.min_atk, hero.max_atk - bonus)
        hero.charismatic_speaker_bonus = 0

    hero.blind_turns = 0
    hero.blind_long = False

    hero.turn_stop = 0
    hero.turn_stop_reason = ""
    hero.turn_stop_chain_guard = False
    hero.paralyze_vulnerable = False
    hero.paralyzed = False
    hero.post_paralyze_guard = False

    hero.acid_stacks = []
    hero.acid_defence_loss = 0
    hero.warrior_bleed_dots = []       # Savage Slash stacks don't carry between rounds
    hero._current_enemy = None         # v0.8.05: clear combat target ref

    # Disease — stats restore (max AP/HP caps come back, current stays)
    clear_disease(hero, restore_stats=True)

    # Arcane DoT (Hobgoblin Arcane Archer)
    _clear_arcane_dot(hero)

    # Frost DoT (Frost Goblin / Frost Sword)
    hero.frost_dots = []

    # v0.6.14: combat fatigue resets between rounds — each new fight starts fresh
    hero.fatigue_def_loss  = 0
    hero.fatigue_save_tier = 0


    # --- Fallen Warrior: Defence Warp cleanup (boss-only debuff) ---
    # v0.7.12: recalculate from scratch — replaces broken delta restore.
    try:
        from equipment import recalculate_defence
        recalculate_defence(hero)
    except Exception:
        for attr in ("defence_warp_phase", "defence_warp_original_defence",
                     "defence_warp_snapshot"):
            if hasattr(hero, attr):
                delattr(hero, attr)

    # --- Berserk ---
    # Design rule: berserk carries over between rounds while charges remain.
    # The only full clear is the round 4-5 interlude (full_rest=True), which
    # is the one true "a day passes" moment.
    if full_rest:
        if getattr(hero, "berserk_active", False):
            print("\n\U0001fa78 The berserk rage fades as the day passes. You feel the cold return.")
        hero.berserk_active  = False
        hero.berserk_bonus   = 0
        hero.berserk_turns   = 0
        hero.berserk_used    = False
        hero.berserk_pending = False
        # Restore defence reduced by Patronus Defence Break
        _restore_patronus_def(hero)
    else:
        # Mid-tournament: natural berserk always clears after each fight.
        # Trinket berserk carries over only if charges remain.
        if getattr(hero, "berserk_natural", False) or getattr(hero, "berserk_turns", 0) <= 0:
            hero.berserk_active  = False
            hero.berserk_bonus   = 0
            hero.berserk_turns   = 0
            hero.berserk_pending = False
            hero.berserk_natural = False
            # berserk_used: leave True until check_berserk_trigger() naturally
            # resets it when HP recovers above 20% (handled in that function).

    # Optional: clear “one-fight only” flags here if you have them
    # hero.defense_break = False   # example if you store something like this

    # --- Psychic debuff cleanup (Flayed One — Psychic Shred) ---
    _clear_psychic_debuff(hero)

    # --- Psychic drown cleanup (Drowned One — Psychic Drown) ---
    _clear_psychic_drown(hero)

    # --- Flayed One debuff cleanup — adds penalty back so mid-fight stat gains are kept ---
    if hasattr(hero, "flayed_atk_penalty"):
        hero.min_atk += hero.flayed_atk_penalty
        hero.max_atk += hero.flayed_atk_penalty
        hero.defence += hero.flayed_def_penalty
        del hero.flayed_atk_penalty
        del hero.flayed_def_penalty
    if hasattr(hero, "flayed_charges_applied"):
        del hero.flayed_charges_applied

    # --- Blood Frenzy Charm — restore DEF and clear cooldown between rounds ---
    charm = hero.equipment.get("trinket") if hasattr(hero, "equipment") else None
    if charm and getattr(charm, "name", "") == "Blood Frenzy Charm":
        if getattr(charm, "charm_active", False):
            def_lost = getattr(charm, "charm_def_lost", 0)
            if def_lost > 0:
                hero.defence += def_lost
            charm.charm_active   = False
            charm.charm_def_lost = 0
        charm.charm_cd_left = 0  # cooldown resets between fights

    # --- Charged Jagged Rock — reset pool and charges between rounds ---
    # Enemy debuff naturally expires with the enemy; player ATK returns to base+base_atk
    rock = hero.equipment.get("trinket") if hasattr(hero, "equipment") else None
    if rock and getattr(rock, "name", "") == "Charged Jagged Rock":
        old_charges = getattr(hero, "cjr_charges", 0)
        hero.cjr_pool    = 0.0
        hero.cjr_charges = 0
        base_atk = getattr(rock, "base_atk", 0)
        base_min = getattr(hero, "cjr_base_min_atk", hero.min_atk)
        base_max = getattr(hero, "cjr_base_max_atk", hero.max_atk)
        hero.min_atk = base_min + base_atk
        hero.max_atk = base_max + base_atk
        if old_charges > 0:
            print(wrap("⚡ The stone's charge fades as you rest — ATK bonus reset."))

def blind_damage_multiplier(hero):
    """
    v0.6.15: Unified blind damage multiplier across all attack paths.
      blind_turns == 3 → turn 1 of blind, the SKIP turn (handled separately in
                         the turn loop; this returns 0.0 as a defensive value
                         in case something else asks).
      blind_turns == 2 → turn 2 of blind, attacks deal 50% damage.
      blind_turns <= 1 → no longer blind (or about to fade), full damage.
    """
    turns = getattr(hero, "blind_turns", 0)
    if turns >= 3:
        return 0.0
    if turns == 2:
        return 0.5
    return 1.0


def chimera_weakened_multiplier(hero):
    """
    v0.7.16: Chimera-exclusive follow-up to its shortened paralyze/blind.
    Chimera's turn-skippers were reduced from 2 hard-locked turns to 1 (the
    "Arena intervenes" consecutive-skip guard is disabled for this fight
    specifically, so 2 full skips back-to-back with no counterplay was
    getting players killed by stacked poison + missed heals-worth of
    damage, not skill). In place of the second hard skip, the player gets
    ONE turn where they can act but at half damage — still a real cost,
    but never a second turn with zero agency.

    Consumed on read: set chimera_weakened_turns = 1 when the skip turn
    resolves, this function eats it on the very next damage roll.
    """
    if getattr(hero, "chimera_weakened_turns", 0) > 0:
        hero.chimera_weakened_turns -= 1
        return 0.5
    return 1.0




# [Moved to shared.py] space, wrap


#Defencive Block Flavor text

def weak_defensive_block(attacker, defender):
    messages = [
        f"{attacker.name} powers through {defender.name}'s guard.",
        f"{defender.name} barely raises a defense in time.",
        f"{attacker.name}'s blow crashes into {defender.name}.",
        f"{defender.name} takes the brunt of the strike.",
        f"{attacker.name} overwhelms the guard.",
        f"{defender.name}'s defense falters under the hit.",
        f"{attacker.name} slips past the guard easily.",
        f"{defender.name} misjudges the timing and gets hit.",
        f"{attacker.name}'s strike lands solidly.",
        f"{defender.name} blocks too late to stop much."
    ]
    return wrap(random.choice(messages))

def solid_defensive_block(attacker, defender, reduced_amount):
    messages = [
        f"{defender.name} absorbs part of the blow.",
        f"{defender.name} braces and reduces the impact.",
        f"{attacker.name}'s strike is partially deflected.",
        f"{defender.name} blocks with practiced form.",
        f"{defender.name} steadies and holds the line.",
        f"{defender.name} turns aside some of the force.",
        f"{attacker.name} struggles to break through the guard.",
        f"{defender.name} meets the blow head-on.",
        f"{defender.name} blocks most of the attack.",
        f"{defender.name} absorbs the hit without faltering."
    ]
    return wrap(random.choice(messages) + f" ({reduced_amount} damage blocked)")

def strong_defensive_block(attacker, defender):
    messages = [
        f"{defender.name} deflects most of the strike with expert timing.",
        f"{defender.name} turns the blow aside at the last moment.",
        f"{attacker.name}'s attack is nearly shut down.",
        f"{defender.name} reads the attack and redirects it.",
        f"{defender.name} absorbs the hit with effortless control.",
        f"{attacker.name}'s blow glances off the guard.",
        f"{defender.name} smothers the attack before it lands.",
        f"{attacker.name} fails to find an opening.",
        f"{defender.name} dominates the exchange defensively.",
        f"{attacker.name}'s strike barely makes contact."
    ]
    return wrap(random.choice(messages))

def full_defensive_block(attacker, defender):
    messages = [
        f"{defender.name} completely shuts down the attack!",
        f"{defender.name} blocks flawlessly, taking no damage!",
        f"{attacker.name}'s strike is utterly nullified!",
        f"{defender.name} moves with perfect precision, unharmed.",
        f"{defender.name} reads the attack and denies it entirely!",
        f"{attacker.name} cannot break through {defender.name}'s defense!",
        f"{defender.name} stands unshaken as the attack fails!",
        f"{defender.name} negates the strike with absolute control!",
        f"{defender.name}'s defense is impenetrable!",
        f"{attacker.name}'s attack is rendered meaningless!"
    ]
    return wrap(random.choice(messages))






   






















def try_death_defier(hero, reason="", enemy=None):
    # Only triggers if you'd die right now
    if hero.hp > 0:
        return False

    if hero.death_defier and hero.death_defier_active and not hero.death_defier_used:
        hero.death_defier_used = True
        hero.death_defier_active = False
        # v0.6.21: per-fight flag for SCORING. death_defier_used has run-wide
        # semantics (it's only reset at the full-rest interlude), so once Death
        # Defier fires it stays True for the rest of the run — handing out the
        # +50 score bonus on every subsequent fight. This flag is reset at
        # battle_inner start and read by record_fight_score.
        hero.death_defier_used_this_fight = True

        # Survival HP scales with skill rank
        # River Spirit (rank 0 starter blessing) = rank 1 effect
        rank = _dd_effective_rank(hero)
        survive_pcts = {1: 0.0, 2: 0.10, 3: 0.20, 4: 0.30, 5: 0.40}
        pct = survive_pcts.get(rank, 0.0)
        survive_hp = max(1, int(hero.max_hp * pct)) if pct > 0 else 1
        hero.hp = survive_hp

        # v0.7.11: Clear all DoTs and status effects on survival.
        # Cheating death closes wounds and breaks all afflictions — River Spirit
        # and Death Defier follow identical rules.
        # --- DoTs ---
        hero.poison_active      = False
        hero.poison_turns       = 0
        hero.poison_dots        = []
        hero.burns              = []
        hero.fire_stacks        = 0
        hero.acid_stacks        = []
        hero.bleed_turns        = 0
        hero.warrior_bleed_dots = []
        # --- Acid defence loss (intentionally kept — clears at end of combat anyway) ---
        # --- Paralysis ---
        hero.turn_stop          = False
        hero.paralyze_turns     = 0
        # --- Blind ---
        hero.blind              = False
        hero.blind_turns        = 0
        # --- Psychic debuff ---
        if getattr(hero, "psychic_debuff_turns", 0) > 0:
            _clear_psychic_debuff(hero)
        # --- Psychic drown ---
        if getattr(hero, "drown_turns", 0) > 0:
            _clear_psychic_drown(hero)
        # --- Fatigue DEF loss ---
        if getattr(hero, "fatigue_def_loss", 0) > 0:
            hero.defence += hero.fatigue_def_loss
            hero.fatigue_def_loss = 0

        print()
        dd_name = "River Spirit" if _dd_display_as_river(hero) else "Death Defier"
        print(wrap(f"💀✨ {dd_name} surges — you refuse to die! (Survived at {survive_hp} HP)"))
        if reason:
            print(wrap(f"(Saved from: {reason})"))

        # ── v0.8.06  Rank 5 capstone: 25 % chance to gain +3 AP on revival ──
        if rank >= 5 and random.random() < 0.25:
            hero.ap = min(hero.max_ap, hero.ap + 3)
            print(wrap("⚡ Adrenaline surge! You come back with 3 extra AP!"))

        # Death's Apprentice mastery — death itself reaches through the apprentice's body
        # to mark the enemy. Deals 20% of hero's max HP as psychic damage (ignores defence).
        # Requires an enemy reference — DoT deaths without a specific source don't trigger.
        if enemy is not None and "death_apprentice" in getattr(hero, "titles", set()):
            if getattr(enemy, "hp", 0) > 0:
                rebound = max(1, int(hero.max_hp * 0.20))
                enemy.hp = max(0, enemy.hp - rebound)

                # Flavor dialogue — random variant per trigger, cold and mythological.
                # Death is not friendly, not cruel — death is a bookkeeper. You are an
                # interesting case, not a beloved student. The arena itself responds.
                dialogue_variants = [
                    (
                        "The arena floor trembles. From somewhere beneath the world, a voice arrives — "
                        "not loud, but PRESENT, the way cold is present:",
                        "\"This one is not yours to take.\"",
                        f"{enemy.display_name} staggers as the voice passes through them — something in their mind tears."
                    ),
                    (
                        "A pressure settles over the arena. The torches flicker low. When the voice comes, "
                        "it does not echo — echoes require space, and this voice fills all of it:",
                        "\"Mark this one. The ledger is not yet closed.\"",
                        f"{enemy.display_name} clutches their head as the words reach them — not heard, but KNOWN."
                    ),
                    (
                        "The ground shivers as if something vast has shifted, far below. The voice that follows "
                        "is patient, uninterested, exact:",
                        "\"Return. The accounting is incomplete.\"",
                        f"{enemy.display_name} reels — the voice has touched something in them that was never meant to be touched."
                    ),
                    (
                        "Dust rises from the stones without wind. The voice comes from no direction, from every "
                        "direction, ancient and bored:",
                        "\"Not yet. I am still watching.\"",
                        f"{enemy.display_name}'s eyes go wide — something has just LOOKED at them from very far away."
                    ),
                    (
                        "The arena groans like old stone under impossible weight. A voice older than language "
                        "speaks once, and once is enough:",
                        "\"Continue. I would see what you become.\"",
                        f"{enemy.display_name} falters — somewhere in the back of their skull, a name has just been written down."
                    ),
                ]
                setup, voice, reaction = random.choice(dialogue_variants)
                print()
                print(wrap(setup))
                print(wrap(voice))
                print(wrap(reaction))
                print(wrap(
                    f"🕯️ Death's Apprentice: {enemy.display_name} takes {rebound} psychic damage."
                ))

        show_health(hero)
        return True

    return False











# =============================
# AP INFLATION HELPER
# =============================

def get_ap_inflation(warrior) -> int:
    """
    Returns the current AP cost inflation from Psychic Drown stacks.
    Standard: each stack adds +1. Max 3 stacks = +3 inflation.
    Chimera version: fixed +2 inflation regardless of stack count.
    Returns 0 if no drown active.
    """
    if getattr(warrior, "drown_stacks", 0) <= 0:
        return 0
    chimera_inflation = getattr(warrior, "drown_chimera_inflation", 0)
    if chimera_inflation > 0:
        return chimera_inflation
    return getattr(warrior, "drown_stacks", 0)


def inflated_ap_cost(base_cost: int, warrior) -> int:
    """Returns base AP cost + current drown inflation."""
    return base_cost + get_ap_inflation(warrior)










# =============================
# WATERLOGGED STONE TRINKET
# =============================



# =============================
# WATERLOGGED STONE TRINKET
# =============================

def _stone_absorb_charge(warrior):
    """
    Called after any enemy special move fires.
    If Waterlogged Stone is equipped in trinket slot and not full, adds 1 charge.
    Uses a per-turn flag to prevent double-charging if called from multiple paths.
    """
    # Guard against double-charge on same turn
    if getattr(warrior, "_stone_charged_this_turn", False):
        return
    warrior._stone_charged_this_turn = True

    trinket = warrior.equipment.get("trinket") if hasattr(warrior, "equipment") else None
    if not trinket or trinket.name != "Waterlogged Stone":
        return
    if trinket.stone_charges < trinket.stone_max_charges:
        trinket.stone_charges += 1
        print(wrap(
            f"\U0001faa8 The Waterlogged Stone pulses — it absorbs the energy! "
            f"({trinket.stone_charges}/{trinket.stone_max_charges} charges)"
        ))
    else:
        print(wrap(
            f"\U0001faa8 The Waterlogged Stone is already full "
            f"({trinket.stone_charges}/{trinket.stone_max_charges}) — release charges to make room!"
        ))


def chimera_fury_add(enemy, warrior, rank_used):
    """
    Called whenever the player uses a ranked skill while fighting Young Chimera.
    Adds rank_used * 10 fury charge. At 100: sets fury_overloading flag and warns player.
    The actual surge fires at the START of Chimera's next turn (in the combat loop).
    """
    if enemy.name != "Young Chimera":
        return
    gain = rank_used * 10
    enemy.chimera_fury_charge = min(100, enemy.chimera_fury_charge + gain)
    bar_filled = int(enemy.chimera_fury_charge / 10)
    bar = "█" * bar_filled + "░" * (10 - bar_filled)
    print(wrap(
        f"⚡ Chimera Fury: [{bar}] {enemy.chimera_fury_charge}%  "
        f"(+{gain} from Rank {rank_used} skill)"
    ))
    if enemy.chimera_fury_charge >= 100 and not enemy.chimera_fury_overloading:
        enemy.chimera_fury_overloading = True
        print(wrap(
            f"\n🔴 THE YOUNG CHIMERA IS OVERLOADING! "
            f"It has absorbed your power — brace yourself!"
        ))


def patronus_smite_add(enemy, warrior, rank_used):
    """
    Called whenever the player uses a ranked skill while fighting Patronus.
    Adds rank_used * 10 smite charge. At 100: sets smite_overloading flag.
    The actual Smite fires at the START of Patronus's next turn (in combat loop).
    """
    if enemy.name != "Patronus":
        return
    gain = rank_used * 10
    enemy.smite_meter = min(100, enemy.smite_meter + gain)
    bar_filled = int(enemy.smite_meter / 10)
    bar = "█" * bar_filled + "░" * (10 - bar_filled)
    print(wrap(
        f"🔥 Patronus Smite: [{bar}] {enemy.smite_meter}%  "
        f"(+{gain} from Rank {rank_used} skill)"
    ))
    if enemy.smite_meter >= 100 and not enemy.smite_overloading:
        enemy.smite_overloading = True
        print(wrap(
            f"\n⚠️ PATRONUS'S EYES BLAZE WITH DIVINE FURY! "
            f"He is channeling Smite — brace yourself!"
        ))


def chimera_passive_heal(enemy, warrior):
    """
    v0.6.16: Fires at the START of every Chimera turn, unconditionally.
    Heals Chimera for 10% of its max HP on Warrior, 15% on Champion.
    Uses CHIMERA_PASSIVE_HEAL_PCT on Champion so it doesn't share the
    HEAL_PERCENTS_ENEMY rank table with Patronus.  — v0.7.11
    """
    if enemy.name != "Young Chimera":
        return
    import sys
    _main = sys.modules.get("__main__")
    _diff = getattr(_main, "DIFFICULTY", "warrior") if _main else "warrior"
    heal_pct    = CHIMERA_PASSIVE_HEAL_PCT if _diff == "champion" else 0.10
    heal_amount = max(1, int(enemy.max_hp * heal_pct))
    old_hp = enemy.hp
    enemy.hp = min(enemy.max_hp, enemy.hp + heal_amount)
    actual_heal = enemy.hp - old_hp
    if actual_heal > 0:
        print(wrap(
            f"🌿 The Chimera's body knits itself together! "
            f"+{actual_heal} HP ({enemy.hp}/{enemy.max_hp})"
        ))


def use_consumable_trinket(warrior, trinket):
    """
    Player action — crush a one-shot consumable trinket to trigger its effect.
    The trinket is removed from the equipment slot after use (consumed forever).
    Returns True if used, False if cancelled.

    Currently supports:
      - Trinket of Berserk: force-activates Berserk mode for 2 turns
    """
    if not trinket or not getattr(trinket, "consume_on_use", False):
        print("This trinket cannot be crushed.")
        return False

    # Confirm with player — this is permanent
    confirm = input(wrap(
        f"Crush the {trinket.name}? It will be destroyed permanently. (y/n): "
    )).strip().lower()
    if confirm != "y":
        print("Cancelled.")
        return False

    # --- Trinket of Berserk ---
    if trinket.name == "Trinket of Berserk":
        if getattr(warrior, "berserk_active", False):
            print(wrap("You're already in a berserk rage — crushing it now would be wasted."))
            return False
        turns = getattr(trinket, "berserk_turns", 2)
        turn_str = f"{turns} turn{'s' if turns > 1 else ''}"
        print(wrap(f"You crush the {trinket.name} in your fist. Shards bite your palm — "
                   "and the pain wakes something hungry behind your eyes."))
        print(f"🩸🔥 BERSERK MODE ACTIVATED! ({turn_str})")
        warrior.berserk_active = True
        warrior.berserk_bonus  = 6 + getattr(warrior, "max_rage", 0)
        # v0.7.08: berserk_turns now comes from trinket rarity (1-4 turns)
        warrior.berserk_turns  = getattr(trinket, "berserk_turns", 2)
        warrior.berserk_used   = True   # blocks the natural <=10% HP trigger this cycle
        warrior.berserk_used_this_fight = True   # v0.6.21: per-fight scoring flag
        warrior.berserk_pending = False
        # Consume the trinket — remove from slot, do NOT return to inventory
        warrior.equipment["trinket"] = None
        return True

    # Fallback for future consumables
    print(wrap(f"{trinket.name} has no defined crush effect."))
    return False


def use_waterlogged_stone(warrior):
    """
    Player action — release charges from Waterlogged Stone to restore AP.
    Player chooses how many charges to release (1 up to current count).
    Each charge restores 1 AP, capped at max_ap + 1.
    Costs the player's turn.
    """
    stone = warrior.equipment.get("trinket") if hasattr(warrior, "equipment") else None
    if not stone or stone.name != "Waterlogged Stone":
        print("No Waterlogged Stone equipped.")
        return False
    if stone.stone_charges <= 0:
        print(wrap("\U0001faa8 The Waterlogged Stone has no charges — wait for the enemy to use a special move."))
        return False

    print(f"\n\U0001faa8 Waterlogged Stone: {stone.stone_charges}/{stone.stone_max_charges} charges")
    print(f"   Current AP: {warrior.ap}/{warrior.max_ap}  (can overfill to {warrior.max_ap + 1})")
    print(f"   How many charges to release? (1-{stone.stone_charges}, or 0 to cancel)")

    raw = _real_input("> ").strip()
    if raw == "0" or raw == "":
        print("Cancelled.")
        return False
    try:
        amount = int(raw)
    except ValueError:
        print("Invalid input.")
        return False

    if amount < 1 or amount > stone.stone_charges:
        print(f"Enter a number between 1 and {stone.stone_charges}.")
        return False

    # Release charges — cap at max_ap + 1
    ap_cap     = warrior.max_ap + 1
    ap_gained  = min(amount, ap_cap - warrior.ap)
    if ap_gained <= 0:
        print(wrap("Your AP is already at maximum — release would be wasted. Wait until you spend some AP first."))
        return False

    warrior.ap        = min(warrior.ap + ap_gained, ap_cap)
    stone.stone_charges -= amount

    # Track bonus action
    is_bonus = not getattr(warrior, "bonus_action_used", False)
    if is_bonus:
        warrior.bonus_action_used = True

    print(wrap(
        f"\U0001faa8 You release {amount} charge(s) from the Waterlogged Stone — "
        f"+{ap_gained} AP restored! (AP: {warrior.ap}/{warrior.max_ap})"
    ))
    if amount > ap_gained:
        wasted = amount - ap_gained
        print(wrap(f"   ({wasted} charge(s) were absorbed by the overflow cap and wasted.)"))
    show_health(warrior)
    return "bonus" if is_bonus else True   # bonus = no turn cost


def use_blood_frenzy_charm(warrior, enemy):
    """
    Player action — activate Blood Frenzy Charm.
    Converts X% of current DEF into bonus ATK (min +1), immediately
    rolls an attack via player_basic_attack with the bonus, then DEF
    drops for 1 turn. DEF restores at the start of the player's next
    turn (tick_blood_frenzy_charm) or on combat end (reset_between_rounds).
    Costs the player's attack action (turn_spent = True).
    """
    from combat_attacks import player_basic_attack

    charm = warrior.equipment.get("trinket") if hasattr(warrior, "equipment") else None
    if not charm or charm.name != "Blood Frenzy Charm":
        print("No Blood Frenzy Charm equipped.")
        return False

    # Cooldown check
    cd_left = getattr(charm, "charm_cd_left", 0)
    if cd_left > 0:
        print(f"\n🩸 Blood Frenzy Charm is on cooldown ({cd_left} turn{'s' if cd_left != 1 else ''} remaining).")
        return False

    # Calculate DEF conversion
    convert_pct = getattr(charm, "def_convert_pct", 0.25)
    current_def = getattr(warrior, "defence", 0)
    def_lost    = max(1, int(current_def * convert_pct))  # min 1 DEF lost
    atk_bonus   = max(1, def_lost)                         # min +1 ATK guaranteed

    print(f"\n🩸 You grip the Blood Frenzy Charm — dark energy surges through you!")
    print(f"   DEF {current_def} → {current_def - def_lost}  (−{def_lost})")
    print(f"   ATK boosted by +{atk_bonus} for this strike!")

    # Apply DEF penalty
    warrior.defence -= def_lost
    charm.charm_def_lost = def_lost
    charm.charm_active   = True

    # Start cooldown
    charm.charm_cd_left = charm.charm_cooldown

    # Temporarily boost ATK for the attack
    warrior.min_atk += atk_bonus
    warrior.max_atk += atk_bonus

    # Immediate attack roll
    space()
    print("⚔️  You strike with frenzied power!")
    _atk = player_basic_attack(warrior, enemy)

    # Remove the ATK bonus after the attack
    warrior.min_atk -= atk_bonus
    warrior.max_atk -= atk_bonus

    # Log the attack
    if _atk:
        log_attack(warrior.name, enemy.display_name, _atk["roll"], _atk["actual"], _atk["blocked"],
                   bonus_parts=_atk.get("bonus_parts"), effect_tag=_atk.get("elem_tag", ""),
                   is_player=True, is_special=False)

    log(f"  [TRINKET] Blood Frenzy Charm — +{atk_bonus} ATK, −{def_lost} DEF (1 turn)")
    show_health(warrior)
    return True


def tick_blood_frenzy_charm(warrior):
    """
    Called at the start of the player's turn.
    If the charm DEF debuff is active, restore the lost DEF and clear the flag.
    Also tick the cooldown down by 1.
    """
    charm = warrior.equipment.get("trinket") if hasattr(warrior, "equipment") else None
    if not charm or charm.name != "Blood Frenzy Charm":
        return

    # Restore DEF if the debuff is active
    if getattr(charm, "charm_active", False):
        def_lost = getattr(charm, "charm_def_lost", 0)
        if def_lost > 0:
            warrior.defence += def_lost
            print(f"🩸 Blood Frenzy fades — DEF restored to {warrior.defence}.")
        charm.charm_active   = False
        charm.charm_def_lost = 0

    # Tick cooldown
    if getattr(charm, "charm_cd_left", 0) > 0:
        charm.charm_cd_left -= 1



# =============================
# HERO MOVES
# =============================

def _dd_display_as_river(hero):
    """
    Returns True only when the skill should still be presented as 'River Spirit'.
    This is the rank-0 starter blessing state — once the player invests any SP
    into Death Defier, the name flips to 'Death Defier' even though
    death_defier_river stays True (it persists as the permanent 0-AP / -1 SP
    discount earned from the river path).
    """
    return (getattr(hero, "death_defier_river", False)
            and hero.skill_ranks.get("death_defier", 0) == 0)


def _dd_effective_rank(hero):
    """
    Return the rank used for survive-HP and other rank-scaled effects.
    River Spirit at rank 0 behaves as rank 1 (the starter blessing).
    Once the player invests SP, actual rank takes over.
    """
    rank = hero.skill_ranks.get("death_defier", 0)
    if rank == 0 and getattr(hero, "death_defier_river", False):
        return 1
    return rank


def _dd_ap_cost(hero):
    """
    Single source of truth for Death Defier AP cost.
    v0.8.06: base cost = rank + 1 (2/3/4/5/6 for ranks 1-5).
    River Spirit path: -1 AP at every rank (river's gift carries forward).
    Death's Apprentice mastery: additional -1 AP. Discounts stack, floor at 0.
    """
    rank = hero.skill_ranks.get("death_defier", 1)
    cost = min(rank, 5) + 1  # R1=2, R2=3, R3=4, R4=5, R5=6

    if getattr(hero, "death_defier_river", False):
        cost -= 1
    if "death_apprentice" in getattr(hero, "titles", set()):
        cost -= 1

    # Floor: river path can reach 0 AP (the river's gift). Non-river players
    # always pay at least 1 AP — Death's Apprentice discount alone can't make
    # Death Defier free. Free casts are the unique reward of the river path.
    min_cost = 0 if getattr(hero, "death_defier_river", False) else 1
    return max(min_cost, cost)


def activate_death_defier(hero):
    """
    Uses the hero's turn to activate Death Defier.
    AP cost by rank: 2/3/4/5/6 (ranks 1-5, i.e. rank + 1).
    River Spirit path: -1 AP at every rank.
    Death's Apprentice mastery: additional -1 AP.
    Floor: 0 AP only with River Spirit (non-river players always pay >=1 AP).
    Resulting tables:
      Normal:        1 / 1 / 2 / 3 / 4
      River:         0 / 0 / 1 / 2 / 3
      Normal + DA:   1 / 1 / 1 / 2 / 3
      River + DA:    0 / 0 / 0 / 1 / 2
    Does no damage on activation, just sets the passive that triggers on lethal damage.
    """
    dd_name = "River Spirit" if _dd_display_as_river(hero) else "Death Defier"

    if hero.death_defier_used:
        print(f"You've already used {dd_name} this tournament.")
        return False

    if hero.death_defier_active:
        print(f"{dd_name} is already active.")
        return False

    if not hero.death_defier:
        print("You don't have that ability.")
        return False

    # AP cost — uses shared helper so skill menu display and activation always match.
    cost = _dd_ap_cost(hero)

    if hero.ap < cost:
        print(f"Not enough AP. {dd_name} costs {cost} AP.")
        return False

    hero.ap -= cost
    hero.death_defier_active = True

    # Show survival HP so player knows what they're getting
    rank = _dd_effective_rank(hero)
    survive_pcts = {1: 0.0, 2: 0.10, 3: 0.20, 4: 0.30, 5: 0.40}
    pct = survive_pcts.get(rank, 0.0)
    survive_hp = max(1, int(hero.max_hp * pct)) if pct > 0 else 1

    print()

    if _dd_display_as_river(hero):
        # River Spirit — rank-0 starter blessing flavour
        print(wrap(
            "You close your eyes and reach out into the cold depths. "
            "The river remembers you. "
            "You feel its current wrap around your heartbeat and hold it steady — "
            "your life force is now tied to its flow."
        ))
    elif "crushed_essence" in getattr(hero, "story_flags", set()):
        # Good path — mysterious figure, deity of life
        print(wrap(
            "You bow your head and say a silent prayer to your deity of life. "
            "Something ancient and warm stirs at the edge of your awareness. "
            "You feel it settle around you like armour. "
            "Death will not come so easily today."
        ))
    elif "returned_essence" in getattr(hero, "story_flags", set()):
        # Evil path — Beast Gods
        print(wrap(
            "You begin to chant under your breath, drawing on the power of the Beast Gods. "
            "Their investment in you pulses through your bones like a current. "
            "You are worth more alive. "
            "You will not die so easily today."
        ))
    else:
        # Neutral — pre-moral choice or no path taken
        print(wrap(
            "You plant your feet and refuse. "
            "Whatever comes at you — you will not fall."
        ))

    print(wrap(f"({dd_name} active — survive at {survive_hp} HP. AP remaining: {hero.ap})"))
    return True


# combat_skills.py
# Player combat abilities: heal, war cry, power strike, iron guard,
# defence break, assassin's strike, imbue arrow, ice bolt, frost bolt, frost ring.
# Split from combat.py during v0.8 modular refactor.

import random
import math

from shared import (
    WIDTH, wrap, space, clear_screen, continue_text, show_health,
    WHITE, RED, GREEN, YELLOW, RESET,
    DEFENCE_BREAK_STATS, SPECIAL_MOVE_NAMES,
)
from combat_log import log, log_attack, log_magic
from equipment import get_main_hand_only_atk, get_off_hand_only_atk
from ui import berserk_meter
from hero import SKILL_DEFS, compute_adrenaline_bonus, check_berserk_trigger
from monsters import (
    _tick_arcane_dot, _clear_arcane_dot, ELEMENTAL_TYPES,
    tick_disease, clear_disease,
    trigger_pressure_feedback,
)

from combat_core import (
    get_ap_inflation, inflated_ap_cost,
    get_damage_bonuses, bonus_parts_to_text,
    blind_damage_multiplier, chimera_weakened_multiplier,
    clear_all_status_effects, clear_rot,
    deactivate_berserk,
    collect_dot_ticks, reset_between_rounds,
    DMG_EMOJI, fmt_part, dot_math_breakdown,
    check_jack_of_all_trades, check_true_jack_of_all_trades,
)
from combat_attacks import warrior_skill_base_roll, _fire_weapon_native_procs
import combat_core  # for combat_core.DEBUG etc.


def heal_ap_cost(rank: int, warrior=None) -> int:
    # v0.8.06: AP = rank (1/2/3/4/5) + drown inflation
    base = max(1, min(rank, 5))
    return base + (get_ap_inflation(warrior) if warrior else 0)
HEAL_PERCENTS = {
    1: 0.10,
    2: 0.20,
    3: 0.30,
    4: 0.40,
    5: 0.50,
}

def choose_heal_rank_smart(hero, learned_rank: int):
    learned_rank = min(learned_rank, 5)

    affordable = [
        r for r in range(1, learned_rank + 1)
        if hero.ap >= heal_ap_cost(r, hero)
    ]

    if not affordable:
        print("You don't have enough AP for First Aid.")
        return None

    if len(affordable) == 1:
        return affordable[0]

    while True:
        print("\n🩹 Choose First Aid rank:")
        print(f"🔵 AP: {hero.ap}")
        print("0) Back")

        for r in range(learned_rank, 0, -1):
            cost = heal_ap_cost(r, hero)
            label = f"Rank {r} ({int(HEAL_PERCENTS[r]*100)}%, Cost {cost} AP)"
            if hero.ap >= cost:
                print(f"  {r}) {label}")
            else:
                print(f"  {r}) {label} [NOT ENOUGH AP]")

        pick = input("> ").strip()
        if pick == "0":
            return None
        if pick.isdigit():
            r = int(pick)
            if 1 <= r <= learned_rank and hero.ap >= heal_ap_cost(r, hero):
                return r
        print("Invalid choice.")

def heal(hero, chosen_rank=None, mode="rest"):
    learned = hero.skill_ranks.get("heal", 0)

    if learned <= 0:
        print("You haven't learned First Aid.")
        return False

    if hero.hp >= hero.max_hp:
        print("You're already at full health.")
        if mode != "combat":
            continue_text()
        return False

    learned = min(learned, 5)

    # Choose rank
    if chosen_rank is None:
        if mode == "combat":
            affordable = [r for r in range(1, learned + 1) if hero.ap >= heal_ap_cost(r, hero)]
            if not affordable:
                print("You don't have enough AP for First Aid.")
                return False

            chosen_rank = max(affordable)
            cost = heal_ap_cost(chosen_rank, hero)

            if cost == 3:
                pct = int(HEAL_PERCENTS[chosen_rank] * 100)
                ans = input(
                    f"\n🩹 First Aid will use Rank {chosen_rank} ({pct}%) for {cost} AP. Use it? (y/n): "
                ).strip().lower()
                if ans != "y":
                    print("You hold off for now.")
                    return False
        else:
            chosen_rank = choose_heal_rank_smart(hero, learned)
            if chosen_rank is None:
                return False

    # Sanitize chosen rank
    chosen_rank = max(1, min(int(chosen_rank), learned))

    # Spend AP
    ap_cost = heal_ap_cost(chosen_rank, hero)
    if hero.ap < ap_cost:
        print("Not enough AP!")
        return False
    hero.ap -= ap_cost
    # TODO: trigger_pressure_feedback(hero, enemy) — enemy not in scope here yet

    # --- Status curing by rank ---
    cured = []

    # Rank 2+: cure Blind and Poison
    if chosen_rank >= 2:
        if getattr(hero, "blind_turns", 0) > 0:
            hero.blind_turns = 0
            hero.blind_long = False
            cured.append("Blind")
        if getattr(hero, "poison_active", False):
            hero.poison_active = False
            hero.poison_turns = 0
            hero.poison_amount = 0
            cured.append("Poison")

    # Rank 4+: also cure Paralyze, Burn, and Rot
    # Rot is cleared BEFORE the heal — but the heal is reduced by the percentage
    # of max HP that was lost to rot (nastier the rot, smaller the recovery).
    heal_penalty = 0.0
    if chosen_rank >= 4:
        if getattr(hero, "paralyzed", False):
            hero.paralyzed = False
            hero.paralyze_turns = 0
            cured.append("Paralyze")
        if getattr(hero, "burns", None):
            hero.burns = []
            hero.fire_stacks = 0
            cured.append("Burn")
        if getattr(hero, "rot_max_hp_loss", 0) > 0:
            rot_loss    = hero.rot_max_hp_loss
            rot_base    = getattr(hero, "rot_base_max_hp", hero.max_hp + rot_loss)
            heal_penalty = rot_loss / rot_base  # e.g. 0.40 if 40% max HP was rotted
            clear_rot(hero, restore_hp=False, source="first_aid")
            cured.append("Rot")
        if getattr(hero, "disease_stacks", 0) > 0:
            clear_disease(hero, restore_stats=True)
            cured.append("Disease")

    # Apply heal (no overheal) — reduced if rot was cured this turn
    percent     = HEAL_PERCENTS[chosen_rank]
    eff_percent = percent * (1.0 - heal_penalty)
    heal_amount = math.ceil(hero.max_hp * eff_percent)

    before = hero.hp
    hero.hp = min(hero.max_hp, hero.hp + heal_amount)
    actual = hero.hp - before

    print()
    if heal_penalty > 0:
        print(wrap(
            f"🩹 You fight through the rot to patch yourself up. "
            f"The corruption sapped your recovery — you heal {actual} HP "
            f"({int(eff_percent * 100)}% effective, reduced from {int(percent * 100)}% "
            f"by {int(heal_penalty * 100)}% rot penalty)."
        ))
    else:
        print(wrap(
            f"🩹 You apply first aid, tending to your wounds. "
            f"You recover {actual} HP "
            f"({int(percent * 100)}%, Rank {chosen_rank})."
        ))

    # Rank 5: also cure all status affects

    if chosen_rank >= 5:
        clear_all_status_effects(hero)
        cured.append("all statuses")
    if cured:
        print(wrap(f"✨ First Aid cures: {', '.join(cured)}!"))

    # ── v0.8.06  Rank 5 capstone: 25 % chance to also restore 50 % AP ──
    if chosen_rank >= 5 and random.random() < 0.25:
        ap_heal = max(1, int(hero.max_ap * 0.50))
        hero.ap = min(hero.max_ap, hero.ap + ap_heal)
        print(wrap(f"💙 Second wind! First Aid restores {ap_heal} AP!"))

    print(f"🔵 AP remaining: {hero.ap}/{hero.max_ap}")
    show_health(hero)

    return True

def war_cry_ap_cost(rank: int, warrior=None) -> int:
    # v0.8.06: AP = rank (1/2/3/4/5) + drown inflation
    base = max(1, min(rank, 5))
    return base + (get_ap_inflation(warrior) if warrior else 0)


WAR_CRY_PERCENTS = {
    1: 0.10,   # 10% ATK bonus, min +1
    2: 0.15,   # 15% ATK bonus, min +1
    3: 0.20,   # 20% ATK bonus, min +1
    4: 0.25,   # 25% ATK bonus, min +1
    5: 0.35,   # 35% ATK bonus, min +1
}
WAR_CRY_TURNS = {
    1: 3,
    2: 3,
    3: 3,
    4: 4,
    5: 3,
}

def war_cry(hero, enemy, chosen_rank=None):
    learned = hero.skill_ranks.get("war_cry", 0)
    if learned <= 0:
        print("You haven't learned War Cry.")
        return False

    learned = min(learned, 5)

    # v0.8.03: rank picker — allows downcasting like Power Strike / First Aid
    if chosen_rank is None:
        affordable = [r for r in range(1, learned + 1) if hero.ap >= war_cry_ap_cost(r, hero)]
        if not affordable:
            print("You don't have enough AP for War Cry.")
            return False

        if len(affordable) == 1:
            chosen_rank = affordable[0]
        else:
            while True:
                print("\n🗣️ Choose War Cry rank:")
                print(f"🔵 AP: {hero.ap}")
                print("0) Back")
                for r in range(learned, 0, -1):
                    cost = war_cry_ap_cost(r, hero)
                    pct = WAR_CRY_PERCENTS[r]
                    turns = WAR_CRY_TURNS[r]
                    label = f"Rank {r} ({int(pct*100)}% ATK buff, {turns} turns, Cost {cost} AP)"
                    if hero.ap >= cost:
                        print(f"  {r}) {label}")
                    else:
                        print(f"  {r}) {label} [NOT ENOUGH AP]")
                pick = input("> ").strip()
                if pick == "0":
                    return False
                if pick.isdigit():
                    r = int(pick)
                    if 1 <= r <= learned and hero.ap >= war_cry_ap_cost(r, hero):
                        chosen_rank = r
                        break
                print("Invalid choice.")
    else:
        chosen_rank = max(1, min(int(chosen_rank), learned))

    cost = war_cry_ap_cost(chosen_rank, hero)
    if hero.ap < cost:
        print("Not enough AP!")
        return False

    pct   = WAR_CRY_PERCENTS[chosen_rank]
    turns = WAR_CRY_TURNS[chosen_rank]
    _, main_hand_max_atk = get_main_hand_only_atk(hero)  # Session 19: don't compound with Dual Wielder
    bonus = max(1, math.ceil(main_hand_max_atk * pct))

    hero.ap -= cost
    trigger_pressure_feedback(hero, enemy)

    # v0.7.x: War Cry no longer just buffs with no damage — it lands a real
    # strike now too. Base roll includes the off-hand when dual-wielding
    # (warrior_skill_base_roll), and — same as a normal attack or Power
    # Strike — picks up adrenaline/Berserk/equipment/an already-running
    # War Cry buff as a flat hit_bonus BEFORE this cast overwrites that
    # buff below, so a recast still benefits from the old buff one last time.
    base_roll = warrior_skill_base_roll(hero)
    hit_bonus, hit_parts = get_damage_bonuses(hero, "basic attack")
    hit_parts_txt = bonus_parts_to_text(hit_parts)
    roll_total = base_roll + hit_bonus
    # Rank% applies only to the weapon roll, not to adrenaline/Berserk/etc —
    # same split Power Strike uses between its "hit" and "scaling" portions.
    strike_bonus = max(1, math.ceil(base_roll * pct))
    total_raw = roll_total + strike_bonus

    raw_for_defence = total_raw
    if getattr(hero, "blind_turns", 0) > 0:
        mult = blind_damage_multiplier(hero)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"👁️ Blinded! War Cry hits at {int(mult * 100)}% power.")
    if getattr(hero, "chimera_weakened_turns", 0) > 0:
        mult = chimera_weakened_multiplier(hero)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"😮‍💨 Still shaking it off! War Cry hits at {int(mult * 100)}% power.")

    final = enemy.apply_defence(raw_for_defence, attacker=hero)
    enemy.hp = max(0, enemy.hp - final)
    blocked = raw_for_defence - final

    # Re-cast friendly: overwrite bonus & reset duration
    hero.war_cry_bonus = bonus
    hero.war_cry_turns = turns
    hero.war_cry_skip_first_tick = True

    print()
    parts = [f"Roll {base_roll}"] + hit_parts_txt + [f"War Cry Strike {strike_bonus}"]
    line = (f"🗣️ You unleash a WAR CRY and strike {enemy.display_name} for {final} damage! ("
            + " + ".join(parts) + ")")
    if blocked > 0:
        line += f"  [Blocked {blocked}]"
    print(wrap(line))
    print(wrap(
        f"(Rank {chosen_rank}, Cost {cost} AP) "
        f"Your attacks surge with power: +{bonus} to attack rolls for {turns} turns. "
        f"({int(pct * 100)}% of ATK)"
    ))
    print(f"🔵 AP remaining: {hero.ap}/{hero.max_ap}")

    log_attack(hero.name, enemy.display_name, total_raw, final, blocked,
               effect_tag=f"[War Cry Rank {chosen_rank}]",
               is_player=True, is_special=True)

    # ── v0.8.06  Rank 5 capstone: 25 % chance of an extra turn ──
    if chosen_rank >= 5 and random.random() < 0.25:
        hero.war_cry_extra_turn = True
        print(wrap("⚡ BATTLE FURY! Your war cry echoes — you seize the initiative and act again!"))

    return True



def _power_strike_dual_wield_active(warrior) -> bool:
    """
    True exactly when Power Strike's AP surcharge applies — the identical
    condition under which warrior_skill_base_roll() actually sums BOTH
    weapons instead of main-hand only (see that function for the full
    reasoning). Kept as its own cheap check so power_strike_ap_cost can
    test it before any combat math runs.
    """
    main = warrior.equipment.get("main_hand")
    off  = warrior.equipment.get("off_hand")

    def _is_weapon(item):
        return item is not None and getattr(item, "slot", None) == "weapon"

    dw_rank = warrior.skill_ranks.get("dual_wielder", 0)
    return _is_weapon(main) and _is_weapon(off) and dw_rank > 0


def power_strike_ap_cost(rank: int, warrior=None) -> int:
    # v0.8.06: AP = rank (1/2/3/4/5) + drown inflation + dual-wield surcharge
    base = max(1, min(rank, 5))
    # v0.7.19: Nathan's call. Power Strike's base_roll sums BOTH weapons
    # when dual-wielding (warrior_skill_base_roll) — and unlike War Cry
    # (its buff is main-hand only, "don't compound with Dual Wielder") or
    # Defence Break (its % reduction is a fixed per-rank table untouched
    # by dual-wield), Power Strike's ENTIRE output — hit and scaling both —
    # rides that inflated roll with nothing held back. So dual-wielders pay
    # a 50%-rounded-up AP surcharge here, gated on the exact condition that
    # actually causes the inflation (two weapons + Dual Wielder rank 1+) —
    # a dual-wield setup that hasn't trained the skill gets no bonus roll,
    # so it pays no surcharge either.
    if warrior is not None and _power_strike_dual_wield_active(warrior):
        base = math.ceil(base * 1.5)
    return base + (get_ap_inflation(warrior) if warrior else 0)


def power_strike_scaled_base(base_roll, rank):
    """
    Returns the Power Strike 'impact' amount based on the base_roll and rank.
    v0.8.06: percentage-based scaling — R1=50%, R2=60%, R3=70%, R4=80%, R5=90%.
    Ensures impact is always at least 1.
    """
    rank = int(rank)
    # 50% at R1, +10% per rank
    pct = 0.50 + 0.10 * (min(rank, 5) - 1)
    scaled = int(base_roll * pct)
    return max(1, scaled)



def choose_power_strike_rank_smart(warrior, learned_rank: int):
    '''Chose power rank level to use if insufficient AP notify player'''
    learned_rank = min(learned_rank, 5)

    affordable = [r for r in range(1, learned_rank + 1) if warrior.ap >= power_strike_ap_cost(r, warrior)]
    if not affordable:
        print("You don't have enough AP!")
        return None

    

    # Only one usable option → no prompt
    if len(affordable) == 1:
        return affordable[0]
    
    while True:
        print("\n💥 Choose Power Strike rank:")
        print(f"🔵 AP: {warrior.ap}")
        print("0) Back")
        # Show all ranks that can be afforded
        for r in range(learned_rank, 0, -1):
            cost = power_strike_ap_cost(r, warrior)
            if warrior.ap >= cost:
                print(f"  {r}) Rank {r} (Cost {cost} AP)")
            else:
                print(f"  {r}) Rank {r} (Cost {cost} AP, [NOT ENOUGH AP])")
        pick = input("> ").strip()
        if pick == "0":
            return None
        if not pick.isdigit():
            print("Please enter a number")
            continue
        chosen = int(pick)
        if chosen < 1 or chosen > learned_rank:
            print("Invalid rank.")
            continue

        cost = power_strike_ap_cost(chosen, warrior)
        if warrior.ap < cost:
            print("Not enough AP for that rank.")
            continue
        return chosen

def get_power_strike_bonus(warrior):
    """
    Returns the flat bonus Power Strike is allowed to use.
    """
    if getattr(warrior, "berserk_active", False):
        # Berserk active → cap bonus
        return 3  # fixed adrenaline-style bonus
    return getattr(warrior, "current_bonus_damage", 0)



   
   

# ============================================================
# POWER STRIKE (split HIT vs SCALING, both via the same policy)
# ============================================================

def power_strike(warrior, enemy, chosen_rank=None):
    learned = warrior.skill_ranks.get("power_strike", 0)
    if learned <= 0:
        print("You haven't learned Power Strike.")
        return False

    max_rank = min(learned, 5)

    # Choose rank (keep your existing behavior)
    if chosen_rank is not None:
        chosen_rank = max(1, min(int(chosen_rank), max_rank))
    else:
        chosen_rank = choose_power_strike_rank_smart(warrior, learned)
        if chosen_rank is None:
            return False
        chosen_rank = max(1, min(int(chosen_rank), max_rank))

    ap_cost = power_strike_ap_cost(chosen_rank, warrior)
    if warrior.ap < ap_cost:
        print("Not enough AP!")
        return False
    warrior.ap -= ap_cost
    trigger_pressure_feedback(warrior, enemy)

    base_roll = warrior_skill_base_roll(warrior)  # v0.7.x: includes off-hand when dual-wielding

    # --------------------------
    # A) HIT portion (Berserk applies here)
    # --------------------------
    hit_bonus, hit_parts = get_damage_bonuses(warrior, "power_strike_hit", ps_rank=chosen_rank)
    hit_parts_txt = bonus_parts_to_text(hit_parts)

    # Keep current_bonus_damage consistent for anything else that reads it:
    # (we keep it meaning "adrenaline shown on HUD", not the capped PS value)
    warrior.current_bonus_damage = hit_parts.get("adrenaline", 0)

    roll_total = base_roll + hit_bonus  # <-- berserk affects the hit

    # --------------------------
    # B) SCALING base (Berserk does NOT apply here; adrenaline controlled here)
    # --------------------------
    scale_bonus, _scale_parts = get_damage_bonuses(warrior, "power_strike_scaling", ps_rank=chosen_rank)
    impact_base = base_roll + scale_bonus  # <-- no berserk here

    impact = power_strike_scaled_base(impact_base, chosen_rank)

    total_raw = roll_total + impact

    # --------------------------
    # BLINDNESS scaling — unified via blind_damage_multiplier()
    # v0.6.15: was using inline 0.5/0.75 table; now uses the helper so basic
    # attack and Power Strike share the same blind math (50% at blind_turns=2,
    # full at blind_turns<=1, 0 at blind_turns=3 which is the skip turn).
    # --------------------------
    raw_for_defence = total_raw
    if getattr(warrior, "blind_turns", 0) > 0:
        mult = blind_damage_multiplier(warrior)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"👁️ Blinded! Power Strike hits at {int(mult * 100)}% power.")
    if getattr(warrior, "chimera_weakened_turns", 0) > 0:
        mult = chimera_weakened_multiplier(warrior)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"😮‍💨 Still shaking it off! Power Strike hits at {int(mult * 100)}% power.")

    final = enemy.apply_defence(raw_for_defence, attacker=warrior)
    enemy.hp = max(0, enemy.hp - final)

    # Exposed bonus: +1 true damage if enemy DEF is at -1
    if getattr(enemy, "psychic_exposed", False) and final > 0:
        enemy.hp = max(0, enemy.hp - 1)
        final += 1

    blocked = raw_for_defence - final

    # --------------------------
    # One-line breakdown
    # --------------------------
    print(f"\nPOWER STRIKE! (Rank {chosen_rank}, Cost {ap_cost} AP)")

    parts = [f"Roll {base_roll}"] + hit_parts_txt + [f"Power Strike {impact}"]
    if raw_for_defence != total_raw:
        mult = blind_damage_multiplier(warrior)
        pct = int(mult * 100)
        parts.append(f"→ Blinded ({pct}% power) → {raw_for_defence}")

    # this is where damage is calculated
    line = f"You smash {enemy.display_name} for {final} damage! (" + " + ".join(parts) + ")"
    if blocked > 0:
        line += f"  [Blocked {blocked}]"
    print(wrap(line))

    # --------------------------
    # Berserk timing rules
    # v0.8.10: Natural berserk lasts the whole fight — no tick-down.
    #          Trinket berserk still counts down per hit.
    # --------------------------
    if getattr(warrior, "berserk_active", False) and not getattr(warrior, "berserk_natural", False):
        if enemy.hp <= 0:
            warrior.berserk_turns += 1
            print("The kill feeds your frenzy! Berserk extended by 1 turn!")

        warrior.berserk_turns -= 1
        if warrior.berserk_turns <= 0:
            deactivate_berserk(warrior)
            print("Your berserk fury subsides...")

    if combat_core.DEBUG:
        print(
            f"[DEBUG] base_roll={base_roll}, hit_bonus={hit_bonus}, roll_total={roll_total}, "
            f"scale_bonus={scale_bonus}, impact_base={impact_base}, impact={impact}, "
            f"total_raw={total_raw}, raw_for_defence={raw_for_defence}, final={final}"
        )

    # Log to combat log as a special attack
    log_attack(warrior.name, enemy.display_name, total_raw, final, blocked,
               effect_tag=f"[Power Strike Rank {chosen_rank}]",
               is_player=True, is_special=True)

    # ── v0.8.06  Rank 5 capstone: 25 % chance of a free double strike ──
    if chosen_rank >= 5 and enemy.hp > 0 and random.random() < 0.25:
        ds_impact = power_strike_scaled_base(impact_base, chosen_rank)
        ds_total  = roll_total + ds_impact
        ds_raw    = ds_total
        if getattr(warrior, "blind_turns", 0) > 0:
            ds_raw = max(1, int(ds_raw * blind_damage_multiplier(warrior)))
        if getattr(warrior, "chimera_weakened_turns", 0) > 0:
            ds_raw = max(1, int(ds_raw * chimera_weakened_multiplier(warrior)))
        ds_final = enemy.apply_defence(ds_raw, attacker=warrior)
        enemy.hp = max(0, enemy.hp - ds_final)
        print(f"\n⚔️ DOUBLE STRIKE! You follow up for {ds_final} bonus damage!")
        log_attack(warrior.name, enemy.display_name, ds_total, ds_final,
                   ds_raw - ds_final,
                   effect_tag="[Power Strike Double Strike]",
                   is_player=True, is_special=True)

    return True


# ===============================
# IRON GUARD (ranked defensive stance — replaces old simple Defend)
# ===============================
# Physical damage only; DEF-ignoring specials bypass it entirely.
# R5 capstone "Impenetrable": first turn = 0 physical damage,
# remaining 3 turns = 50% reduction.

IRON_GUARD_REDUCTION = {
    1: 0.25,   # 25% physical damage reduction
    2: 0.30,   # 30%
    3: 0.35,   # 35%
    4: 0.40,   # 40%
    5: 0.50,   # 50% (+ Impenetrable on first turn)
}

IRON_GUARD_TURNS = {
    1: 2,
    2: 2,
    3: 3,
    4: 3,
    5: 4,   # 1 turn Impenetrable + 3 turns 50%
}


def iron_guard_ap_cost(rank: int, warrior=None) -> int:
    """AP cost = rank (1/2/3/4/5) + drown inflation."""
    base = max(1, min(rank, 5))
    return base + (get_ap_inflation(warrior) if warrior else 0)


def tick_iron_guard(hero):
    """Tick down Iron Guard buff at end of player turn."""
    if getattr(hero, "iron_guard_turns", 0) > 0:

        # Don't tick on the same turn it was applied (like War Cry)
        if getattr(hero, "iron_guard_skip_first_tick", False):
            hero.iron_guard_skip_first_tick = False
            return

        # If Impenetrable was active this turn, clear it and start
        # normal percentage reduction for the remaining turns
        if getattr(hero, "iron_guard_impenetrable", False):
            hero.iron_guard_impenetrable = False
            print("🛡️ Your Impenetrable Guard fades — Iron Guard continues.")

        hero.iron_guard_turns -= 1
        if hero.iron_guard_turns == 0:
            hero.iron_guard_pct = 0.0
            hero.iron_guard_impenetrable = False
            print("🛡️ Your Iron Guard stance fades.")


def iron_guard(hero, enemy, chosen_rank=None):
    """
    Iron Guard — ranked defensive stance.
    Applies a percentage-based physical damage reduction buff for
    multiple turns. R5 grants 1 turn of Impenetrable (0 physical
    damage) followed by 3 turns of 50% reduction.
    """
    learned = hero.skill_ranks.get("iron_guard", 0)
    if learned <= 0:
        print("You haven't learned Iron Guard.")
        return False

    learned = min(learned, 5)

    # Rank picker — allows downcasting like War Cry / Power Strike
    if chosen_rank is None:
        affordable = [r for r in range(1, learned + 1)
                      if hero.ap >= iron_guard_ap_cost(r, hero)]
        if not affordable:
            print("You don't have enough AP for Iron Guard.")
            return False

        if len(affordable) == 1:
            chosen_rank = affordable[0]
        else:
            while True:
                print("\n🛡️ Choose Iron Guard rank:")
                print(f"🔵 AP: {hero.ap}")
                print("0) Back")
                for r in range(learned, 0, -1):
                    cost = iron_guard_ap_cost(r, hero)
                    pct  = IRON_GUARD_REDUCTION[r]
                    turns = IRON_GUARD_TURNS[r]
                    if r == 5:
                        label = (f"Rank {r} (Impenetrable 1T + {int(pct*100)}% "
                                 f"for {turns - 1}T, Cost {cost} AP)")
                    else:
                        label = (f"Rank {r} ({int(pct*100)}% physical reduction, "
                                 f"{turns} turns, Cost {cost} AP)")
                    if hero.ap >= cost:
                        print(f"  {r}) {label}")
                    else:
                        print(f"  {r}) {label} [NOT ENOUGH AP]")
                pick = input("> ").strip()
                if pick == "0":
                    return False
                if pick.isdigit():
                    r = int(pick)
                    if 1 <= r <= learned and hero.ap >= iron_guard_ap_cost(r, hero):
                        chosen_rank = r
                        break
                print("Invalid choice.")
    else:
        chosen_rank = max(1, min(int(chosen_rank), learned))

    cost = iron_guard_ap_cost(chosen_rank, hero)
    if hero.ap < cost:
        print("Not enough AP!")
        return False

    pct   = IRON_GUARD_REDUCTION[chosen_rank]
    turns = IRON_GUARD_TURNS[chosen_rank]

    # Spend AP
    hero.ap -= cost

    # Apply buff (re-cast overwrites previous)
    hero.iron_guard_pct   = pct
    hero.iron_guard_turns = turns
    hero.iron_guard_skip_first_tick = True

    # R5 Impenetrable — first turn blocks ALL physical damage
    if chosen_rank == 5:
        hero.iron_guard_impenetrable = True

    # Print feedback
    print()
    if chosen_rank == 5:
        print(wrap(
            f"🛡️ {hero.name} enters an IMPENETRABLE stance! "
            f"All physical damage is nullified this turn!"
        ))
        print(wrap(
            f"(Rank {chosen_rank}, Cost {cost} AP) "
            f"After this turn, physical damage reduced by {int(pct*100)}% "
            f"for {turns - 1} more turns."
        ))
    else:
        print(wrap(
            f"🛡️ {hero.name} braces into an Iron Guard stance!"
        ))
        print(wrap(
            f"(Rank {chosen_rank}, Cost {cost} AP) "
            f"Physical damage reduced by {int(pct*100)}% for {turns} turns."
        ))
    print(f"🔵 AP remaining: {hero.ap}/{hero.max_ap}")

    log(f"  [PLAYER] Iron Guard Rank {chosen_rank} — "
        f"{int(pct*100)}% reduction for {turns} turns, cost {cost} AP")

    return True


# ===============================
# DEFENCE BREAK
# ===============================

# DEFENCE_BREAK_STATS is imported from shared.py (single source of truth).

def defence_break_ap_cost(rank: int) -> int:
    # v0.8.06: AP = rank (1/2/3/4/5)
    return max(1, min(rank, 5))


def defence_break(warrior, enemy, chosen_rank=None):
    """
    Defence Break — player skill (unlocks at level 3, taught by Fallen Warrior).

    Reduces enemy DEF by a percentage for a number of turns, then strikes
    through the freshly-exposed gap with a main-hand attack roll (v0.7.x —
    previously this only dealt damage in the corner case of DEF hitting 0;
    now it always lands a hit, calculated against the newly-lowered DEF).
    Takes effect immediately (turn 0) then lasts for full combat rounds.
    Refreshes if used again while active — does not stack.
    If DEF is fully broken to 0, still adds +1 true damage on top.
    Minimum reduction is always 1 (can never do nothing).
    """
    learned = warrior.skill_ranks.get("defence_break", 0)
    if learned <= 0:
        print("You haven't learned Defence Break.")
        return False

    # Clamp to learned rank
    max_rank = min(learned, 5)

    # v0.8.03: rank picker — allows downcasting like Power Strike / First Aid
    if chosen_rank is None:
        affordable = [r for r in range(1, max_rank + 1)
                      if warrior.ap >= defence_break_ap_cost(r)]
        if not affordable:
            print("You don't have enough AP for Defence Break.")
            return False

        if len(affordable) == 1:
            chosen_rank = affordable[0]
        else:
            while True:
                print("\n🛡️ Choose Defence Break rank:")
                print(f"🔵 AP: {warrior.ap}")
                print("0) Back")
                for r in range(max_rank, 0, -1):
                    cost = defence_break_ap_cost(r)
                    pct, turns = DEFENCE_BREAK_STATS[r]
                    label = f"Rank {r} ({int(pct*100)}% DEF reduction, {turns} turns, Cost {cost} AP)"
                    if warrior.ap >= cost:
                        print(f"  {r}) {label}")
                    else:
                        print(f"  {r}) {label} [NOT ENOUGH AP]")
                pick = input("> ").strip()
                if pick == "0":
                    return False
                if pick.isdigit():
                    r = int(pick)
                    if 1 <= r <= max_rank and warrior.ap >= defence_break_ap_cost(r):
                        chosen_rank = r
                        break
                print("Invalid choice.")

    chosen_rank = max(1, min(int(chosen_rank), max_rank))

    ap_cost = defence_break_ap_cost(chosen_rank)
    if warrior.ap < ap_cost:
        print(f"Not enough AP for Defence Break Rank {chosen_rank}. (Need {ap_cost}, have {warrior.ap})")
        return False

    warrior.ap -= ap_cost
    trigger_pressure_feedback(warrior, enemy)
    pct, turns = DEFENCE_BREAK_STATS[chosen_rank]

    # -----------------------------------------------
    # Calculate reduction — minimum 1
    # v0.8.06: R5 capstone — 25 % chance to shatter DEF to 0
    # -----------------------------------------------
    base_def  = getattr(enemy, "defence_break_base_def", enemy.defence)
    r5_shatter = (chosen_rank >= 5 and random.random() < 0.25)
    if r5_shatter:
        reduction = base_def
        new_def   = 0
    else:
        reduction = max(1, math.floor(base_def * pct))
        new_def   = max(0, base_def - reduction)

    # Apply — store base so refreshes don't compound
    enemy.defence_break_active   = True
    enemy.defence_break_turns    = turns
    enemy.defence_break_pct      = pct
    enemy.defence_break_base_def = base_def
    enemy.defence                = new_def

    # -----------------------------------------------
    # v0.7.x: Strike through the newly-exposed gap. Base roll includes the
    # off-hand when dual-wielding (warrior_skill_base_roll), applied against
    # the FRESH (already-reduced) defence. Also now picks up adrenaline/
    # Berserk/equipment/War Cry as a flat hit_bonus, same as any other attack.
    # -----------------------------------------------
    base_roll = warrior_skill_base_roll(warrior)
    hit_bonus, hit_parts = get_damage_bonuses(warrior, "basic attack")
    hit_parts_txt = bonus_parts_to_text(hit_parts)
    total_raw = base_roll + hit_bonus

    raw_for_defence = total_raw
    if getattr(warrior, "blind_turns", 0) > 0:
        mult = blind_damage_multiplier(warrior)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"👁️ Blinded! Defence Break hits at {int(mult * 100)}% power.")
    if getattr(warrior, "chimera_weakened_turns", 0) > 0:
        mult = chimera_weakened_multiplier(warrior)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"😮‍💨 Still shaking it off! Defence Break hits at {int(mult * 100)}% power.")

    final = enemy.apply_defence(raw_for_defence, attacker=warrior)
    enemy.hp = max(0, enemy.hp - final)
    blocked = raw_for_defence - final

    # -----------------------------------------------
    # Fully eroded OR naturally 0 DEF — still adds +1 true damage on top
    # -----------------------------------------------
    bonus_true = 0
    if new_def == 0:
        bonus_true = 1
        enemy.hp = max(0, enemy.hp - bonus_true)
        if base_def == 0:
            gap_line = f"{enemy.display_name} has no armour — the strike finds a gap!"
        else:
            gap_line = (f"{enemy.display_name}'s guard is shattered! "
                        f"DEF {base_def} → 0  (-{reduction}, {turns} turns)")
    else:
        gap_line = (f"{enemy.display_name}'s guard crumbles! "
                    f"DEF {base_def} → {new_def}  (-{reduction}, {turns} turns)")

    print(wrap(f"⚔️ Defence Break! (Rank {chosen_rank}, Cost {ap_cost} AP)\n{gap_line}"))
    if r5_shatter and base_def > 0:
        print(wrap(f"💥 SHATTER! {enemy.display_name}'s armour is completely destroyed!"))

    total_final = final + bonus_true
    parts = [f"Roll {base_roll}"] + hit_parts_txt
    line = f"You strike through the opening for {total_final} damage! (" + " + ".join(parts)
    if bonus_true:
        line += f" + {bonus_true} true dmg"
    line += ")"
    if blocked > 0:
        line += f"  [Blocked {blocked}]"
    print(wrap(line))

    log_attack(warrior.name, enemy.display_name, total_raw, total_final, blocked,
               effect_tag=f"[Defence Break Rank {chosen_rank}]",
               is_player=True, is_special=True)

    show_health(warrior)
    return True


# ===============================
# ASSASSIN'S STRIKE — hidden capstone combo
# ===============================

ASSASSIN_STRIKE_AP_COST     = 3
ASSASSIN_STRIKE_BONUS_PCT   = 0.75   # fusion bonus on the combined main+off roll
ASSASSIN_STRIKE_PROC_CHANCE = 0.75   # EACH weapon's own proc chance on this move


def assassins_strike_ap_cost(warrior):
    return ASSASSIN_STRIKE_AP_COST + get_ap_inflation(warrior)


def assassins_strike_available(warrior):
    """
    True once the player has BOTH Power Strike Rank 5 and Dual Wielder
    Rank 5, while actively dual-wielding two weapons. Not a separately
    learned skill — it's a fusion unlocked by maxing two others.
    """
    if warrior.skill_ranks.get("power_strike", 0) < 5:
        return False
    if warrior.skill_ranks.get("dual_wielder", 0) < 5:
        return False
    main = warrior.equipment.get("main_hand")
    off  = warrior.equipment.get("off_hand")
    def _is_weapon(item):
        return item is not None and getattr(item, "slot", None) == "weapon"
    return _is_weapon(main) and _is_weapon(off)


def assassins_strike(warrior, enemy):
    """
    Assassin's Strike — hidden capstone combo move.

    Both blades swing together as one attack: main-hand and off-hand rolls
    are summed using their own ATK ranges (no Dual Wielder passive % baked
    in here — same "don't compound" rule Power Strike already follows for
    its own roll), then the combined total gets a flat +75% fusion bonus.

    Each weapon independently rolls its OWN 75% chance to fire its on-hit
    procs (poison, bleed, blind, rot, etc.) — replacing main-hand's normal
    guaranteed proc and off-hand's normal 50%-at-rank-5 proc chance for
    this move only.
    """
    if not assassins_strike_available(warrior):
        print("Assassin's Strike requires Power Strike Rank 5, Dual Wielder Rank 5, "
              "and two weapons equipped.")
        return False

    ap_cost = assassins_strike_ap_cost(warrior)
    if warrior.ap < ap_cost:
        print(f"Not enough AP for Assassin's Strike. (Need {ap_cost}, have {warrior.ap})")
        return False

    warrior.ap -= ap_cost
    trigger_pressure_feedback(warrior, enemy)

    main = warrior.equipment.get("main_hand")
    off  = warrior.equipment.get("off_hand")
    main_min, main_max = get_main_hand_only_atk(warrior)
    off_min, off_max   = get_off_hand_only_atk(warrior)
    main_roll = random.randint(main_min, main_max) if main_max >= main_min else main_min
    off_roll  = random.randint(off_min, off_max) if off_max >= off_min else off_min
    combined  = main_roll + off_roll

    # Same flat hit_bonus every other attack gets (adrenaline/Berserk/
    # equipment/War Cry) — applied AFTER the fusion %, not multiplied by
    # it, same split Power Strike uses between its "hit" and "scaling".
    hit_bonus, hit_parts = get_damage_bonuses(warrior, "basic attack")
    hit_parts_txt = bonus_parts_to_text(hit_parts)

    bonus     = max(1, math.ceil(combined * ASSASSIN_STRIKE_BONUS_PCT))
    total_raw = combined + hit_bonus + bonus

    raw_for_defence = total_raw
    if getattr(warrior, "blind_turns", 0) > 0:
        mult = blind_damage_multiplier(warrior)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"👁️ Blinded! Assassin's Strike hits at {int(mult * 100)}% power.")
    if getattr(warrior, "chimera_weakened_turns", 0) > 0:
        mult = chimera_weakened_multiplier(warrior)
        raw_for_defence = max(1, int(raw_for_defence * mult))
        print(f"😮‍💨 Still shaking it off! Assassin's Strike hits at {int(mult * 100)}% power.")

    final = enemy.apply_defence(raw_for_defence, attacker=warrior)
    enemy.hp = max(0, enemy.hp - final)
    blocked = raw_for_defence - final

    print()
    parts = [f"Main {main_roll}", f"Off {off_roll}"] + hit_parts_txt + [
        f"{bonus} fusion bonus [{int(ASSASSIN_STRIKE_BONUS_PCT * 100)}%]"
    ]
    line = (f"🗡️🗡️ ASSASSIN'S STRIKE! (Cost {ap_cost} AP)\n"
            f"Both blades flash as one — you cut {enemy.display_name} for {final} damage! ("
            + " + ".join(parts) + ")")
    if blocked > 0:
        line += f"  [Blocked {blocked}]"
    print(wrap(line))

    # Each weapon independently gets its own 75% proc chance on this move
    if final > 0 and enemy.is_alive():
        if random.random() < ASSASSIN_STRIKE_PROC_CHANCE:
            _fire_weapon_native_procs(warrior, main, enemy, final)
        else:
            print("   (Main-hand's edge finds no purchase this time.)")
        if random.random() < ASSASSIN_STRIKE_PROC_CHANCE:
            _fire_weapon_native_procs(warrior, off, enemy, final)
        else:
            print("   (Off-hand's edge finds no purchase this time.)")

    log_attack(warrior.name, enemy.display_name, total_raw, final, blocked,
               effect_tag="[Assassin's Strike]",
               is_player=True, is_special=True)

    show_health(warrior)
    return True


def _tick_defence_break(enemy):
    """
    Called once per enemy turn. Counts down defence_break_turns.
    Restores DEF when it expires.
    """
    if not getattr(enemy, "defence_break_active", False):
        return

    enemy.defence_break_turns -= 1
    if enemy.defence_break_turns <= 0:
        # Restore base DEF
        base = getattr(enemy, "defence_break_base_def", enemy.defence)
        enemy.defence             = base
        enemy.defence_break_active   = False
        enemy.defence_break_turns    = 0
        enemy.defence_break_pct      = 0.0
        enemy.defence_break_base_def = base
        print(wrap(f"🛡️ {enemy.display_name}'s defences recover — Defence Break wore off."))


def _clear_defence_break(enemy):
    """Full reset — called in reset_between_rounds."""
    base = getattr(enemy, "defence_break_base_def", enemy.defence)
    enemy.defence                = base
    enemy.defence_break_active   = False
    enemy.defence_break_turns    = 0
    enemy.defence_break_pct      = 0.0
    enemy.defence_break_base_def = getattr(enemy, "defence", 0)


def _award_defence_break(warrior):
    """
    Called on Fallen Warrior kill.
    - Rank 0: unlock at rank 1 with flavour narrative.
    - Rank 1-4: free rank up, sharpened by the fight.
    - Rank 5: already mastered, print flavour only.
    """
    cur = warrior.skill_ranks.get("defence_break", 0)
    mx  = SKILL_DEFS["defence_break"]["max_rank"]

    if cur == 0:
        warrior.skill_ranks["defence_break"] = 1
        warrior.skills.add("defence_break")
        warrior.skill_progress.pop("defence_break", None)
        print(wrap(
            "\n⚔️  Watching the Fallen Warrior's technique, something clicks. "
            "You've learned how to crack an enemy's guard."
        ))
        print("✨ SKILL UNLOCKED: Defence Break (Rank 1)")
        check_jack_of_all_trades(warrior)
        check_true_jack_of_all_trades(warrior)
    elif cur < mx:
        warrior.skill_ranks["defence_break"] = cur + 1
        warrior.skill_progress.pop("defence_break", None)
        print(wrap(
            "\n⚔️  The Fallen Warrior's relentless pressure sharpens your technique."
        ))
        print(f"✨ Defence Break upgraded: Rank {cur} → {cur + 1}")
        check_jack_of_all_trades(warrior)
        check_true_jack_of_all_trades(warrior)
    else:
        print(wrap(
            "\n⚔️  You already know everything the Fallen Warrior could teach you "
            "about breaking armour."
        ))



# ================================================================
# IMBUE ARROW  (Player weapon special — Arcane Bow)
# ================================================================
# Learned warrior trick (not magic). Costs 1 AP. Fires a physical
# arrow imbued with a random element (fire/poison/acid/ice).
# Applies a DECAYING DoT to the enemy:
#   DoT initial = ceil(physical_dealt / 2)
#   Duration    = weapon's dot_turns (rarity-scaled)
#   Each tick   = halves previous (min 1)
# Ice also freezes the enemy for weapon's freeze_turns with the same
# chain-guard rules that protect the player from stun-locking.
# ----------------------------------------------------------------

IMBUE_ARROW_AP_COST = 1

def imbue_arrow_ap_cost(hero):
    cost = IMBUE_ARROW_AP_COST
    # v0.8.12: Scholar title reduces spell AP costs by 1
    if "scholar" in getattr(hero, "titles", set()):
        cost = max(0, cost - 1)
    return cost

def imbue_arrow_available(hero):
    """True when the player has an Arcane Bow equipped in main_hand."""
    weapon = hero.equipment.get("main_hand")
    if not weapon:
        return False
    return getattr(weapon, "dot_turns", 0) > 0 and weapon.name == "Arcane Bow"

def imbue_arrow(warrior, enemy):
    """
    Player fires an elemental arrow from the Arcane Bow.
    Returns True if the action was used (turn spent), False otherwise.
    """
    cost = imbue_arrow_ap_cost(warrior)
    if warrior.ap < cost:
        print("Not enough AP!")
        return False

    weapon = warrior.equipment.get("main_hand")
    if not weapon or weapon.name != "Arcane Bow":
        print("You need the Arcane Bow equipped to use this!")
        return False

    warrior.ap -= cost

    # ── Physical arrow roll (uses weapon stats + damage bonuses) ──
    roll = random.randint(weapon.atk_min, weapon.atk_max)
    total_bonus, bonus_dict = get_damage_bonuses(warrior)
    raw_roll = roll + total_bonus

    # Enemy defence
    blocked = min(raw_roll, getattr(enemy, "defence", 0))
    actual = max(0, raw_roll - blocked)
    enemy.hp = max(0, enemy.hp - actual)

    # ── Pick random element ──
    element = random.choice(ELEMENTAL_TYPES)

    IMBUE_FLAVOUR = {
        "fire":   ("🔥", "blazing",   "Your arrowhead erupts in flame!"),
        "poison": ("🟢", "venomous",  "Your arrowhead drips with toxic venom!"),
        "acid":   ("🧪", "corrosive", "Your arrowhead sizzles with acid!"),
        "ice":    ("❄️",  "freezing",  "Your arrowhead crackles with frost!"),
    }
    icon, adj, flavour = IMBUE_FLAVOUR.get(element, ("✨", "arcane", "Your arrow pulses with energy!"))

    print(f"\n✨ You focus, channelling elemental energy into your arrow...")
    print(f"🏹 You loose a {adj} arrow at {enemy.display_name}!")
    print(f"{icon} {flavour}")

    # ── Math breakdown ──
    parts_str = f"{roll} base"
    if total_bonus > 0:
        parts_str += " + " + " + ".join(f"{v} {n}" for n, v in bonus_dict.items() if v > 0)
    if blocked > 0:
        parts_str += f" - {blocked} DEF"
    print(f"   [{parts_str} = {actual} physical]")

    # ── Decaying DoT on enemy ──
    dot_initial = max(1, math.ceil(actual / 2))

    # v0.8.06: Arcane Proficiency boosts elemental DoT damage
    ap_mult = _arcane_proficiency_multiplier(warrior)
    if ap_mult > 1.0:
        dot_initial = int(dot_initial * ap_mult)

    # v0.8.12: Winter Knight boosts magic / elemental damage
    wk_mult = _winter_knight_multiplier(warrior)
    if wk_mult > 1.0:
        dot_initial = int(dot_initial * wk_mult)

    dot_turns = getattr(weapon, "dot_turns", 2)

    if not hasattr(enemy, "arcane_dots"):
        enemy.arcane_dots = []

    enemy.arcane_dots.append({
        "element": element,
        "current_dmg": dot_initial,
        "turns_left": dot_turns,
        "skip": True,  # skip first tick (same turn as arrow hit)
    })

    bonus_notes = ""
    if ap_mult > 1.0:
        pct = int((ap_mult - 1.0) * 100)
        bonus_notes += f" (Arcane Prof +{pct}%)"
    if wk_mult > 1.0:
        bonus_notes += " (Winter Knight +10%)"

    print(f"   🏹 Imbued {element.title()} Arrow! [{actual} physical + "
          f"{dot_initial} {element} DoT decaying over {dot_turns} turns]{bonus_notes}")

    # ── Ice freeze ──
    if element == "ice":
        freeze_t = getattr(weapon, "freeze_turns", 1)
        if getattr(enemy, "skip_turns", 0) <= 0:
            enemy.skip_turns = freeze_t
            print(f"❄️ The freezing cold seizes {enemy.display_name} — FROZEN for {freeze_t} turn{'s' if freeze_t > 1 else ''}!")
        else:
            print(f"❄️ The cold bites but {enemy.display_name} resists the freeze!")

    show_health(enemy)

    log(f"  [PLAYER] Imbue Arrow ({element}) → {actual} physical + {dot_initial} {element} DoT x{dot_turns}t"
        f" | {enemy.display_name} HP: {enemy.hp}/{enemy.max_hp}")

    # ── v0.8.12  Arcane Proficiency R5: 25 % chance spell costs half AP ──
    if _arcane_proficiency_half_cost(warrior):
        refund = max(1, cost // 2)
        warrior.ap = min(warrior.max_ap, warrior.ap + refund)
        print(f"\n   ✨ ARCANE EFFICIENCY! The imbue flows naturally — {refund} AP refunded!")
        print(f"   AP: {warrior.ap}/{warrior.max_ap}")

    return True


# ================================================================
# ICE BOLT  (Player ring special — Frost Ring)
# ================================================================
# Charge-based magic attack from the Frost Ring. Pure magic damage
# that ignores DEF — only reduced by enemy magic_resistance.
# Consumes 1 charge per bolt. Refill costs AP (rarity-scaled).
# ----------------------------------------------------------------

def player_ice_bolt_available(hero):
    """True when the player has a Frost Ring equipped in finger_1 or finger_2."""
    for slot in ("finger_1", "finger_2"):
        ring = hero.equipment.get(slot)
        if ring and ring.name == "Frost Ring":
            return True
    return False


def _get_frost_ring(hero):
    """Return the equipped Frost Ring, or None."""
    for slot in ("finger_1", "finger_2"):
        ring = hero.equipment.get(slot)
        if ring and ring.name == "Frost Ring":
            return ring
    return None


def player_ice_bolt(warrior, enemy):
    """
    Player fires an Ice Bolt from their Frost Ring.
    Consumes 1 charge. Pure magic damage (ignores DEF, reduced by MR).
    Returns True if the action was used (turn spent), False otherwise.
    """
    ring = _get_frost_ring(warrior)
    if not ring:
        print("You need a Frost Ring equipped to use this!")
        return False

    charges = getattr(ring, "charges", 0)
    if charges < 1:
        print(f"No charges left! Refill costs {getattr(ring, 'refill_ap', 1)} AP.")
        return False

    ring.charges -= 1

    # Damage roll from ring stats
    min_dmg = getattr(ring, "ring_min_dmg", 3)
    max_dmg = getattr(ring, "ring_max_dmg", 6)
    raw_dmg = random.randint(min_dmg, max_dmg)

    # v0.8.06: Arcane Proficiency boosts Ice Bolt damage too
    ap_mult = _arcane_proficiency_multiplier(warrior)
    if ap_mult > 1.0:
        raw_dmg = int(raw_dmg * ap_mult)

    # v0.8.12: Winter Knight title — +10% magic damage
    wk_mult = _winter_knight_multiplier(warrior)
    raw_dmg = int(raw_dmg * wk_mult)

    # Magic damage — ignores DEF, only reduced by magic_resistance
    mr = int(getattr(enemy, "magic_resistance", 0) or 0)
    actual = max(1, raw_dmg - mr)
    enemy.hp = max(0, enemy.hp - actual)

    print(f"\n❄️✨ ICE BOLT!")
    print(f"   You channel the Frost Ring's power into a shard of pure cold!")
    print(f"   {actual} magic damage to {enemy.display_name}! "
          f"(HP: {enemy.hp}/{enemy.max_hp})")
    if mr > 0:
        print(f"   (Magic Resistance absorbed {min(mr, raw_dmg - 1)} damage)")
    if ap_mult > 1.0:
        pct = int((ap_mult - 1.0) * 100)
        print(f"   (Arcane Proficiency: +{pct}% magic damage)")
    if wk_mult > 1.0:
        print(f"   (Winter Knight: +10% magic damage)")
    print(f"   Charges remaining: {ring.charges}/{ring.max_charges}")

    show_health(enemy)

    log_magic(warrior.name, enemy.display_name, actual,
              spell_name="Ice Bolt")

    # ── v0.8.12  Arcane Proficiency R5: 25 % chance charge not consumed ──
    if _arcane_proficiency_half_cost(warrior):
        ring.charges = min(ring.max_charges, ring.charges + 1)
        print(f"\n   ✨ ARCANE EFFICIENCY! The ring barely flickers — charge preserved!")
        print(f"   Charges: {ring.charges}/{ring.max_charges}")

    return True


# ── Ring of Blizzard — Blizzard Bolt (v0.8.08) ──

def player_blizzard_bolt_available(hero):
    """True when the player has a Ring of Blizzard equipped in finger_1 or finger_2."""
    for slot in ("finger_1", "finger_2"):
        ring = hero.equipment.get(slot)
        if ring and ring.name == "Ring of Blizzard":
            return True
    return False


def _get_ring_of_blizzard(hero):
    """Return the equipped Ring of Blizzard, or None."""
    for slot in ("finger_1", "finger_2"):
        ring = hero.equipment.get(slot)
        if ring and ring.name == "Ring of Blizzard":
            return ring
    return None


def player_blizzard_bolt(warrior, enemy):
    """
    Player fires a Blizzard Bolt from their Ring of Blizzard.
    Consumes 1 charge. Pure magic damage (ignores DEF, reduced by MR).
    NO refill — once charges are gone, the ring is spent for this fight.
    Returns True if the action was used (turn spent), False otherwise.
    """
    ring = _get_ring_of_blizzard(warrior)
    if not ring:
        print("You need a Ring of Blizzard equipped to use this!")
        return False

    charges = getattr(ring, "charges", 0)
    if charges < 1:
        print(f"No charges left! The Ring of Blizzard cannot be refilled.")
        return False

    ring.charges -= 1

    # Damage roll from ring stats
    min_dmg = getattr(ring, "ring_min_dmg", 24)
    max_dmg = getattr(ring, "ring_max_dmg", 40)
    raw_dmg = random.randint(min_dmg, max_dmg)

    # Arcane Proficiency boosts magic damage
    ap_mult = _arcane_proficiency_multiplier(warrior)
    if ap_mult > 1.0:
        raw_dmg = int(raw_dmg * ap_mult)

    # Winter Knight title — +10% magic damage
    wk_mult = _winter_knight_multiplier(warrior)
    raw_dmg = int(raw_dmg * wk_mult)

    # Magic damage — ignores DEF, only reduced by magic_resistance
    mr = int(getattr(enemy, "magic_resistance", 0) or 0)
    actual = max(1, raw_dmg - mr)
    enemy.hp = max(0, enemy.hp - actual)

    print(f"\n🌨️💥 BLIZZARD BOLT!")
    print(f"   The ring erupts — a howling shard of arctic fury!")
    print(f"   {actual} magic damage to {enemy.display_name}! "
          f"(HP: {enemy.hp}/{enemy.max_hp})")
    if mr > 0:
        print(f"   (Magic Resistance absorbed {min(mr, raw_dmg - 1)} damage)")
    if ap_mult > 1.0:
        pct = int((ap_mult - 1.0) * 100)
        print(f"   (Arcane Proficiency: +{pct}% magic damage)")
    if wk_mult > 1.0:
        print(f"   (Winter Knight: +10% magic damage)")
    print(f"   Charges remaining: {ring.charges}/{ring.max_charges}")

    show_health(enemy)

    log_magic(warrior.name, enemy.display_name, actual,
              spell_name="Blizzard Bolt")

    # Arcane Proficiency R5: 25% chance charge not consumed
    if _arcane_proficiency_half_cost(warrior):
        ring.charges = min(ring.max_charges, ring.charges + 1)
        print(f"\n   ✨ ARCANE EFFICIENCY! The ring barely flickers — charge preserved!")
        print(f"   Charges: {ring.charges}/{ring.max_charges}")

    return True


def player_frost_ring_refill(warrior, ap_to_spend=None):
    """
    Partial refill: 1 AP = 2 charges.  Player picks how many AP to spend.
    If ap_to_spend is None, prompt interactively.
    Returns True if any charges restored, False otherwise.
    """
    ring = _get_frost_ring(warrior)
    if not ring:
        print("No Frost Ring equipped!")
        return False

    if ring.charges >= ring.max_charges:
        print(f"Frost Ring is already fully charged ({ring.charges}/{ring.max_charges})!")
        return False

    if warrior.ap < 1:
        print(f"Not enough AP! Refill costs 1 AP per 2 charges (you have 0 AP).")
        return False

    # How many charges are missing?
    missing = ring.max_charges - ring.charges
    # Max AP that would be useful (ceil of missing/2)
    max_useful_ap = (missing + 1) // 2
    # Can't spend more AP than we have
    max_ap = min(warrior.ap, max_useful_ap)

    if ap_to_spend is None:
        # Interactive prompt — show options
        print(f"\n❄️ Frost Ring: {ring.charges}/{ring.max_charges} charges")
        print(f"   Refill rate: 1 AP → 2 charges")
        print(f"   Your AP: {warrior.ap}/{warrior.max_ap}")
        print()
        for i in range(1, max_ap + 1):
            restored = min(i * 2, missing)
            new_total = ring.charges + restored
            print(f"   {i}) Spend {i} AP → {new_total}/{ring.max_charges} charges")
        print(f"   0) Cancel")

        choice = input("\nHow much AP to spend? ").strip()
        try:
            ap_to_spend = int(choice)
        except ValueError:
            print("Cancelled.")
            return False

        if ap_to_spend <= 0:
            print("Cancelled.")
            return False

    # Validate
    if ap_to_spend > warrior.ap:
        print(f"Not enough AP! You have {warrior.ap}.")
        return False
    if ap_to_spend > max_useful_ap:
        ap_to_spend = max_useful_ap   # Don't waste AP past full

    charges_restored = min(ap_to_spend * 2, missing)
    warrior.ap -= ap_to_spend
    ring.charges += charges_restored

    print(f"\n❄️ You focus your energy into the Frost Ring...")
    print(f"   +{charges_restored} charges restored! ({ring.charges}/{ring.max_charges})  (-{ap_to_spend} AP)")

    log(f"  [PLAYER] Frost Ring Refill — +{charges_restored} charges → {ring.charges}/{ring.max_charges}, cost {ap_to_spend} AP")

    return True


# ── Frost Bolt (innate magic — learned from the Lady of Winter) ──────
# v0.8.06: AP-based magic attack, rank 1-5.  Damage ignores DEF,
# reduced by magic_resistance.  Arcane Proficiency passive multiplier
# applies on top.  Rank 5 capstone: 25% chance of double damage.

FROST_BOLT_DAMAGE = {
    # rank: (min_dmg, max_dmg)  — mirrors Rare → Mythril ring tiers
    1: (6,  10),
    2: (7,  12),
    3: (8,  14),
    4: (9,  16),
    5: (10, 17),
}


def frost_bolt_ap_cost(rank, hero):
    """AP cost for Frost Bolt at a given rank.
    Base cost = rank (1/2/3/4/5).
    Scholar title (Arcane Proficiency R5 mastery) reduces cost by 1.
    Minimum cost is 0 (R1 with Scholar = free cast)."""
    cost = max(1, min(rank, 5))
    if "scholar" in getattr(hero, "titles", set()):
        cost = max(0, cost - 1)
    return cost


def _winter_knight_multiplier(hero):
    """Winter Knight title (Frost Bolt R5 mastery): +10% magic damage.
    Returns 1.10 if the hero has the title, 1.0 otherwise."""
    if "winter_knight" in getattr(hero, "titles", set()):
        return 1.10
    return 1.0


def _arcane_proficiency_multiplier(hero):
    """Return the damage multiplier from Arcane Proficiency (passive).
    Rank 0 = 1.0 (no bonus), rank 5 = 1.5 (+50%).
    Applies to: spell damage (Frost Bolt, Imbue Arrow, Ice Bolt)
                AND elemental weapon DoTs (frost, fire, acid, arcane).
    Does NOT apply to physical DoTs (bleed, rot/disease)."""
    rank = hero.skill_ranks.get("arcane_proficiency", 0)
    return 1.0 + (rank * 0.10)

def _arcane_proficiency_half_cost(hero):
    """v0.8.12  Rank 5 capstone: 25 % chance spell costs half AP.
    Returns True if the half-cost proc should fire."""
    rank = hero.skill_ranks.get("arcane_proficiency", 0)
    return rank >= 5 and random.random() < 0.25


def player_frost_bolt(warrior, enemy):
    """
    Player casts Frost Bolt — innate magic learned from the Lady of Winter.
    Costs rank AP (reduced by 1 if Scholar title).  Pure magic damage
    (ignores DEF, reduced by MR).
    Arcane Proficiency multiplier applies.
    Rank 5 capstone: 25 % chance of double damage.
    Returns True if the action was used (turn spent), False otherwise.
    """
    if not getattr(warrior, "frost_bolt_learned", False):
        print("You haven't learned Frost Bolt yet!")
        return False

    learned_rank = warrior.skill_ranks.get("frost_bolt", 0)
    if learned_rank < 1:
        print("You need at least Rank 1 in Frost Bolt to cast it!")
        return False

    learned_rank = min(learned_rank, 5)

    # v0.8.12: rank picker — allows downcasting like War Cry / Power Strike
    affordable = [r for r in range(1, learned_rank + 1)
                  if warrior.ap >= frost_bolt_ap_cost(r, warrior)]
    if not affordable:
        cost_at_1 = frost_bolt_ap_cost(1, warrior)
        print(f"Not enough AP! Frost Bolt R1 costs {cost_at_1} AP (you have {warrior.ap}).")
        return False

    # v0.8.10: Auto-cast at highest affordable rank (no rank picker).
    # If AP is tight, downcast to whatever the player can afford.
    rank = max(affordable)

    ap_cost = frost_bolt_ap_cost(rank, warrior)
    warrior.ap -= ap_cost

    # Base damage from rank table
    min_dmg, max_dmg = FROST_BOLT_DAMAGE.get(rank, (6, 10))
    raw_dmg = random.randint(min_dmg, max_dmg)

    # Arcane Proficiency multiplier
    ap_mult = _arcane_proficiency_multiplier(warrior)
    raw_dmg = int(raw_dmg * ap_mult)

    # v0.8.12: Winter Knight title — +10% magic damage
    wk_mult = _winter_knight_multiplier(warrior)
    raw_dmg = int(raw_dmg * wk_mult)

    # Magic damage — ignores DEF, only reduced by magic_resistance
    mr = int(getattr(enemy, "magic_resistance", 0) or 0)
    actual = max(1, raw_dmg - mr)
    enemy.hp = max(0, enemy.hp - actual)

    print(f"\n❄️🔮 FROST BOLT!")
    print(f"   You hurl a bolt of freezing arcane energy!")
    print(f"   {actual} magic damage to {enemy.display_name}! "
          f"(HP: {enemy.hp}/{enemy.max_hp})")
    if mr > 0:
        print(f"   (Magic Resistance absorbed {min(mr, raw_dmg - 1)} damage)")
    if ap_mult > 1.0:
        pct = int((ap_mult - 1.0) * 100)
        print(f"   (Arcane Proficiency: +{pct}% magic damage)")
    if wk_mult > 1.0:
        print(f"   (Winter Knight: +10% magic damage)")
    print(f"   AP: {warrior.ap}/{warrior.max_ap}")

    show_health(enemy)

    log_magic(warrior.name, enemy.display_name, actual,
              spell_name=f"Frost Bolt R{rank}")

    # ── v0.8.10: Frost DoT — half of dealt damage as 1-turn lingering frost ──
    if enemy.hp > 0:
        dot_dmg = max(1, actual // 2)
        if not hasattr(enemy, "arcane_dots"):
            enemy.arcane_dots = []
        enemy.arcane_dots.append({
            "current_dmg": dot_dmg,
            "turns_left": 1,
            "element": "frost",
            "skip": True,  # don't tick on the same turn it's applied
        })
        print(f"   🧊 Lingering frost clings to {enemy.display_name}! "
              f"({dot_dmg} frost damage next turn)")

    # ── Rank 5 capstone: 25 % chance of double damage ──
    if rank >= 5 and enemy.hp > 0 and random.random() < 0.25:
        bonus = max(1, actual)
        enemy.hp = max(0, enemy.hp - bonus)

        print(f"\n   ❄️❄️ DOUBLE DAMAGE!  The bolt erupts with unstable energy!")
        print(f"   +{bonus} bonus magic damage to {enemy.display_name}! "
              f"(HP: {enemy.hp}/{enemy.max_hp})")

        show_health(enemy)

        log_magic(warrior.name, enemy.display_name, bonus,
                  spell_name="Frost Bolt DOUBLE")

    # ── v0.8.12  Arcane Proficiency R5: 25 % chance spell costs half AP ──
    if _arcane_proficiency_half_cost(warrior):
        refund = max(1, ap_cost // 2)
        warrior.ap = min(warrior.max_ap, warrior.ap + refund)
        print(f"\n   ✨ ARCANE EFFICIENCY! The spell flows naturally — {refund} AP refunded!")
        print(f"   AP: {warrior.ap}/{warrior.max_ap}")

    return True


def _tick_enemy_arcane_dot(enemy):
    """
    Tick handler for player-applied arcane DoT on the enemy.
    Called each enemy turn via collect_dot_ticks.
    Each tick: apply current_dmg (reduced by enemy magic_resistance),
    then halve current_dmg for next tick (min 1), decrement turns_left.
    """
    dots = getattr(enemy, "arcane_dots", [])
    if not dots:
        return 0, []

    total = 0
    parts = []
    fade_msgs = []
    mr = int(getattr(enemy, "magic_resistance", 0) or 0)

    new_dots = []
    for dot in dots:
        if dot.get("skip", False):
            dot["skip"] = False
            new_dots.append(dot)
            continue

        tick = max(0, dot["current_dmg"] - mr)
        elem = dot.get("element", "arcane")

        if tick > 0:
            parts.append((f"{elem.title()} burn", tick))
            total += tick

        # Decay: halve for next tick, min 1
        dot["current_dmg"] = max(1, dot["current_dmg"] // 2)
        dot["turns_left"] -= 1

        if dot["turns_left"] > 0:
            new_dots.append(dot)
        else:
            fade_msgs.append(f"💨 The {elem} burns fade from {enemy.display_name}.")

    enemy.arcane_dots = new_dots
    return total, parts, fade_msgs


def _clear_enemy_arcane_dot(enemy):
    """Full reset — called in reset_between_rounds / clear_all_status."""
    enemy.arcane_dots = []


def _clear_enemy_frost_dot(enemy):
    """Full reset — clears player-applied frost DoT from enemy."""
    enemy.frost_dots = []


# [Moved to shared.py] RestartException, QuickCombatException, GameOverException, Equipment




# combat_attacks.py
# Attack rolls, weapon procs, basic/enemy attacks, bonus breakdowns.
# Split from combat.py during v0.8 modular refactor.

import random
import math

from shared import (
    WIDTH, wrap, space, clear_screen, continue_text, show_health,
    WHITE, RED, GREEN, YELLOW, RESET,
)
from combat_log import log, log_attack
from ui_bars import hp_line
from ui import berserk_meter, refresh_special_state
from hero import compute_adrenaline_bonus, check_berserk_trigger
from equipment import get_main_hand_only_atk, get_off_hand_only_atk
from monsters import _tick_blood_frenzy

from combat_core import (
    get_damage_bonuses, bonus_parts_to_text,
    monster_math_breakdown, monster_deal_damage,
    try_death_defier,
    blind_damage_multiplier, chimera_weakened_multiplier,
    collect_dot_ticks, deactivate_berserk,
    apply_turn_stop, _stone_absorb_charge,
    chimera_passive_heal, tick_entangle, 
    DMG_EMOJI, fmt_part, dot_math_breakdown,
    _cjr_absorb, _cjr_rock, cjr_bar,
    fallen_warp_should_trigger,
)
import combat_core  # for combat_core.COMBAT_DETAIL etc.


def warrior_attack_roll(warrior):
    roll = random.randint(warrior.min_atk, warrior.max_atk)
    # v0.6.16: Pack Hunter (Wolf-Hide 4pc) and Apex Predator (Dire Wolf 4pc)
    # both grant +10% basic attack damage. The two sets share slots so only
    # one can be active at a time. Rounds half-up for predictability.
    try:
        from crafter import pack_hunter_active, apex_predator_active
        if pack_hunter_active(warrior) or apex_predator_active(warrior):
            roll = int(round(roll * 1.10))
    except ImportError:
        pass
    return roll


def warrior_main_hand_attack_roll(warrior):
    """
    Session 19: Power Strike and War Cry use this instead of
    warrior_attack_roll(). Same roll, same Pack Hunter/Apex Predator set
    bonus — the only difference is the min/max ATK range comes from
    get_main_hand_only_atk(), which strips out Dual Wielder's bonuses so
    these two skills don't compound on top of an already-inflated basic
    attack stat. See get_main_hand_only_atk() in equipment.py for why.
    """
    main_min, main_max = get_main_hand_only_atk(warrior)
    roll = random.randint(main_min, main_max)
    try:
        from crafter import pack_hunter_active, apex_predator_active
        if pack_hunter_active(warrior) or apex_predator_active(warrior):
            roll = int(round(roll * 1.10))
    except ImportError:
        pass
    return roll


# Session 19: rank 2-5 ATK% applied to the summed main+off total in
# warrior_dual_wield_attack_roll() below — single source of truth.
DUAL_WIELDER_ATK_PCT = {2: 0.10, 3: 0.15, 4: 0.20, 5: 0.25}


def warrior_dual_wield_attack_roll(warrior):
    """
    Session 19 REWORK: dual-wielding basic attacks now roll main-hand and
    off-hand INDEPENDENTLY and sum them, instead of pooling both weapons'
    ATK into one shared min/max range (the old v0.6.18-v0.7.12 model).

    - Rank 0 (untrained): off-hand's own roll is halved before summing.
    - Rank 1+: off-hand rolls at full strength.
    - Rank 2-5: the ATK% bonus applies to the SUMMED total (main + off),
      not to either roll individually — a dual wielder's % bonus is meant
      to represent overall combat mastery, not favor one hand over the other.
    - Rank 5's "off-hand also procs" 50% chance is handled separately in
      player_basic_attack's weapon-proc block, not here — this function
      only returns the damage number.

    Falls back to the normal single-roll warrior_attack_roll() when not
    actually dual-wielding (single weapon, weapon+shield, accessory, etc.)
    — safe to call unconditionally from player_basic_attack.
    """
    main = warrior.equipment.get("main_hand")
    off  = warrior.equipment.get("off_hand")

    def _is_weapon(item):
        return item is not None and getattr(item, "slot", None) == "weapon"

    if not (_is_weapon(main) and _is_weapon(off)):
        return warrior_attack_roll(warrior)

    main_min, main_max = get_main_hand_only_atk(warrior)
    off_min, off_max = get_off_hand_only_atk(warrior)

    main_roll = random.randint(main_min, main_max) if main_max >= main_min else main_min
    off_roll  = random.randint(off_min, off_max) if off_max >= off_min else off_min

    dw_rank = warrior.skill_ranks.get("dual_wielder", 0)
    if dw_rank == 0:
        off_roll = off_roll // 2  # untrained penalty, now applied per-roll

    total = main_roll + off_roll

    pct = DUAL_WIELDER_ATK_PCT.get(dw_rank, 0.0)
    pre_pct_total = total
    if pct:
        total = math.ceil(total * (1 + pct))

    # Pack Hunter / Apex Predator — same basic-attack set bonus as the
    # single-roll path, applied once to the combined total.
    pre_set_bonus_total = total
    try:
        from crafter import pack_hunter_active, apex_predator_active
        if pack_hunter_active(warrior) or apex_predator_active(warrior):
            total = int(round(total * 1.10))
    except ImportError:
        pass

    total = max(1, total)

    # Debug troubleshooting: stash the per-hand breakdown so
    # player_basic_attack can report it without re-deriving the math.
    # Purely additive — does not affect the returned total in any way.
    warrior._last_dw_breakdown = {
        "main_roll": main_roll,
        "off_roll_applied": off_roll,
        "dw_rank": dw_rank,
        "untrained_halved": dw_rank == 0,
        "pre_pct_total": pre_pct_total,
        "pct_applied": pct,
        "pre_set_bonus_total": pre_set_bonus_total,
        "final_total": total,
    }

    return total


def warrior_skill_base_roll(warrior):
    """
    v0.7.x: shared base roll for Power Strike, War Cry, and Defence Break.

    Dual Wielder is a heavy investment (5 skill points + two weapons
    equipped) — these skills used to ignore the off-hand entirely and
    only roll main-hand, meaning a dual-wielder's second weapon
    contributed literally nothing when using them. That's fixed here,
    but ONLY for players who've actually trained the skill:

    - Two weapons equipped AND Dual Wielder Rank 1+: roll main-hand AND
      off-hand independently and sum them. Deliberately does NOT bake in
      the passive Dual Wielder rank 2-5 ATK% here — that stays reserved
      for normal basic attacks so it doesn't compound with the skill's
      own rank bonus, which now scales off this larger combined total.
    - Two weapons equipped but Dual Wielder Rank 0 (untrained): the
      player isn't proficient enough to use the off-hand weapon in a
      focused strike like this — main-hand roll only, off-hand
      contributes nothing. Same as if only one weapon were equipped.
    - Single weapon (or weapon+shield/accessory): unchanged, main-hand
      roll only — identical to the old behavior.
    """
    main = warrior.equipment.get("main_hand")
    off  = warrior.equipment.get("off_hand")

    def _is_weapon(item):
        return item is not None and getattr(item, "slot", None) == "weapon"

    dw_rank = warrior.skill_ranks.get("dual_wielder", 0)

    if not (_is_weapon(main) and _is_weapon(off)) or dw_rank == 0:
        roll = warrior_main_hand_attack_roll(warrior)
        # v0.7.20: Brawl Master 20% ATK multiplier (single-weapon path)
        bm_mult = getattr(warrior, "brawl_master_atk_mult", 1.0)
        if bm_mult != 1.0:
            roll = max(1, int(roll * bm_mult))
        return roll

    main_min, main_max = get_main_hand_only_atk(warrior)
    off_min, off_max = get_off_hand_only_atk(warrior)
    main_roll = random.randint(main_min, main_max) if main_max >= main_min else main_min
    off_roll  = random.randint(off_min, off_max) if off_max >= off_min else off_min

    total = main_roll + off_roll

    # Pack Hunter / Apex Predator set bonus — same as normal dual-wield attacks
    try:
        from crafter import pack_hunter_active, apex_predator_active
        if pack_hunter_active(warrior) or apex_predator_active(warrior):
            total = int(round(total * 1.10))
    except ImportError:
        pass

    warrior._last_skill_dw_breakdown = {
        "main_roll": main_roll,
        "off_roll_applied": off_roll,
        "dw_rank": dw_rank,
        "untrained_halved": False,
    }
    total = max(1, total)

    # v0.7.20 (Nathan's call): Brawl Master — 20% permanent ATK multiplier.
    # Applied to the combined base roll so it scales with gear/stats/dual-wield.
    bm_mult = getattr(warrior, "brawl_master_atk_mult", 1.0)
    if bm_mult != 1.0:
        total = max(1, int(total * bm_mult))

    return total





def _soul_pendant_armor_heal(warrior):
    """
    v0.7.20 (Nathan's call): Soul Pendant socketed into armor heals the
    player when they take a direct hit — the defensive mirror of weapon-
    socket drain. Heal amount comes from the pendant's own drain_heal stats
    at 75% socket power, similar to Dire Wolf Pup's devouring bite heal.

    Only the first pendant in armor sockets procs (no double-heal).
    """
    armor = warrior.equipment.get("armor")
    if armor is None:
        return
    sockets = getattr(armor, "sockets", None)
    if not sockets:
        return

    from crafter import SOCKET_POWER_RATIO
    from equipment import SOUL_PENDANT_STATS

    for socketed in sockets:
        if socketed is None:
            continue
        if getattr(socketed, "name", "") != "Soul Pendant":
            continue

        sock_rarity = getattr(socketed, "rarity", "normal")
        stats = SOUL_PENDANT_STATS.get(sock_rarity)
        if not stats:
            break

        heal_min = max(1, int(stats["drain_heal_min"] * SOCKET_POWER_RATIO))
        heal_max = max(heal_min, int(stats["drain_heal_max"] * SOCKET_POWER_RATIO))
        heal = random.randint(heal_min, heal_max)

        before = warrior.hp
        warrior.hp = min(warrior.max_hp, warrior.hp + heal)
        gained = warrior.hp - before
        if gained > 0:
            print(wrap(f"💜 Soul Ward! Your socketed pendant absorbs the blow — you recover {gained} HP."))
        break  # only first pendant procs


def _tusk_retaliation(enemy, warrior):
    """
    v0.7.20 (Nathan's call): if the player has a Javelina Tusk or Sharpened
    Tusk socketed into their equipped armor, the enemy takes retaliation bleed
    when they land a basic attack on the player.

    Bleed stats come from the tusk's own table (JAVELINA_TUSK_STATS or
    SHARPENED_TUSK_STATS), scaled by SOCKET_POWER_RATIO (75%). Only the first
    tusk found in armor sockets is used (no double-proc from two tusks).

    Does NOT proc on DoT/tick damage — callers gate on actual > 0 from a
    direct hit only.
    """
    armor = warrior.equipment.get("armor")
    if armor is None:
        return
    sockets = getattr(armor, "sockets", None)
    if not sockets:
        return

    from crafter import SOCKET_POWER_RATIO
    from equipment import JAVELINA_TUSK_STATS, SHARPENED_TUSK_STATS

    for socketed in sockets:
        if socketed is None:
            continue
        sock_name = getattr(socketed, "name", "")
        sock_rarity = getattr(socketed, "rarity", "normal")

        if sock_name == "Javelina Tusk":
            stats = JAVELINA_TUSK_STATS.get(sock_rarity)
        elif sock_name == "Sharpened Tusk":
            stats = SHARPENED_TUSK_STATS.get(sock_rarity)
        else:
            continue

        if not stats or stats.get("bleed_turns", 0) <= 0:
            break  # poor-rarity tusk — no bleed

        bleed_turns = stats["bleed_turns"]
        raw_min = stats["bleed_dmg_min"]
        raw_max = stats["bleed_dmg_max"]

        # Apply socket power ratio (75%) — floor at 1
        bleed_min = max(1, int(raw_min * SOCKET_POWER_RATIO))
        bleed_max = max(bleed_min, int(raw_max * SOCKET_POWER_RATIO))

        bleed_dmg = random.randint(bleed_min, bleed_max)

        # Apply bleed to enemy — use existing bleed_turns system
        # which already ticks via collect_dot_ticks on the enemy's turn.
        existing = getattr(enemy, "bleed_turns", 0)
        if existing > 0:
            # Refresh — keep higher values
            enemy.bleed_dmg_min = max(getattr(enemy, "bleed_dmg_min", bleed_min), bleed_min)
            enemy.bleed_dmg_max = max(getattr(enemy, "bleed_dmg_max", bleed_max), bleed_max)
            enemy.bleed_turns   = max(existing, bleed_turns)
        else:
            enemy.bleed_turns   = bleed_turns
            enemy.bleed_dmg_min = bleed_min
            enemy.bleed_dmg_max = bleed_max
            enemy.bleed_skip    = False  # tick immediately next enemy turn

        tusk_label = sock_name
        if sock_rarity != "normal":
            tusk_label = f"{sock_rarity.title()} {sock_name}"
        print(wrap(
            f"🦔 Spiked Armor! Your {tusk_label} retaliates — "
            f"{enemy.display_name} bleeds for {bleed_dmg}/turn for {bleed_turns} turns!"
        ))
        break  # only first tusk procs


def enemy_attack(enemy, warrior, resolve_special=True):
    """Enemy performs one action. Tries specials safely, then falls back to normal attack.

    resolve_special: when True (default), this function does its own tiered
    should-use-a-special roll. Callers that already resolved should_special via
    monster_ai_check() (or the tier-5 chimera dispatcher) — and are calling this
    purely for the basic-attack fallback — must pass resolve_special=False.
    Otherwise the special-move chance gets rolled a second time here on top of
    the outer check, silently inflating the real proc rate (e.g. a tier-2
    monster's "50% per turn" special was actually landing ~75% of the time:
    1 - (0.5 miss outer * 0.5 miss inner). v0.7.18 fix.
    """
    # ── MONSTER CANDY / ENEMY FEAR CHECK (v0.8.05) ──
    # If enemy has turn_stop (e.g. from Monster Candy fear), skip their turn.
    if getattr(enemy, "turn_stop", 0) > 0:
        enemy.turn_stop -= 1
        print(f"\n   😱 {enemy.display_name} is paralyzed with fear — they lose their turn!")
        if enemy.turn_stop <= 0:
            enemy.turn_stop_reason = ""
        return 0

    # ── 4-PIECE HALLOWEEN DREAD AURA (v0.8.10) ──
    # If full set is equipped, check for fear skip BEFORE anything else.
    try:
        from collectibles import dread_aura_active, check_dread_aura
        if dread_aura_active(warrior):
            _first = (enemy.rounds_in_combat <= 0)
            if check_dread_aura(warrior, enemy, is_first_enemy_turn=_first):
                return 0  # enemy feared — skips entire turn
    except ImportError:
        pass

    # ── ENTANGLE CHECK — before anything else ──
    entangle_result = tick_entangle(enemy)
    _tick_blood_frenzy(enemy)  # v0.8.11: Blood Frenzy ticks at start of enemy turn
    if entangle_result == 'skip':
        return 0  # enemy did nothing
    # entangle_result == 'half' → halve damage below (flag stored)
    _entangle_halve = (entangle_result == 'half')

    # ── PUMPKIN HEAD SOLO DREAD AURA (v0.8.09) ──
    # Separate from the 4-piece set bonus. Checks the helm's dread_aura_chance.
    # Only procs if the 4-piece set bonus is NOT active (no double-dipping).
    import random as _rng_dread
    _helm = getattr(warrior, "equipment", {}).get("helm")
    _solo_dread_chance = getattr(_helm, "dread_aura_chance", 0.0) if _helm else 0.0
    if _solo_dread_chance > 0:
        from collectibles import dread_aura_active
        if not dread_aura_active(warrior):  # only if 4-piece NOT active
            if _rng_dread.random() < _solo_dread_chance:
                print(f"\n   \U0001f383 {enemy.display_name} flinches at the helm\'s eerie glow!")
                print(f"      Dread overwhelms them — they lose their attack!")
                log(f"  [DREAD AURA] Solo proc ({int(_solo_dread_chance*100)}%) — {enemy.display_name} skips turn")
                return 0

    enemy.rounds_in_combat += 1

    # v0.6.16: Young Chimera passive heal — fires at START of every turn,
    # unconditionally. No longer gated on landing a basic attack hit.
    if enemy.name == "Young Chimera":
        chimera_passive_heal(enemy, warrior)

    # -------------------------------------------------------------
    # TIERED AI LOGIC (Consolidated Special Move Check)
    # -------------------------------------------------------------
    if resolve_special:
        tier = getattr(enemy, "tier", 1)
        special = getattr(enemy, "special_move", None)
        should_special = False

        # Only even consider a special if the monster has AP and a move assigned
        # Tier 5 (Chimera) is charge-based — no AP gate, handled separately below
        if enemy.ap > 0 and callable(special):
            if getattr(enemy, "special_always", False):
                # Monster uses special 100% of the time until AP is gone
                should_special = True
            elif tier == 1:
                # Guaranteed on Turn 1, then 50%
                if enemy.rounds_in_combat == 1:
                    should_special = True
                else:
                    should_special = (random.random() < 0.50)

            elif tier == 2:
                # Flat 50% chance every turn
                should_special = (random.random() < 0.50)

            elif tier == 3:
                # Flat 33% chance every turn
                should_special = (random.random() < 0.33)

            elif tier == 4:
                # v0.7.18: the Fallen Warrior's desperation curve applies on
                # THIS path too — previously the pre-loop opening strike
                # (enemy wins initiative) rolled the flat 33% below, warping
                # 3x more often at full HP than the 10% the desperation
                # system intends. Docstring on fallen_warp_should_trigger
                # says it "replaces the flat 33%" — now it does everywhere.
                if enemy.name == "Fallen Warrior":
                    should_special = fallen_warp_should_trigger(enemy, warrior)
                else:
                    # Flat 33% chance (other Tier 4 bosses)
                    should_special = (random.random() < 0.33)

        # Tier 5 — charge-based, no AP requirement
        if tier == 5 and callable(special):
            should_special = (random.random() < 0.65)

        # Execute Special only if the tier roll was successful
        if should_special:
            result = special(enemy, warrior)
            _stone_absorb_charge(warrior)   # stone charges on any special, any path
            if result is not None:
                # Normalize: specials may return dict {"damage": int, ...} — extract int
                if isinstance(result, dict):
                    result = result.get("damage", 0)
                # Check for death after special move
                if warrior.hp <= 0:
                    if not try_death_defier(warrior, f"{enemy.name} special", enemy=enemy):
                        return result
                return result

    # -------------------------------------------------------------
    # Normal attack fallback (If no special triggered, none assigned, or the
    # caller already resolved should_special=False and just wants the attack)
    # -------------------------------------------------------------
    force_max = False
    if getattr(warrior, "paralyze_vulnerable", False):
        force_max = True
        warrior.paralyze_vulnerable = False
        print("🧊⚡ You’re still stiff from paralysis — you can’t brace properly!")

    # Monster-specific flavour text for normal attacks
    if enemy.name in ("Goblin Warrior", "Hardened Goblin Warrior"):
        print(random.choice([
            "⚔️  The Goblin Warrior swings its rusted blade!",
            "⚔️  The Goblin Warrior charges with a guttural war cry!",
            "⚔️  The Goblin Warrior slashes with practiced fury!",
            "⚔️  The Goblin Warrior lunges forward, blade first!",
        ]))
    elif enemy.name == "Orc Private":
        print(random.choice([
            "⚔️  The Orc Private drives forward with a disciplined thrust!",
            "⚔️  The Orc Private swings wide with brutal force!",
            "⚔️  The Orc Private snarls and hammers down an overhead strike!",
            "⚔️  The Orc Private closes distance with a shield-first charge!",
        ]))

    # Roll damage (Normal Attack)
    roll = enemy.max_atk if force_max else enemy.attack_roll()
    # Entangle break-free: attack at half power
    if _entangle_halve:
        roll = max(1, roll // 2)
        print(f"   🌿 Still shaking off vines — attack weakened!")
    actual = warrior.apply_defence(roll, attacker=enemy)
    warrior.hp = max(0, warrior.hp - actual)

    # v0.7.20 (Nathan's call): TUSK RETALIATION — Javelina Tusk or Sharpened
    # Tusk socketed into armor causes bleed on the enemy when they hit you.
    # Only procs on direct hits that deal damage (actual > 0), NOT on DoT ticks.
    # Bleed stats are the tusk's own stats at 75% socket power (SOCKET_POWER_RATIO).
    # SOUL PENDANT ARMOR HEAL — heals the player on hit, defensive mirror of
    # weapon-socket drain. Similar to Dire Wolf Pup's devouring bite.
    if actual > 0:
        _tusk_retaliation(enemy, warrior)
        _soul_pendant_armor_heal(warrior)

    # Visual UI breakdown
    monster_math_breakdown(enemy, warrior, roll, actual)
    show_health(warrior)

    # v0.6.16: Chimera passive heal moved to enemy_attack() — now fires EVERY
    # turn (start-of-turn) regardless of whether basic attack hits.

    # Check for death after normal attack
    if warrior.hp <= 0:
        if try_death_defier(warrior, f"{enemy.name} attack", enemy=enemy):
            return 0

    return actual

def bonus_breakdown(warrior, *, include_berserk=True, adrenaline_cap=None):
    """
    Returns (total_bonus, parts_list, adr_raw)

    include_berserk: if False, Berserk bonus is not added
    adrenaline_cap: if set (int), adrenaline bonus is capped to that amount
    """
    parts = []
    total = 0

    adr = compute_adrenaline_bonus(warrior)
    adr_used = adr
    if adrenaline_cap is not None:
        adr_used = min(adr_used, int(adrenaline_cap))

    if adr_used:
        # Show cap info only when it actually capped
        if adrenaline_cap is not None and adr_used != adr:
            parts.append(f"Adrenaline {adr_used} (capped)")
        else:
            parts.append(f"Adrenaline {adr_used}")
        total += adr_used

    if include_berserk and getattr(warrior, "berserk_active", False):
        b = getattr(warrior, "berserk_bonus", 0)
        if b:
            parts.append(f"Berserk {b}")
            total += b

    if getattr(warrior, "war_cry_turns", 0) > 0:
        wc = getattr(warrior, "war_cry_bonus", 0)
        if wc:
            parts.append(f"War Cry {wc}")
            total += wc

    equip = getattr(warrior, "equipment_bonus_damage", 0)
    if equip:
        parts.append(f"Equipment {equip}")
        total += equip

    return total, parts, adr


def _fire_weapon_native_procs(warrior, weapon, enemy, actual):
    """
    Session 19: extracted from player_basic_attack's weapon proc block so the
    same weapon-native effects (NOT armor-set passives like Pack Hunter/Apex
    Predator, and NOT socket procs — those stay tied to the main-hand pass
    only, see call site) can be rolled a second time against the off-hand
    weapon when Dual Wielder rank 5's 50% off-hand-proc chance hits.

    Covers exactly: Imp Trident bonus true damage, Goblin Dagger blind,
    Rusted Sword rot, Javelina Tusk bleed, Goblin War Blade scaling bleed.
    Behavior for the main-hand call site is unchanged from pre-Session-19.
    """
    if weapon is None or actual <= 0 or not enemy.is_alive():
        return

    # --- Imp Trident: chance for +1 bonus true damage ---
    proc_chance = getattr(weapon, "proc_chance", 0.0)
    proc_bonus  = getattr(weapon, "proc_bonus", 0)
    if proc_chance > 0 and proc_bonus > 0 and random.random() < proc_chance:
        enemy.hp = max(0, enemy.hp - proc_bonus)
        print(wrap(f"⚡ The trident crackles! +{proc_bonus} bonus damage! "
                   f"({enemy.display_name} HP: {enemy.hp}/{enemy.max_hp})"))

    # --- Goblin Dagger: chance to blind ---
    blind_chance = getattr(weapon, "blind_chance", 0.0)
    if blind_chance > 0 and not getattr(enemy, "blind_turns", 0) > 0:
        if random.random() < blind_chance:
            enemy.blind_turns = 3
            enemy.blind_type  = "goblin_dust"
            print(wrap("👁️ The dagger's edge catches their eyes — "
                       f"{enemy.display_name} is BLINDED! "
                       "(loses next action, then reduced damage)"))

    # --- Rusted Sword: chance to apply Rot (enemy max HP drain) ---
    rot_chance      = getattr(weapon, "rot_chance", 0.0)
    rot_stacks      = getattr(weapon, "rot_stacks", 0)
    rot_hp_per_stack = getattr(weapon, "rot_hp_per_stack", 0)
    if rot_chance > 0 and rot_stacks > 0 and random.random() < rot_chance:
        if not hasattr(enemy, "rot_stacks_applied"):
            enemy.rot_stacks_applied = 0
            enemy.rot_max_hp_loss    = 0
        cap = max(1, int(enemy.max_hp * 0.30))
        already_lost = enemy.rot_max_hp_loss
        space_left   = cap - already_lost
        if space_left > 0:
            drain = min(rot_stacks * rot_hp_per_stack, space_left)
            enemy.max_hp           = max(1, enemy.max_hp - drain)
            enemy.hp               = min(enemy.hp, enemy.max_hp)
            enemy.rot_max_hp_loss += drain
            enemy.rot_stacks_applied += rot_stacks
            print(wrap(f"🟫 The rusted blade corrupts the wound! "
                       f"{enemy.display_name}'s flesh rots — Max HP -{drain}! "
                       f"(Total rot: -{enemy.rot_max_hp_loss}, cap {cap})"))
        else:
            print(wrap(f"🟫 {enemy.display_name} is already fully rotted — the blade finds no purchase."))

    # --- Javelina Tusk: bleed ---
    tusk_bleed = getattr(weapon, "bleed_turns", 0)
    tusk_names = ("Javelina Tusk", "Sharpened Tusk")
    if (tusk_bleed > 0 and actual > 0 and enemy.is_alive()
            and getattr(weapon, "name", "") in tusk_names):
        dmg_min = getattr(weapon, "bleed_dmg_min", 1)
        dmg_max = getattr(weapon, "bleed_dmg_max", dmg_min)
        enemy.bleed_turns   = tusk_bleed
        enemy.bleed_dmg_min = dmg_min
        enemy.bleed_dmg_max = dmg_max
        dmg_str = f"{dmg_min}–{dmg_max}" if dmg_max > dmg_min else str(dmg_min)
        print(wrap(f"🩸 The jagged tusk opens a wound! "
                   f"{enemy.display_name} bleeds for {dmg_str} dmg/turn "
                   f"over {tusk_bleed} turn{'s' if tusk_bleed != 1 else ''}! "
                   f"(ignores defence)"))

    # --- Goblin War Blade: scaling bleed from stats table ---
    war_blade_turns = getattr(weapon, "bleed_turns", 0)
    if (war_blade_turns > 0 and actual > 0 and enemy.is_alive()
            and getattr(weapon, "name", "") == "Goblin War Blade"):
        dmg_min = getattr(weapon, "bleed_dmg_min", 1)
        dmg_max = getattr(weapon, "bleed_dmg_max", dmg_min)
        if not hasattr(enemy, "warrior_bleed_dots"):
            enemy.warrior_bleed_dots = []
        # Overwrite existing stack — blade reopens the same wound
        enemy.warrior_bleed_dots = [{
            "dmg_min":    dmg_min,
            "dmg_max":    dmg_max,
            "turns_left": war_blade_turns,
            "skip":       True,
        }]
        dmg_str = f"{dmg_min}–{dmg_max}" if dmg_max > dmg_min else str(dmg_min)
        print(wrap(f"🩸 The war blade opens a deep wound! "
                   f"{enemy.display_name} bleeds for {dmg_str} dmg/turn "
                   f"over {war_blade_turns} turn{'s' if war_blade_turns != 1 else ''}! "
                   f"(ignores defence)"))

    # --- Frost Sword: freeze chance + frost DoT (Winter Gear set piece) ---
    freeze_chance = getattr(weapon, "freeze_chance", 0.0)
    if (freeze_chance > 0 and actual > 0 and enemy.is_alive()
            and getattr(weapon, "name", "") == "Frost Sword"):

        # Frost DoT — half of WEAPON ATK only (not total damage), flat per tick
        # Player DoT is intentionally weaker than monster version (Frost Goblin
        # uses half of total attack damage).  Hero is new to frost channelling;
        # Arcane Proficiency boosts elemental DoTs as the hero trains.
        dot_turns = getattr(weapon, "frost_dot_turns", 1)
        max_dots  = getattr(weapon, "frost_max_dots", 1)
        wep_avg   = (getattr(weapon, "atk_min", 0)
                     + getattr(weapon, "atk_max", 0)) // 2
        base_dot  = max(1, wep_avg // 2)
        # Arcane Proficiency boosts elemental DoTs (frost/fire/acid/arcane)
        from combat_skills import _arcane_proficiency_multiplier
        arc_mult  = _arcane_proficiency_multiplier(warrior)
        dot_dmg   = max(1, int(base_dot * arc_mult))

        if not hasattr(enemy, "frost_dots"):
            enemy.frost_dots = []

        cur_dots = len(enemy.frost_dots)
        if cur_dots < max_dots:
            # Add new stack
            enemy.frost_dots.append({
                "current_dmg": dot_dmg,
                "turns_left":  dot_turns,
                "skip":        True,   # skip first tick (same turn as hit)
            })
            stack_num = cur_dots + 1
            if max_dots > 1:
                print(wrap(f"❄️ The frost blade bites deep! "
                           f"Frost DoT stack {stack_num}/{max_dots} applied! "
                           f"({dot_dmg} dmg/turn, {dot_turns} turns)"))
            else:
                print(wrap(f"❄️ The frost blade bites deep! "
                           f"Frost DoT applied! "
                           f"({dot_dmg} dmg/turn, {dot_turns} turns)"))
        else:
            # At cap — refresh shortest remaining stack
            shortest = min(enemy.frost_dots, key=lambda d: d["turns_left"])
            shortest["current_dmg"] = dot_dmg
            shortest["turns_left"]  = dot_turns
            shortest["skip"]        = True
            print(wrap(f"❄️ The frost blade bites deep! "
                       f"Frost DoT refreshed! "
                       f"({dot_dmg} dmg/turn, {dot_turns} turns)"))

        # Freeze chance — uses same anti-chain guard as other stuns
        if random.random() < freeze_chance:
            from shared import apply_turn_stop
            if not getattr(enemy, "turn_stop_chain_guard", False):
                apply_turn_stop(enemy, turns=1, reason="Frozen")
                print(wrap(f"🧊 {enemy.display_name} is FROZEN SOLID! "
                           f"(Loses next action)"))


def player_basic_attack(warrior, enemy, multiplier=1.0, use_accessory=False):
    """
    use_accessory=False → weapon attack (weapon bonus + procs, no elemental)
    use_accessory=True  → accessory attack (basic roll + elemental, no weapon bonus/procs)
    If only accessory equipped → forced True. If only weapon → forced False.
    """
    has_weapon    = warrior.get_weapon() is not None   # v0.6.16
    has_accessory = warrior.equipment.get("accessory") is not None
    if has_accessory and not has_weapon:
        use_accessory = True
    elif has_weapon and not has_accessory:
        use_accessory = False

    # --- Enchanted Seed Launcher: fires seed cascade as weapon attack ---
    # When the player attacks with a Seed Launcher equipped (main or off hand),
    # fire the seed cascade first (TRUE damage, ignores defence), then swing
    # the OTHER hand if it holds a weapon (dual wield combo).
    _launcher = None
    _launcher_slot = None
    for _slot in ("main_hand", "off_hand", "weapon"):
        _equip = warrior.equipment.get(_slot)
        if _equip and getattr(_equip, "name", "") == "Enchanted Seed Launcher":
            _launcher = _equip
            _launcher_slot = _slot
            break
    if _launcher and not use_accessory:
        from collectibles import SEED_LAUNCHER_STATS
        seed_min = getattr(_launcher, "seed_min_count", 1)
        seed_max = getattr(_launcher, "seed_max_count", 3)
        dmg_min  = getattr(_launcher, "seed_min_dmg", 1)
        dmg_max  = getattr(_launcher, "seed_max_dmg", 2)

        num_seeds = random.randint(seed_min, seed_max)
        total_seed_dmg = 0

        print(f"\n   🎃💥 SEED LAUNCHER FIRES!")
        for i in range(num_seeds):
            s_dmg = random.randint(dmg_min, dmg_max)
            total_seed_dmg += s_dmg
            print(f"      💥 Seed {i + 1} explodes for {s_dmg} true damage!")

        enemy.hp = max(0, enemy.hp - total_seed_dmg)
        print(f"      🎃 {num_seeds} seed{'s' if num_seeds != 1 else ''} hit! "
              f"{total_seed_dmg} true damage "
              f"(Enemy HP: {enemy.hp}/{enemy.max_hp})")
        log(f"  [SPECIAL] Seed Launcher — {total_seed_dmg} true damage ({num_seeds} seeds)")

        # --- Off-hand follow-up (dual wield combo) ---
        # If the other hand has a weapon, swing it after the seed cascade.
        off_hand_dmg = 0
        other_slot = "off_hand" if _launcher_slot == "main_hand" else "main_hand"
        other_weapon = warrior.equipment.get(other_slot)
        if other_weapon and getattr(other_weapon, "slot", None) == "weapon" and enemy.is_alive():
            dw_rank = warrior.skill_ranks.get("dual_wielder", 0)
            off_min, off_max = other_weapon.atk_min, other_weapon.atk_max
            off_roll = random.randint(off_min, off_max) if off_max >= off_min else off_min

            # Untrained dual wielder penalty
            if dw_rank == 0:
                off_roll = off_roll // 2

            # Dual wielder ATK% bonus (applied to off-hand only since seeds are separate)
            pct = {2: 0.10, 3: 0.15, 4: 0.20, 5: 0.25}.get(dw_rank, 0.0)
            if pct:
                off_roll = math.ceil(off_roll * (1 + pct))

            off_roll = max(0, off_roll)
            blocked = max(0, min(off_roll, getattr(enemy, "defence", 0)))
            off_hand_dmg = max(0, off_roll - blocked)

            enemy.hp = max(0, enemy.hp - off_hand_dmg)
            off_name = getattr(other_weapon, "name", "Off-hand")
            print(f"      ⚔️ {off_name} follow-up: {off_hand_dmg} damage! "
                  f"(Roll {off_roll}, Blocked {blocked}) "
                  f"(Enemy HP: {enemy.hp}/{enemy.max_hp})")
            log(f"  [DUAL WIELD] {off_name} — {off_hand_dmg} damage")

            # Fire off-hand weapon procs (bleed, blind, etc.)
            if off_hand_dmg > 0:
                _fire_weapon_native_procs(warrior, other_weapon, enemy, off_hand_dmg)

        total_combined = total_seed_dmg + off_hand_dmg
        return {
            "actual":      total_combined,
            "roll":        total_combined,
            "blocked":     0,
            "bonus_parts": "",
            "elem_tag":    "",
        }

    # 1) Roll — Session 19: dual-wielding now rolls main/off independently
    # and sums them; falls back to the normal single roll otherwise.
    roll = warrior_dual_wield_attack_roll(warrior)

    # v0.7.20 (Nathan's call): Brawl Master — 20% permanent ATK multiplier.
    # Applied to the final base roll so it scales with gear/stats/dual-wield.
    bm_mult = getattr(warrior, "brawl_master_atk_mult", 1.0)
    if bm_mult != 1.0:
        roll = max(1, int(roll * bm_mult))

    # Troubleshooting: show the main/off-hand split when debug_mode is on,
    # OR when the player opted into full combat detail at game start —
    # and this swing was actually a dual-wield roll (breakdown only gets
    # set inside warrior_dual_wield_attack_roll's two-weapon branch).
    if getattr(warrior, "debug_mode", False) or combat_core.COMBAT_DETAIL == "full":
        bd = getattr(warrior, "_last_dw_breakdown", None)
        if bd is not None:
            off_note = " (untrained, halved)" if bd["untrained_halved"] else ""
            pct_note = f" → +{int(bd['pct_applied']*100)}% rank bonus → {bd['pre_set_bonus_total']}" if bd["pct_applied"] else ""
            print(
                f"🗡️ DW split — main: {bd['main_roll']}  off: {bd['off_roll_applied']}{off_note}"
                f"  sum: {bd['pre_pct_total']}{pct_note}  →  final roll: {roll}"
            )
            warrior._last_dw_breakdown = None  # consumed, avoid stale reuse on non-DW hits

    # 2) Bonuses — suppress weapon equipment bonus when using accessory
    if use_accessory:
        saved_equip = warrior.equipment_bonus_damage
        warrior.equipment_bonus_damage = 0
    bonus_total, parts = get_damage_bonuses(warrior, "basic attack")
    bonus_parts = bonus_parts_to_text(parts)
    if use_accessory:
        warrior.equipment_bonus_damage = saved_equip

    # If other code expects this to be a NUMBER, keep it updated correctly:
    warrior.current_bonus_damage = parts.get("adrenaline", 0)

    # 3) Total + defence
    total = roll + bonus_total

    # v0.6.15 — BLIND FIX: basic attack previously ignored blind_turns entirely,
    # so the player could swing at full power on turn 2 of blind. Now unified
    # with Power Strike via blind_damage_multiplier() helper.
    blind_mult = 1.0
    if getattr(warrior, "blind_turns", 0) > 0:
        blind_mult = blind_damage_multiplier(warrior)
        if blind_mult < 1.0:
            pre_blind_total = total
            total = max(1, int(total * blind_mult))
            print(f"👁️ Blinded! Your swing lands at {int(blind_mult * 100)}% power. ({pre_blind_total} → {total})")

    if getattr(warrior, "chimera_weakened_turns", 0) > 0:
        weak_mult = chimera_weakened_multiplier(warrior)
        if weak_mult < 1.0:
            pre_weak_total = total
            total = max(1, int(total * weak_mult))
            print(f"😮‍💨 Still shaking it off! Your swing lands at {int(weak_mult * 100)}% power. ({pre_weak_total} → {total})")

    actual = enemy.apply_defence(total, attacker=warrior)

    # v0.8: Patronus shield damage reduction REMOVED — the passive 30% sponge
    # was making fights drag without adding strategic depth. Replaced by the
    # Smite meter system: shield still grants +6 DEF/+6 HP, but the threat
    # comes from Smite charging, not damage absorption.

    enemy.hp = max(0, enemy.hp - actual)

    # Exposed bonus: +1 true damage if enemy DEF is at -1
    if getattr(enemy, "psychic_exposed", False) and actual > 0:
        enemy.hp = max(0, enemy.hp - 1)
        actual += 1

    blocked = total - actual

    # 4) Build elemental tag BEFORE printing so it lands on the same line.
    acc      = warrior.equipment.get("accessory")
    elem_tag = ""

    if use_accessory and acc and getattr(acc, "element", None) and actual > 0 and enemy.is_alive():
        elem  = acc.element
        dmg   = acc.element_damage
        turns = acc.element_turns

        max_dots = getattr(acc, "element_max_dots", 1)
        if elem == "poison":
            cur_dots = len(getattr(enemy, "poison_dots", [])) + (1 if getattr(enemy, "poison_active", False) else 0)
            if max_dots <= 1:
                label = "refreshed" if getattr(enemy, "poison_active", False) else "applied"
                elem_tag = f"  ☠️ Poison {label}! ({dmg} dmg, {turns} turns)"
            else:
                new_count = min(cur_dots + 1, max_dots)
                elem_tag = f"  ☠️ Poison stack {new_count}/{max_dots}! ({dmg} dmg, {turns} turns)"
        elif elem == "fire":
            cur_stacks = len(getattr(enemy, "burns", []))
            if max_dots <= 1:
                label = "refreshed" if cur_stacks > 0 else "applied"
                elem_tag = f"  🔥 Burn {label}! ({dmg} dmg, {turns} turns)"
            else:
                new_count = min(cur_stacks + 1, max_dots)
                elem_tag = f"  🔥 Burn stack {new_count}/{max_dots}! ({dmg} dmg, {turns} turns)"
        elif elem == "acid":
            cur_stacks = len(getattr(enemy, "acid_stacks", []))
            restore = acc.element_restore
            erosion = getattr(acc, "element_erosion", 0)
            if erosion > 0:
                restore_txt = f"{dmg} acid dmg, -{erosion} DEF"
            else:
                restore_txt = f"{dmg} acid dmg"
            if max_dots <= 1:
                label = "refreshed" if cur_stacks > 0 else "applied"
                elem_tag = f"  🧪 Acid {label}! ({restore_txt}, {turns} turns)"
            else:
                new_count = min(cur_stacks + 1, max_dots)
                elem_tag = f"  🧪 Acid stack {new_count}/{max_dots}! ({restore_txt}, {turns} turns)"

    line_parts = [f"Roll {roll}"] + bonus_parts
    line = f"You attack {enemy.display_name} for {actual} damage! (" + " + ".join(line_parts) + ")"
    if blocked > 0:
        line += f"  [Blocked {blocked}]"
    print(wrap(line))
    if elem_tag:
        print(wrap(elem_tag.strip()))
    print(hp_line(enemy.display_name.title(), enemy.hp, enemy.max_hp, side="enemy"))

    # 5) Apply elemental effects AFTER printing
    if use_accessory and acc and getattr(acc, "element", None) and actual > 0 and enemy.is_alive():
        max_dots = getattr(acc, "element_max_dots", 1)
        if elem == "poison":
            if max_dots <= 1:
                # Single dot — always overwrite (reset timer)
                enemy.poison_active          = True
                enemy.poison_amount          = dmg
                enemy.poison_turns           = turns
                enemy.poison_skip_first_tick = True
            else:
                # Multi-dot rare+ sac — each use adds an independent dot up to cap.
                # When at cap, reapplying resets the oldest dot's timer.
                if not hasattr(enemy, "poison_dots"):
                    enemy.poison_dots = []
                if len(enemy.poison_dots) < max_dots:
                    enemy.poison_dots.append({"turns_left": turns, "dmg": dmg, "skip": True})
                else:
                    # At cap — refresh oldest dot
                    enemy.poison_dots[0] = {"turns_left": turns, "dmg": dmg, "skip": True}

        elif elem == "fire":
            if not hasattr(enemy, "burns"):
                enemy.burns       = []
                enemy.fire_stacks = 0
            if len(enemy.burns) < max_dots:
                # Room for a new stack — add it
                enemy.burns.append({"turns_left": turns, "bonus": dmg, "skip": True, "flat": True})
            else:
                # At cap — refresh oldest stack's timer
                enemy.burns[0] = {"turns_left": turns, "bonus": dmg, "skip": True, "flat": True}
            enemy.fire_stacks = len(enemy.burns)

        elif elem == "acid":
            restore  = acc.element_restore
            erosion  = getattr(acc, "element_erosion", 0)
            if not hasattr(enemy, "acid_stacks"):
                enemy.acid_stacks       = []
                enemy.acid_defence_loss = 0
            if len(enemy.acid_stacks) < max_dots:
                # Room for a new stack — add it
                enemy.acid_stacks.append({"turns_left": turns, "skip": True,
                                          "flat": True, "bonus": dmg, "restore_in": restore})
                # Apply immediate DEF erosion if this rarity has it (normal+)
                if erosion > 0:
                    enemy.acid_defence_loss = getattr(enemy, "acid_defence_loss", 0) + erosion
                    enemy.defence           = max(0, enemy.defence - erosion)
                    print(wrap(f"🧪 The acid eats into {enemy.display_name}'s armor! (-{erosion} DEF)"))
            else:
                # At cap — reset clock on existing stack (no extra erosion)
                enemy.acid_stacks[0] = {"turns_left": turns, "skip": True,
                                        "flat": True, "bonus": dmg, "restore_in": restore}

    # 5b) Weapon proc effects — paralyze (Goblin Shortbow)
    weapon = warrior.get_weapon()   # v0.6.16
    if not use_accessory and weapon and actual > 0 and enemy.is_alive():
        paralyze_chance    = getattr(weapon, "paralyze_chance", 0.0)
        paralyze_turns     = getattr(weapon, "paralyze_turns", 0)
        if paralyze_chance > 0 and not getattr(enemy, "skip_turns", 0) > 0:
            if random.random() < paralyze_chance:
                enemy.skip_turns = paralyze_turns
                print(wrap(f"⚡ The arrow finds a gap — {enemy.display_name} "
                           f"is PARALYZED for {paralyze_turns} turn{'s' if paralyze_turns != 1 else ''}!"))

    # 5c) Accessory proc effects — soul drain (Soul Pendant)
    if use_accessory and acc and actual > 0 and enemy.is_alive():
        drain_bonus    = getattr(acc, "drain_bonus", 0)
        drain_heal_min = getattr(acc, "drain_heal_min", 0)
        drain_heal_max = getattr(acc, "drain_heal_max", 0)
        if drain_bonus > 0:
            enemy.hp = max(0, enemy.hp - drain_bonus)
            heal_amount = random.randint(drain_heal_min, drain_heal_max)
            old_hp = warrior.hp
            warrior.hp = min(warrior.max_hp, warrior.hp + heal_amount)
            actual_heal = warrior.hp - old_hp
            print(wrap(f"💀 Soul Drain! +{drain_bonus} true damage to {enemy.display_name}. "
                       f"({enemy.display_name} HP: {enemy.hp}/{enemy.max_hp})"))
            if actual_heal > 0:
                print(wrap(f"💜 You absorb their life force and recover {actual_heal} HP! "
                           f"(Your HP: {warrior.hp}/{warrior.max_hp})"))

    # 5c-2) Accessory proc — Javelina Tusk bleed. Unlike Soul Pendant's drain
    # (only on a dedicated accessory attack), the tusk is worn passively and
    # procs on ANY landed hit per its item description, so this isn't gated
    # behind use_accessory.
    if acc and actual > 0 and enemy.is_alive():
        tusk_bleed = getattr(acc, "bleed_turns", 0)
        if tusk_bleed > 0:
            dmg_min = getattr(acc, "bleed_dmg_min", 1)
            dmg_max = getattr(acc, "bleed_dmg_max", dmg_min)
            existing = getattr(enemy, "bleed_turns", 0)
            if existing > 0:
                enemy.bleed_dmg_min = max(getattr(enemy, "bleed_dmg_min", dmg_min), dmg_min)
                enemy.bleed_dmg_max = max(getattr(enemy, "bleed_dmg_max", dmg_max), dmg_max)
                enemy.bleed_turns   = max(existing, tusk_bleed)
            else:
                enemy.bleed_turns   = tusk_bleed
                enemy.bleed_dmg_min = dmg_min
                enemy.bleed_dmg_max = dmg_max
            dmg_str = f"{dmg_min}–{dmg_max}" if dmg_max > dmg_min else str(dmg_min)
            print(wrap(f"🩸 The jagged tusk opens a wound! "
                       f"{enemy.display_name} bleeds for {dmg_str} dmg/turn "
                       f"over {tusk_bleed} turn{'s' if tusk_bleed != 1 else ''}! "
                       f"(ignores defence)"))
    
    # 5d) Charged Jagged Rock — passive charge fill on any hit that gets through defence
    # Pool fills by actual_damage * fill_rate (min 0.10). Each full charge:
    #   player +1 ATK (stacks with base_atk), current enemy -1 ATK/-1 DEF.
    # Resets at rest between rounds.
    if actual > 0 and enemy.is_alive() and _cjr_rock(warrior):
        changed = _cjr_absorb(warrior, enemy, actual)
        if changed:
            print(wrap(cjr_bar(warrior)))

    # 6) Weapon proc effects — only on weapon attacks
    weapon = warrior.get_weapon()   # v0.6.16
    if not use_accessory and weapon and actual > 0 and enemy.is_alive():

        # Main-hand weapon-native procs — unchanged behavior, just extracted
        # into a shared helper (Session 19) so off-hand can reuse it below.
        _fire_weapon_native_procs(warrior, weapon, enemy, actual)

        # --- Dual Wielder rank 5: off-hand gets a separate 50% chance to
        # also fire its own weapon-native procs. Main-hand above is always
        # unaffected by this — this is purely additive. Deliberately does
        # NOT re-roll Pack Hunter / Apex Predator (armor-set passives, not
        # weapon procs — they already fired once above) or socket procs
        # (left as a main-hand-only effect for now, not in scope here).
        if warrior.skill_ranks.get("dual_wielder", 0) >= 5:
            off_weapon = warrior.equipment.get("off_hand")
            is_off_weapon = (off_weapon is not None
                              and getattr(off_weapon, "slot", None) == "weapon")
            if is_off_weapon and random.random() < 0.50:
                _fire_weapon_native_procs(warrior, off_weapon, enemy, actual)

        # --- Pack Hunter / Apex Predator / socket procs continue below,
        # main-hand-only, exactly as before this change ---

        # --- v0.6.16: Pack Hunter passive — 50% chance to apply +3 bleed
        # for 2 turns when 4-piece Wolf-Hide set is worn. Stacks ADDITIVELY
        # with existing weapon bleed: +3 is added to existing tick rather
        # than creating a separate effect.
        try:
            from crafter import pack_hunter_active
            if (pack_hunter_active(warrior) and actual > 0 and enemy.is_alive()
                    and random.random() < 0.50):
                pack_dmg = 3
                pack_turns = 2

                if getattr(enemy, "bleed_turns", 0) > 0:
                    enemy.bleed_dmg_min += pack_dmg
                    enemy.bleed_dmg_max += pack_dmg
                    enemy.bleed_turns = max(enemy.bleed_turns, pack_turns)
                    print(wrap(f"🩸 Pack Hunter! Your fangs find the wound — bleed deepens "
                               f"(+{pack_dmg} dmg/turn, {enemy.bleed_turns} turns left)."))
                elif getattr(enemy, "warrior_bleed_dots", []):
                    for dot in enemy.warrior_bleed_dots:
                        dot["dmg_min"] += pack_dmg
                        dot["dmg_max"] += pack_dmg
                        dot["turns_left"] = max(dot["turns_left"], pack_turns)
                    print(wrap(f"🩸 Pack Hunter! The wound rips wider (+{pack_dmg} dmg/turn)."))
                else:
                    enemy.bleed_turns   = pack_turns
                    enemy.bleed_dmg_min = pack_dmg
                    enemy.bleed_dmg_max = pack_dmg
                    print(wrap(f"🩸 Pack Hunter! Your strike tears flesh — "
                               f"{enemy.display_name} bleeds ({pack_dmg} dmg/turn for "
                               f"{pack_turns} turns)."))
        except ImportError:
            pass

        # --- v0.6.16: Apex Predator passive — 5% lifesteal when 4-piece
        # Dire Wolf set is worn. Heals warrior for 5% of damage dealt,
        # minimum 1 if any damage landed. Respects max_overheal cap.
        try:
            from crafter import apex_predator_active
            if apex_predator_active(warrior) and actual > 0:
                lifesteal = max(1, int(actual * 0.05))
                if warrior.hp < warrior.max_overheal:
                    healed = min(lifesteal, warrior.max_overheal - warrior.hp)
                    warrior.hp += healed
                    print(wrap(f"🩸 Apex Predator! Your strike drinks the wound — "
                               f"+{healed} HP."))
        except ImportError:
            pass

        # --- v0.6.16: Socketed accessory procs.
        # Sockets fire AFTER weapon-native procs. Each socketed item applies
        # its effect independently at 75% effectiveness.
        try:
            from crafter import get_weapon_socket_procs
            if actual > 0 and enemy.is_alive() and weapon is not None:
                for proc in get_weapon_socket_procs(weapon):
                    if random.random() >= proc.get("chance", 1.0):
                        continue

                    if proc["type"] == "element":
                        # v0.7.18 FIX: this branch used to append dots to
                        # enemy.warrior_poison_dots / warrior_burn_dots /
                        # warrior_acid_dots — attribute names that exist
                        # NOWHERE else in the codebase. Nothing initialized
                        # them (so getattr returned None and we skipped) and
                        # nothing ticked them. Socketed Sacs have therefore
                        # never dealt element damage since sockets shipped in
                        # v0.6.16. Now applies through the SAME structures the
                        # worn-accessory path uses (poison_dots / burns /
                        # acid_stacks), which collect_dot_ticks already ticks.
                        elem = proc["element"]
                        if elem == "poison":
                            if not hasattr(enemy, "poison_dots"):
                                enemy.poison_dots = []
                            dot = {"turns_left": proc["turns"],
                                   "dmg": proc["damage"], "skip": True}
                            if len(enemy.poison_dots) < proc["max_dots"]:
                                enemy.poison_dots.append(dot)
                            else:
                                enemy.poison_dots[0] = dot  # at cap — refresh oldest
                            print(wrap(f"💎 Socketed {proc['source']} — "
                                       f"poison ({proc['damage']} dmg/turn for "
                                       f"{proc['turns']} turns)."))

                        elif elem == "fire":
                            if not hasattr(enemy, "burns"):
                                enemy.burns       = []
                                enemy.fire_stacks = 0
                            stack = {"turns_left": proc["turns"],
                                     "bonus": proc["damage"],
                                     "skip": True, "flat": True}
                            if len(enemy.burns) < proc["max_dots"]:
                                enemy.burns.append(stack)
                            else:
                                enemy.burns[0] = stack
                            enemy.fire_stacks = len(enemy.burns)
                            print(wrap(f"💎 Socketed {proc['source']} — "
                                       f"burn ({proc['damage']} dmg/turn for "
                                       f"{proc['turns']} turns)."))

                        elif elem == "acid":
                            if not hasattr(enemy, "acid_stacks"):
                                enemy.acid_stacks       = []
                                enemy.acid_defence_loss = 0
                            stack = {"turns_left": proc["turns"], "skip": True,
                                     "flat": True, "bonus": proc["damage"],
                                     "restore_in": proc.get("restore", 0)}
                            if len(enemy.acid_stacks) < proc["max_dots"]:
                                enemy.acid_stacks.append(stack)
                                erosion = proc.get("erosion", 0)
                                if erosion > 0:
                                    enemy.acid_defence_loss = getattr(enemy, "acid_defence_loss", 0) + erosion
                                    enemy.defence = max(0, enemy.defence - erosion)
                                    print(wrap(f"🧪 The socketed acid eats into "
                                               f"{enemy.display_name}'s armor! (-{erosion} DEF)"))
                            else:
                                enemy.acid_stacks[0] = stack  # at cap — refresh, no extra erosion
                            print(wrap(f"💎 Socketed {proc['source']} — "
                                       f"acid ({proc['damage']} dmg/turn for "
                                       f"{proc['turns']} turns)."))

                    elif proc["type"] == "bleed":
                        existing = getattr(enemy, "bleed_turns", 0)
                        if existing > 0:
                            enemy.bleed_dmg_min += proc["dmg_min"]
                            enemy.bleed_dmg_max += proc["dmg_max"]
                            enemy.bleed_turns = max(existing, proc["turns"])
                            print(wrap(f"💎 Socketed Tusk deepens the bleed."))
                        else:
                            enemy.bleed_turns = proc["turns"]
                            enemy.bleed_dmg_min = proc["dmg_min"]
                            enemy.bleed_dmg_max = proc["dmg_max"]
                            print(wrap(f"💎 Socketed Tusk — bleed "
                                       f"({proc['dmg_min']}-{proc['dmg_max']} dmg/turn, "
                                       f"{proc['turns']} turns)."))

                    elif proc["type"] == "drain":
                        bonus = proc["bonus"]
                        if bonus > 0:
                            extra = min(bonus, enemy.hp)
                            enemy.hp -= extra
                            heal = random.randint(proc["heal_min"], proc["heal_max"])
                            healed = min(heal, warrior.max_overheal - warrior.hp)
                            if healed > 0:
                                warrior.hp += healed
                            print(wrap(f"💎 Socketed Soul Pendant — drain "
                                       f"(+{extra} dmg, +{healed} HP)."))
        except ImportError:
            pass

    # 6b) Potion of Frost — +3 ice damage on each basic attack that lands.
    # Ice damage ignores DEF, reduced only by magic_resistance.
    # v0.8.17: lasts the entire fight (no charges). Clears in reset_between_rounds.
    if actual > 0 and enemy.is_alive() and getattr(warrior, "frost_potion_active", False):
        ice_raw = 3
        mr = getattr(enemy, "magic_resistance", 0)
        ice_actual = max(0, ice_raw - mr)
        if ice_actual > 0:
            enemy.hp = max(0, enemy.hp - ice_actual)
        mr_note = f" (MR blocked {mr})" if mr > 0 else ""
        print(f"❄️ Frost-coated blade! +{ice_actual} ice damage{mr_note}  "
              f"(Enemy HP: {enemy.hp}/{enemy.max_hp})")

    # 7) Berserk tick — natural berserk lasts the whole fight (no turn countdown).
    #    Trinket-triggered berserk (not berserk_natural) still counts down per hit.
    if getattr(warrior, "berserk_active", False) and not getattr(warrior, "berserk_natural", False):
        warrior.berserk_turns -= 1
        if warrior.berserk_turns <= 0:
            deactivate_berserk(warrior)
            print("💤 Your Berserk fury subsides...")

    return {
        "actual":      actual,
        "roll":        roll,
        "blocked":     blocked,
        "bonus_parts": bonus_parts,
        "elem_tag":    elem_tag.strip() if elem_tag else "",
    }







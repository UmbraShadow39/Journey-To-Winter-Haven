# combat_boss.py
# Boss encounters (Chimera, Patronus), Fallen Warrior moral choice,
# main battle()/battle_inner() loop, defence warp.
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
from equipment import equip_item, make_loot, RARITY_ORDER, inventory_menu, _make_weapon_core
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

from combat_core import (
    clear_all_status_effects, clear_rot,
    chimera_fury_add, try_death_defier,
    collect_dot_ticks, dot_math_breakdown,
    _xp_with_difficulty_mult,
    tick_war_cry, resolve_player_turn_stop,
    use_blood_frenzy_charm, tick_blood_frenzy_charm,
    _stone_absorb_charge, use_consumable_trinket,
    use_waterlogged_stone, offer_loot,
    rest_phase, reset_between_rounds,
    roll_fatigue_save, apply_entangle,
    use_potion_menu, chimera_passive_heal,
    deactivate_berserk,
    get_damage_bonuses, bonus_parts_to_text,
    monster_deal_damage, blind_damage_multiplier,
    chimera_weakened_multiplier,
    weak_defensive_block, solid_defensive_block,
    strong_defensive_block, full_defensive_block,
    get_ap_inflation, inflated_ap_cost,
    patronus_smite_add, apply_turn_stop,
    activate_death_defier, fmt_part, DMG_EMOJI,
    heal_percent, ap_percent, mana_percent,
    init_fatigue,
    DIFFICULTY_BOSS_MULT,
)
import combat_core  # for combat_core.DIFFICULTY, .show_end_summary, etc.

ALLOW_MONSTER_SELECT = False

from combat_skills import (
    heal, tick_iron_guard,
    defence_break, _tick_defence_break, _award_defence_break,
    war_cry,
)

from combat_attacks import (
    player_basic_attack, enemy_attack,
    warrior_attack_roll,
)


def _ensure_level_5_for_final_boss(warrior):
    """
    Safety net: a player who beat the Fallen Warrior at level 4 (or lower)
    gets bumped to level 5 before the final boss fires. Grants exactly the
    XP needed to push to 5, then lets animate_xp_results handle the level-up
    sequence normally — random buffs, stat/skill points, spend menu, etc.

    Design rule: players SHOULD hit 5 before the final boss but should NOT
    be 5 before the Fallen fight (level cap applies in arena). This catches
    edge cases where the arena XP didn't quite land them at 5.
    """
    if warrior.level >= 5:
        return  # already there, nothing to do

    # Calculate XP needed to reach level 5 from the current level
    # animate_xp_results handles xp_to_lvl scaling internally, so we just
    # need to grant a big enough chunk to cross every threshold up to 5.
    levels_to_gain = 5 - warrior.level
    xp_needed = 0
    projected_xp_to_lvl = warrior.xp_to_lvl
    projected_xp = warrior.xp

    for _ in range(levels_to_gain):
        # XP needed to clear the current bar
        xp_needed += max(0, int(projected_xp_to_lvl) - int(projected_xp))
        # Mirror the level_up scaling so the next bar size is right
        projected_xp_to_lvl = int(projected_xp_to_lvl * 1.75)
        projected_xp = 0

    if xp_needed <= 0:
        return

    print()
    print("=" * 50)
    print("  ⚜️  THE WEIGHT OF VICTORY")
    print("=" * 50)
    print(wrap(
        "The Fallen Warrior's strength settles into your bones. "
        "Hard-won. Earned. You feel yourself ready for what comes next."
    ))
    print()
    input("Press Enter...")
    animate_xp_results(warrior, xp_needed, spend_points_fn=combat_core.spend_points_menu)
    print()


def fallen_warrior_moral_choice(warrior, fallen=None):
    """
    Fires when Fallen Warrior is clamped to 1 HP.

    Order:
    1. Story scene — Fallen Warrior's last moments
    2. Beast Gods intervene — the choice
    3. Choice delivers killing blow (1 true damage → HP = 0)
    4. Weapon offered based on choice
    5. Champion of the Arena title awarded
    6. XP rewarded
    7. chimera_fight() or patronus_fight()

    Sets story_flag: "crushed_essence" or "returned_essence"
    """
    input("\nPress Enter to continue...")

    # --- The Fallen Warrior's last moments ---
    print("\n" + "═" * 50)
    print("   THE FALLEN WARRIOR'S LAST BREATH")
    print("═" * 50)
    print()
    print(wrap(
        "The Fallen Warrior collapses to the sand. You stand over him, "
        "blade still raised. The crowd is deafening."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "Then something shifts in his face. The rage drains away. "
        "His eyes — bloodshot, hollow, ancient — find yours."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "\"Please,\" he rasps. His hand reaches toward you, trembling. "
        "\"I don't want to kill anymore.\""
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "His eyes fill. Something behind them breaking open — not weakness. "
        "Recognition. Memory. The weight of a thousand fights he never chose."
    ))
    print()
    print(wrap(
        "\"So much death,\" he breathes. \"So much...\""
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "His chest barely moves. A shimmer rises from his body — dense, pulsing, "
        "ancient. His essence. It drifts toward you slowly, like it's waiting."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "A deep red light bleeds into the air around the Fallen Warrior's body — "
        "not fire, not blood. Something older. It pulses in slow, rhythmic draws, "
        "like breath. Like hunger."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "It flickers."
    ))
    print()
    print(wrap(
        "Just once. A stutter in the rhythm — like something interrupted it. "
        "The red light steadies again almost immediately."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "The shimmer of his essence begins to move. Not toward you. "
        "Upward. Pulled. Thin threads of light peel away from the mass of it, "
        "rising toward the overseer's box in long, slow ribbons."
    ))
    print()
    input("Press Enter...")
    print()
    print()
    print(wrap(
        "The red light deepens. The ribbons thicken. Whatever broke open "
        "in the Fallen Warrior in his final moments — the grief, the weight "
        "of it — the feed is drawing on all of it. More than usual. "
        "You can feel the hunger in it from where you stand."
    ))
    print()
    input("Press Enter...")

    # --- The Beast Gods intervene ---
    print()
    print("═" * 50)
    print()
    print(wrap(
        "The arena shudders. A voice — vast, layered, wrong — "
        "pours down from the overseer's box and fills the arena."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "\"DON'T LISTEN TO HIM, CHAMPION.\""
    ))
    print()
    print(wrap(
        "\"Return the essence to us. He is ours. He has always been ours. "
        "His weapon is yours to keep. And we will add gold — more than the arena "
        "owes you. Our blessing on every fight that follows.\""
    ))
    print()
    print(wrap(
        "The voice shifts. Smoother now. The way a hand might open "
        "rather than reach."
    ))
    print()
    print(wrap(
        "\"You have performed... remarkably. Even we did not anticipate "
        "a champion quite like you. The arena has not seen your kind in "
        "a very long time.\""
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "Their voice settles into your bones, smooth and unhurried. "
        "Every word coaxes you toward agreement, as if compliance were "
        "the only natural answer."
    ))
    print()
    print(wrap(
        "\"What do you do, adventurer?\""
    ))
    print()

    # --- The choice ---
    print("═" * 50)
    print()
    print("  1) Crush the essence — set him free")
    print("  2) Return the essence to the Beast Gods")
    print()

    while True:
        choice = combat_core._real_input("> ").strip()
        if choice == "1":
            # Good path
            warrior.story_flags.add("crushed_essence")

            print()
            print(wrap(
                "You close your fist around the essence. "
                "It resists for a moment — something ancient pushing back."
            ))
            print()
            input("Press Enter...")
            print()

            # --- Killing blow — crush delivers the final damage ---
            if fallen is not None:
                fallen.hp = 0
            print(wrap(
                "Then it gives. Not with violence. With relief. "
                "The light fractures, scatters, and is gone."
            ))
            print()
            print(wrap(
                "The Fallen Warrior's eyes find yours one last time. "
                "His lips move — barely. A whisper so faint you almost miss it."
            ))
            print()
            print(wrap(
                "\"...thank you.\""
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "He breathes his last. "
                "The arena goes dead silent. The overseers do not speak."
            ))
            print()
            print(wrap(
                "Somewhere far above you, something stirs. "
                "Something that has been watching far longer than the Beast Gods. "
                "It noticed what you just did."
            ))
            print()
            input("Press Enter...")
            print()

            # --- Champion of the Arena title ---
            print()
            print("=" * 45)
            print("🏆  TITLE UNLOCKED: Champion of the Arena!")
            print("=" * 45)
            print(wrap(
                "The crowd roars your name. Whatever comes next — "
                "you earned this."
            ))
            print()
            input("Press Enter to face what comes next...")
            reset_between_rounds(warrior, full_rest=True)
            animate_xp_results(warrior, 50, spend_points_fn=combat_core.spend_points_menu)

            # --- Weapon Core dropped — good path, pure form ---
            print(wrap(
                "The Fallen Warrior's weapon clatters to the sand beside you. "
                "Something pulses inside it — a core of pure energy, waiting to be shaped."
            ))
            print()
            weapon_core = _make_weapon_core(corrupted=False)
            if weapon_core:
                offer = combat_core._real_input("\nEquip the Weapon Core now? (y/n)\n> ").strip().lower()
                if offer == "y":
                    # v0.6.19: fall back to bag on equip cancel/block
                    if equip_item(warrior, weapon_core):
                        print(wrap(f"You equip the {weapon_core.name}."))
                    else:
                        warrior.inventory.append(weapon_core)
                        print(wrap(f"{weapon_core.name} saved to your bag instead."))
                else:
                    warrior.inventory.append(weapon_core)
                    print(wrap(f"You store the {weapon_core.name} in your bag."))
                print()

            # Level-5 safety net before final boss
            _ensure_level_5_for_final_boss(warrior)

            # Clear all status effects before final boss
            reset_between_rounds(warrior, full_rest=True)
            chimera_fight(warrior)
            return "good"

        elif choice == "2":
            # Evil path
            warrior.story_flags.add("returned_essence")

            print()
            print(wrap(
                "You reach out and let the essence flow past your fingers "
                "toward the overseer's box. It rises like smoke, eager."
            ))
            print()

            # --- Killing blow — returning the essence seals his fate ---
            if fallen is not None:
                fallen.hp = 0
            print(wrap(
                "The Fallen Warrior's eyes find yours as the essence leaves him. "
                "Something shifts in them — the hollow grief gone, replaced by something raw. "
                "His whole body tenses with a last surge of will."
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "He drags in one last breath — and on it, a deep, primal, rage-filled scream tears out of him and fills the arena —"
            ))
            print()
            print(wrap(
                "\"WHY!\""
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "The cry echoes off the stone walls long after his body goes still."
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "\"WELL CHOSEN, CHAMPION.\""
            ))
            print()
            print(wrap(
                "Coin hits the sand at your feet. More than the arena would have paid. "
                "You don't count it — you don't need to."
            ))
            gold_reward = 50
            award_gold(warrior, gold_reward)
            print(f"\n  🪙 +{gold_reward} gold from the Beast Gods. Total: {warrior.gold} gold.")
            print()
            print(wrap(
                "You don't look at where the essence went. "
                "You tell yourself that's wisdom."
            ))
            print()

            # --- Champion of the Arena title ---
            print("=" * 45)
            print("🏆  TITLE UNLOCKED: Champion of the Arena!")
            print("=" * 45)
            print(wrap(
                "The crowd roars your name. Whatever comes next — "
                "you earned this."
            ))
            print()
            input("Press Enter to face what comes next...")
            reset_between_rounds(warrior, full_rest=True)
            animate_xp_results(warrior, 50, spend_points_fn=combat_core.spend_points_menu)

            # --- Weapon Core dropped — evil path, corrupted form ---
            print(wrap(
                "The Fallen Warrior's weapon clatters to the sand. "
                "Something pulses inside it — but it's already changing, "
                "the Beast Gods' mark bleeding through the metal."
            ))
            print()
            weapon_core = _make_weapon_core(corrupted=True)
            if weapon_core:
                offer = combat_core._real_input("\nEquip the Weapon Core now? (y/n)\n> ").strip().lower()
                if offer == "y":
                    # v0.6.19: fall back to bag on equip cancel/block
                    if equip_item(warrior, weapon_core):
                        print(wrap(f"You equip the {weapon_core.name}."))
                    else:
                        warrior.inventory.append(weapon_core)
                        print(wrap(f"{weapon_core.name} saved to your bag instead."))
                else:
                    warrior.inventory.append(weapon_core)
                    print(wrap(f"You store the {weapon_core.name} in your bag."))
                print()

            # Level-5 safety net before final boss
            _ensure_level_5_for_final_boss(warrior)

            # Clear all status effects before final boss
            reset_between_rounds(warrior, full_rest=True)
            patronus_fight(warrior)
            return "evil"

        else:
            print("Enter 1 or 2.")






# v0.7.19: Nathan's call — a flat, path-and-difficulty-scaled ATK/HP boost
# awarded right after the path's climax fight (Chimera for good, Patronus
# for evil), separate from the Weapon Core and the Void/Sol Metal drop.
# Not meant to be game-breaking — just enough to keep the transition into
# the new path from feeling like a power dip. Good path gets more than
# evil (evil already got its edge on the Weapon Core — see WEAPON_CORE_*
# in equipment.py); this is intentionally NOT the same DEF/HP-vs-ATK/AP
# lean as the future Sol/Void armor set, just a flat "you made it" bump.
PATH_VICTORY_BOOST = {
    "good": {"noob": (4, 4), "warrior": (5, 5), "champion": (6, 6)},
    "evil": {"noob": (2, 2), "warrior": (3, 3), "champion": (4, 4)},
}


def _award_path_victory_boost(warrior, path):
    """
    Grant the flat post-climax ATK/HP boost (see PATH_VICTORY_BOOST above)
    and print a short confirmation line. path is "good" or "evil".
    """
    atk_boost, hp_boost = PATH_VICTORY_BOOST[path][combat_core.DIFFICULTY]
    warrior.min_atk  += atk_boost
    warrior.max_atk  += atk_boost
    warrior.max_hp   += hp_boost
    warrior.hp       += hp_boost
    print(wrap(f"You feel steadier — ATK +{atk_boost}, Max HP +{hp_boost}."))


def _apply_boss_difficulty(boss):
    """Apply difficulty multiplier to a boss monster. Min 1 on all stats."""
    mult = DIFFICULTY_BOSS_MULT.get(combat_core.DIFFICULTY, 1.20)
    if mult == 1.0:
        return boss
    boss.hp      = max(1, round(boss.hp      * mult))
    boss.max_hp  = boss.hp
    boss.min_atk = max(1, round(boss.min_atk * mult))
    boss.max_atk = max(boss.min_atk, round(boss.max_atk * mult))
    boss.defence = max(1, round(boss.defence * mult)) if boss.defence > 0 else 0
    return boss


def chimera_fight(warrior):
    """
    True final boss of the good path — Young Chimera.

    Win  → Chimera is vanquished. Chunk of Void Metal drops (raw, unusable
           until purified by the Solari).
           story_flag: "chimera_vanquished"

    Loss (rounds < 5) → Regular defeat. Player didn't last long enough.
           No intervention. Game over.

    Loss (rounds >= 5) → Player survived long enough to prove their worth.
           The mysterious figure freezes time and stabilises the player.
           story_flag: "chimera_alive" — son hunts it down 30 years later.
           No loot drops.
    """
    chimera = Young_Chimera()
    chimera = _apply_boss_difficulty(chimera)

    # --- Good path entry scene ---
    print("\n" + "═" * 50)
    print("   ⚠️  SOMETHING STIRS BELOW")
    print("═" * 50)
    print()
    print(wrap(
        "A deep, resonant roar rises from somewhere beneath the arena. "
        "The sand shudders. Then the pit drains — fast, like a drain unplugged — "
        "and the floor cracks open."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "The Young Chimera erupts from below in a burst of wings and fury, "
        "landing in the centre of the arena with enough force to kick sand "
        "across the walls. The crowd screams."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "Then — stillness. Not silence. Stillness. "
        "The noise doesn't stop, but it falls away from you. "
        "Time slows. Thickens. Stops."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "A figure stands before you. She wasn't there a moment ago. "
        "She has no face you can hold in your mind — only the impression "
        "of something ancient, patient, and watching."
    ))
    print()
    print(wrap(
        "She reaches out and touches your chest."
    ))
    print()
    input("Press Enter...")
    print()

    # Full heal, status clear, and temporary max AP boost
    warrior.hp     = warrior.max_hp
    warrior.max_ap += 2
    warrior.ap     = warrior.max_ap
    clear_all_status_effects(warrior)

    print(wrap(
        "Warmth floods through you — not the warmth of fire, "
        "but something older. Your wounds close. "
        "The exhaustion lifts. Your body hums with energy you haven't felt "
        "since before the first fight."
    ))
    print()
    print(f"  ✨ HP fully restored: {warrior.hp}/{warrior.max_hp}")
    print(f"  ✨ AP fully restored: {warrior.ap}/{warrior.max_ap}  (+2 max AP — the energy of the universe)")
    print(f"  ✨ All status effects cleared")
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "Time resumes with a snap. The crowd roars back into existence. "
        "The Chimera snarls across the sand."
    ))
    print()
    print(wrap(
        "And somewhere — close enough to be inside your own skull — "
        "a whisper."
    ))
    print()
    print(wrap(
        "\"We will meet again.\""
    ))
    print()
    # --- Oppressive Presence — if Chimera rolled Flayed One's move ---
    if chimera.chimera_tier3 == psychic_shred:
        warrior.min_atk = max(1, warrior.min_atk - 2)
        warrior.max_atk = max(1, warrior.max_atk - 2)
        warrior.defence = max(0, warrior.defence - 2)
        # Store base so cleanup can restore after fight
        warrior.chimera_presence_min_atk = warrior.min_atk + 2
        warrior.chimera_presence_max_atk = warrior.max_atk + 2
        warrior.chimera_presence_defence = warrior.defence + 2
        print(wrap(
            "😰 As the Chimera locks eyes with you, an oppressive psychic weight "
            "crushes down on your body. Your muscles seize. Your grip weakens."
        ))
        print(f"  ⬇️  ATK reduced by 2  |  DEF reduced by 2 (Oppressive Presence)")
        print()

    input(f"\nPress Enter to face the Young Chimera...")

    result = battle(warrior, chimera)

    # Always restore stats degraded by Chaos Breath
    _restore_chaos_breath_stats(warrior)

    # Restore Chimera oppressive presence debuff if it was applied
    if hasattr(warrior, "chimera_presence_min_atk"):
        warrior.min_atk = warrior.chimera_presence_min_atk
        warrior.max_atk = warrior.chimera_presence_max_atk
        warrior.defence = warrior.chimera_presence_defence
        del warrior.chimera_presence_min_atk
        del warrior.chimera_presence_max_atk
        del warrior.chimera_presence_defence

    cycles = getattr(chimera, "combat_cycles", 0)
    # v0.7.20 (Nathan's call): the intervention now gates on ROUNDS SURVIVED —
    # the number the player watches on screen — instead of combat_cycles.
    # combat_cycles only ticks at the END of the enemy's turn, so dying during
    # the boss's turn silently lost you that tick and could drop you under the
    # threshold despite reaching round 5+. `cycles` is still used for scoring.
    rounds_survived = max(getattr(chimera, "turns_survived", 0), cycles)

    if result:
        # -----------------------------------------------
        # VICTORY — Chimera vanquished, chaos, demo end
        # -----------------------------------------------
        warrior.story_flags.add("chimera_vanquished")

        print("\n" + "═" * 50)
        print("   🏆 THE CHIMERA FALLS")
        print("═" * 50)
        print()
        print(wrap(
            "The Young Chimera lets out a final, rattling cry and collapses. "
            "For a heartbeat the arena is completely still."
        ))
        print()
        input("Press Enter...")
        print()
        print(wrap(
            "Then it erupts."
        ))
        print()
        print(wrap(
            "The crowd surges. The walls shake. Something in the overseer's box "
            "is wrong — voices overlapping, discordant, rising in pitch. "
            "The Beast Gods did not expect this."
        ))
        print()
        input("Press Enter...")
        print()

        void_metal = make_loot("Young Chimera", monster_level=3)
        if void_metal:
            # v0.6.14: clear combat fatigue (lingering fight-only DEF mods)
            # even though this drop is no longer wearable — keeps fatigue
            # state consistent with the rest of the victory cleanup.
            warrior.fatigue_def_loss  = 0
            warrior.fatigue_save_tier = 0
            print(wrap(
                "Something dark rolls free from the Chimera's flank as it falls — "
                "not scale, not bone. A chunk of raw, restless metal that has no "
                "business existing on this side of the fight. It doesn't belong to "
                "you yet. Not until something older than the arena says otherwise."
            ))
            print(f"\n🎁 {void_metal.short_label()}")
            warrior.inventory.append(void_metal)
            print(wrap(f"You take the {void_metal.name}. It's cold, and it waits."))
            print()
            _award_path_victory_boost(warrior, "good")
            print()

        input("Press Enter...")
        print()
        print(wrap(
            "Then — a whisper. Silent. Inside your skull, not your ears."
        ))
        print()
        print(wrap(
            "\"Run. Before they regain their composure.\""
        ))
        print()
        input("Press Enter...")
        print()
        print(wrap(
            "You don't need to be told twice."
        ))
        print()
        input("Press Enter...")
        print()
        # v0.7.20 (Nathan's call): foreshadow the Game 1 -> Game 2 power reset.
        # Diegetic justification for the weapon returning to a max-tier-1 base
        # and regrowing via weapon points beyond the arena — the strength here
        # belonged to the arena, not the hero. No mechanics stated; flavour only.
        print(wrap(
            "As you run, the sword in your grip feels suddenly lighter — not "
            "broken, but quieter, as though the fury it carried was the arena's "
            "and never truly yours. Past these walls its edge will remember only "
            "what you teach it again. Whatever you were in here, you leave it in "
            "the sand."
        ))
        print()
        input("Press Enter...")
        print()

        # Award Guardian title — good path true ending
        print("═" * 50)
        print("🏅  TITLE UNLOCKED: Guardian!")
        print("═" * 50)
        print(wrap(
            "The mysterious figure's blessing lingers in your bones. "
            "You are something more than you were when you entered this arena."
        ))
        print()
        award_title_with_buff(warrior, "guardian")

        # v0.8.06: bestiary recording (was missing for boss kills)
        from bestiary import record_monster, check_bestiary_completion
        record_monster(chimera)
        check_bestiary_completion(warrior)

        # v0.6.08: record final-boss kill for per-fight score system
        # Note: Chimera victory awards NO gold — defying the Beast Gods means
        # you take nothing. Outcome multiplier (×2.1) compensates for this.
        record_fight_score(warrior, chimera, cycles)

        print()
        # End-of-run wrap-up — proper order: stats → score → combat log → leaderboard → demo close
        combat_core.show_end_summary(warrior)
        _final_score = show_run_score(warrior, outcome="chimera_victory")
        view_combat_log()
        display_at_end_of_run(warrior, _final_score or 0, outcome="chimera_victory")

        print("═" * 50)
        print()
        print(wrap(
            "Thank you for playing the Journey to Winter Haven demo."
        ))
        print()
        print(wrap(
            "More content coming soon."
        ))
        print()
        print("═" * 50)
        combat_core.prompt_play_again()  # v0.6.14: ask y/n instead of just closing
        return

    else:
        # -----------------------------------------------
        # DEFEAT — intervention check
        # -----------------------------------------------
        if rounds_survived < 5:
            # Didn't reach round 5 — no intervention
            print("\n" + "═" * 50)
            print("   💀 OVERWHELMED")
            print("═" * 50)
            print(wrap(
                "The Young Chimera stands over you, its breath hot against your face. "
                "You barely had time to understand what you were facing. "
                "It was never a fair fight."
            ))
            input("\nPress Enter to continue...")

        else:
            # Survived 4+ cycles — the mysterious figure intervenes again
            warrior.story_flags.add("chimera_alive")

            print("\n" + "═" * 50)
            print("   ✨ SHE RETURNS")
            print("═" * 50)
            print()
            print(wrap(
                "You hit the sand. The Chimera looms over you, "
                "chest heaving, ready to finish it."
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "Then — stillness. The same stillness as before. "
                "Time slows and stops. The Chimera freezes mid-snarl."
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "She is there again. The figure. Her hand finds your chest "
                "the same way it did before — steady, certain."
            ))
            print()
            print(wrap(
                "The warmth returns. Not as strong this time. "
                "But enough. Your wounds stabilise. The worst of it recedes."
            ))
            print()

            # Partial heal — stabilise, not full restore
            heal = max(1, warrior.max_hp // 3)
            warrior.hp = min(warrior.max_hp, warrior.hp + heal)
            # Clear all statuses — rot only cleared if Chimera drew rot_thrust
            _chimera_had_rot = (
                hasattr(chimera, "chimera_tier1") and
                getattr(chimera.chimera_tier1, "__name__", "") == "rot_thrust"
            )
            if not _chimera_had_rot:
                # Temporarily block rot clear — restore max_hp snapshot so clear_rot is a no-op
                _saved_rot_loss = getattr(warrior, "rot_max_hp_loss", 0)
                _saved_rot_base = getattr(warrior, "rot_base_max_hp", 0)
                warrior.rot_max_hp_loss = 0
                clear_all_status_effects(warrior)
                # Re-apply rot since Chimera didn't draw that move
                warrior.rot_max_hp_loss = _saved_rot_loss
                warrior.rot_base_max_hp = _saved_rot_base
                warrior.max_hp          = max(1, warrior.max_hp - _saved_rot_loss)
                warrior.max_overheal    = int(warrior.max_hp * 1.10)
            else:
                clear_all_status_effects(warrior)
                print(wrap("🟫 The figure's touch burns the rot away — your body remembers its true shape."))
            warrior.hp = min(warrior.max_hp, warrior.hp + heal)
            print(f"  ✨ Stabilised — HP restored to {warrior.hp}/{warrior.max_hp}")
            print(f"  ✨ All status effects cleared")
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "\"Go now,\" she says. Her voice is quieter than before. "
                "Strained. \"I am limited in how much I can intervene.\""
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "Time snaps back. The Chimera staggers — confused, disoriented. "
                "The arena gates are open."
            ))
            print()
            print(wrap(
                "You don't look back."
            ))
            input("\nPress Enter to continue...")

            # ----- Encouragement for survived-but-didn't-finish-the-fight -----
            # Player earned the intervention by surviving 4+ cycles. They didn't
            # land the kill, but they proved themselves. Give them a heroic
            # send-off that nudges toward a retry rather than a clean goodbye.
            space()
            print("─" * 50)
            print(wrap(
                "Well fought, warrior. You stood against something far older "
                "than the arena, and you survived. The figure's intervention "
                "saved your life — but the deeper victory is yours alone to claim.",
                WIDTH
            ))
            space()
            print(wrap(
                "The Chimera still draws breath, and so do you. "
                "The story isn't over. Care to try again?",
                WIDTH
            ))
            print("─" * 50)
            space()

        # End-of-run wrap-up — outcome depends on whether intervention saved them
        # rounds_survived >= 5 means the intervention narrative played
        chimera_outcome = "intervention" if rounds_survived >= 5 else "defeat"

        combat_core.show_end_summary(warrior)
        _final_score = show_run_score(warrior, outcome=chimera_outcome)
        view_combat_log()
        display_at_end_of_run(warrior, _final_score or 0, outcome=chimera_outcome)

        print("═" * 50)
        print()
        print(wrap(
            "Thank you for playing the Journey to Winter Haven demo."
        ))
        print()
        print(wrap(
            "More content coming soon."
        ))
        print()
        print("═" * 50)
        combat_core.prompt_play_again()  # v0.6.14: ask y/n instead of just closing

    # Strip the temporary max AP bonus granted before the fight
    warrior.max_ap = max(1, warrior.max_ap - 2)
    warrior.ap     = min(warrior.ap, warrior.max_ap)

    return result


def patronus_fight(warrior):
    """
    Evil path boss encounter — Patronus, Protector of Winter Haven.

    Triggered when player forces the Fallen Warrior to suffer.

    Win  → Patronus hits 0 HP. Death Defier fires — his ancient blood
           refuses to give out and he rises, shield gone. The Beast Gods
           surround the player in a stronger shield. Patronus strikes it,
           no effect. The Beast Gods banish him; he leaves the arena a
           shadow of what he was. Patronus survives in the world (to be
           hunted down later on the evil path) but the fight ENDS here.
           Chunk of Sol Metal drops (raw, unusable until corrupted by the
           Beast Gods).
           story_flag: "patronus_breastplate_dropped"
           Guardian of Winter Haven later uses a weaker replacement shield.

    Loss (rounds < 5) → Regular defeat. No intervention.

    Loss (rounds >= 5) → Beast Gods intervene — stronger shield, Patronus teleported out.
           story_flag: "patronus_intervention"
           Child later seeks out the shield.
    """
    patronus = Patronus()
    patronus = _apply_boss_difficulty(patronus)

    # --- Evil path entry scene ---
    print("\n" + "═" * 50)
    print("   ⚔️  A VOICE FROM ACROSS THE ARENA")
    print("═" * 50)
    print()
    print(wrap(
        "You pick up the Fallen Warrior's essence and walk toward "
        "the master of the arena. The gold is already at your feet. "
        "The crowd roars."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "\"VILE CREATURE.\""
    ))
    print()
    print(wrap(
        "The voice hits you — piercing the atmosphere of the arena. "
        "Deep. Certain. Furious. The crowd goes silent."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "A figure drops from the upper wall, landing in a crouch on the sand. "
        "He straightens slowly. Armoured. A shield on one arm, "
        "a weapon in the other. His eyes find yours across the arena floor."
    ))
    print()
    print(wrap(
        "\"I will not forgive such evil.\""
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "He takes one step forward — and stops. "
        "A barrier shimmers into existence around you, pale and crackling. "
        "A shield. Not yours."
    ))
    print()
    print(wrap(
        "\"GOOD CHOICE, CHAMPION.\""
    ))
    print()
    print(wrap(
        "The Beast Gods' voices curl through the air like smoke. "
        "Burning energy licks across your body — your wounds close, "
        "your exhaustion burns away."
    ))
    print()
    input("Press Enter...")
    print()

    # Full heal, status clear, and temporary max AP boost
    warrior.hp     = warrior.max_hp
    warrior.max_ap += 2
    warrior.ap     = warrior.max_ap
    clear_all_status_effects(warrior)

    print(f"  🔥 HP fully restored: {warrior.hp}/{warrior.max_hp}")
    print(f"  🔥 AP fully restored: {warrior.ap}/{warrior.max_ap}  (+2 max AP — the Beast Gods' favour burns through you)")
    print(f"  🔥 All status effects cleared")
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "Patronus strides forward. He swings once — not at you. "
        "At the shield."
    ))
    print()
    print(wrap(
        "It cracks. A spiderweb fracture runs across the barrier. "
        "The Beast Gods say nothing."
    ))
    print()
    input("Press Enter...")
    print()
    print(wrap(
        "Anger flashes in his eyes — not the cold fury of a soldier. "
        "Something rawer. Personal."
    ))
    print()
    print(wrap(
        "\"You die NOW.\""
    ))
    print()
    input("\nPress Enter to face Patronus...")

    try:
        result = battle(warrior, patronus)
    finally:
        # Always restore DEF reduced by Patronus Defence Break — even on crash/exception
        _restore_patronus_def(warrior)
        # Always restore DEF stripped by Patronus Smite
        if getattr(patronus, "smite_strip_active", False):
            warrior.defence += patronus.smite_def_stripped
            patronus.smite_strip_active = False
            patronus.smite_def_stripped = 0

    cycles = getattr(patronus, "combat_cycles", 0)
    # v0.7.20 (Nathan's call): gate the intervention on ROUNDS SURVIVED, not
    # combat_cycles — see the matching note in chimera_fight. Patronus is
    # charge-based, so his cycle count drifts furthest behind the on-screen
    # round number; dying to his turn (e.g. Double Strike) previously cost the
    # player the tick that would have earned the Beast Gods' intervention.
    rounds_survived = max(getattr(patronus, "turns_survived", 0), cycles)

    if result:
        # -----------------------------------------------
        # VICTORY — Patronus banished, disgrace, demo end
        # -----------------------------------------------
        warrior.story_flags.add("patronus_breastplate_dropped")

        print("\n" + "=" * 50)
        print("   ⚔️  PATRONUS BANISHED")
        print("=" * 50)
        print()
        print(wrap(
            "Patronus stands motionless on the sand. The shield around you "
            "fades. His weapon hangs at his side. The arena holds its breath."
        ))
        print()
        input("Press Enter...")
        print()
        print(wrap(
            "A piece of his armour breaks free and falls — heavy, final, "
            "ringing against the stone."
        ))
        print()
        input("Press Enter...")
        print()
        print(wrap(
            "\"YOU HAVE LOST.\""
        ))
        print()
        print(wrap(
            "The Beast Gods' voices fill the arena — cold, dismissive. "
            "Not angry. Worse than angry. Indifferent."
        ))
        print()
        print(wrap(
            "\"BE GONE.\""
        ))
        print()
        input("Press Enter...")
        print()
        print(wrap(
            "Patronus turns toward the gate."
        ))
        print()
        print(wrap(
            "And then — the air changes. The cold indifference is gone. "
            "What replaces it is colder."
        ))
        print()
        print(wrap(
            "\"YOU BIT THE HAND THAT FED YOU, PATRONUS.\""
        ))
        print()
        print(wrap(
            "He stops. He does not turn around."
        ))
        print()
        print(wrap(
            "\"YOUR TIME IS LIMITED. YOU WILL NOT LONG SURVIVE.\""
        ))
        print()
        print(wrap(
            "The words settle into the stone of the arena like a brand. "
            "Patronus's shoulders rise — once — then fall. He understands "
            "what has just been spoken over him. A century of protection, "
            "withdrawn in a single breath. He has been marked."
        ))
        print()
        input("Press Enter...")
        print()
        print(wrap(
            "He does not look back at the overseers' box. "
            "He does not look at the crowd."
        ))
        print()
        print(wrap(
            "He glances over his shoulder — just once — at you. "
            "Then he walks. Head down. Each step measured. "
            "A shadow of what he was."
        ))
        print()
        print(wrap(
            "The crowd does not cheer. They watch in silence as the Protector "
            "of Winter Haven leaves the arena in disgrace — and under sentence."
        ))
        print()
        input("Press Enter...")
        print()

        sol_metal = make_loot("Patronus", monster_level=5)
        if sol_metal:
            # v0.6.14: clear combat fatigue — kept for consistency with the
            # rest of the victory cleanup, even though this drop is no
            # longer wearable (see notes at the Chimera drop above).
            warrior.fatigue_def_loss  = 0
            warrior.fatigue_save_tier = 0
            print(wrap(
                "Light-forged metal lies where the breastplate should have been — "
                "torn loose, still faintly warm. It resists your grip, like it knows "
                "whose hands it was made for, and yours aren't them. Not yet. The "
                "Beast Gods will want their say in that first."
            ))
            print(f"\n🎁 {sol_metal.short_label()}")
            warrior.inventory.append(sol_metal)
            print(wrap(f"You take the {sol_metal.name}. It fights you the whole way into your bag."))
            print()
            _award_path_victory_boost(warrior, "evil")
            print()

        # v0.7.20 (Nathan's call): foreshadow the Game 1 -> Game 2 power reset.
        # Diegetic justification for the weapon returning to a max-tier-1 base
        # and regrowing via weapon points once the hero is marched out under the
        # Beast Gods' brand. No mechanics stated; flavour only.
        print(wrap(
            "They march you from the sand under the Beast Gods' brand, and "
            "somewhere between one step and the next the weight in your hand "
            "changes. The power the arena lent you was never yours to keep — "
            "beyond the gate the blade dulls, and what you carry out is only the "
            "promise of what it could become again. The Gods will decide how "
            "much of it you earn back."
        ))
        print()
        input("Press Enter...")
        print()

        # Award Dark Champion title — evil path true ending
        print("=" * 50)
        print("🏅  TITLE UNLOCKED: Dark Champion!")
        print("=" * 50)
        print(wrap(
            "The Beast Gods' mark is on you now. "
            "You feel their favour coursing through you — raw, hungry, powerful."
        ))
        print()
        award_title_with_buff(warrior, "dark_champion")

        # v0.6.08: Patronus victory gold reward — Beast Gods favour the evil path
        award_gold(warrior, 100)
        print(f"\n🪙 The Beast Gods leave +100 gold at your feet. Total: {warrior.gold} gold.")

        # v0.8.06: bestiary recording (was missing for boss kills)
        from bestiary import record_monster, check_bestiary_completion
        record_monster(patronus)
        check_bestiary_completion(warrior)

        # v0.6.08: record final-boss kill for per-fight score system
        # `cycles` is the boss-fight equivalent of turn_count
        record_fight_score(warrior, patronus, cycles)

        print()
        # End-of-run wrap-up — proper order: stats → score → combat log → leaderboard → demo close
        combat_core.show_end_summary(warrior)
        _final_score = show_run_score(warrior, outcome="patronus_victory")
        view_combat_log()
        display_at_end_of_run(warrior, _final_score or 0, outcome="patronus_victory")

        print("=" * 50)
        print()
        print(wrap(
            "Thank you for playing the Journey to Winter Haven demo."
        ))
        print()
        print(wrap(
            "More content coming soon."
        ))
        print()
        print("=" * 50)
        combat_core.prompt_play_again()  # v0.6.14: ask y/n instead of just closing
        return

    else:
        # -----------------------------------------------
        # DEFEAT — check if player proved themselves
        # -----------------------------------------------
        if rounds_survived < 5:
            print("\n" + "=" * 50)
            print("   💀 OVERWHELMED")
            print("=" * 50)
            print(wrap(
                "Patronus stands over you, unhurried. "
                "He has done this a hundred times. He will do it again."
            ))
            input("\nPress Enter to continue...")

        else:
            # Reached round 5+ — Beast Gods intervene, Patronus teleported out
            warrior.story_flags.add("patronus_intervention")

            print("\n" + "=" * 50)
            print("   🐍 THE BEAST GODS INTERVENE")
            print("=" * 50)
            print()
            print(wrap(
                "You fall to one knee. Patronus advances. "
                "His shield arm rises."
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "Then the air changes. A barrier erupts around you — "
                "not the cracked flicker from before. "
                "Something solid. Blinding. Patronus stops dead."
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "He swings at it. Full force. "
                "The shield doesn't crack. Doesn't even shudder."
            ))
            print()
            print(wrap(
                "\"ENOUGH.\""
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "The Beast Gods' voice fills the arena like pressure filling a sealed room. "
                "\"THIS ONE IS OUR PAWN. BE GONE.\""
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "Patronus doesn't move. For a moment he just stands there, "
                "chest heaving, staring at you through the barrier."
            ))
            print()
            print(wrap(
                "Then the air folds around him. He doesn't disappear — "
                "he's taken. Pulled. The arena floor where he stood "
                "is empty before you finish blinking."
            ))
            print()
            input("Press Enter...")
            print()
            print(wrap(
                "But you saw his eyes before he went. "
                "Not defeat. Not acceptance."
            ))
            print()
            print(wrap(
                "Rage. Pure and patient. The kind that keeps."
            ))
            print()
            print(wrap(
                "He will have his revenge."
            ))
            input("\nPress Enter to continue...")

            # ----- Encouragement for survived-but-didn't-finish-the-fight -----
            # Player earned the intervention by surviving 4+ cycles. They didn't
            # land the kill on Patronus, but they proved themselves to the
            # Beast Gods. Darker tone than Chimera's send-off, but still nudges
            # toward a retry.
            space()
            print("─" * 50)
            print(wrap(
                "Well fought, warrior. You did what no one in the arena thought "
                "possible — you bled the old protector and held your ground "
                "long enough for the Beast Gods themselves to take notice.",
                WIDTH
            ))
            space()
            print(wrap(
                "Patronus walks free, but so do you. He carries his rage. "
                "You carry the lesson. Care to try again?",
                WIDTH
            ))
            print("─" * 50)
            space()

        # End-of-run wrap-up — outcome depends on whether intervention saved them
        # rounds_survived >= 5 means the intervention narrative played
        patronus_outcome = "intervention" if rounds_survived >= 5 else "defeat"

        combat_core.show_end_summary(warrior)
        _final_score = show_run_score(warrior, outcome=patronus_outcome)
        view_combat_log()
        display_at_end_of_run(warrior, _final_score or 0, outcome=patronus_outcome)

        print("=" * 50)
        print()
        print(wrap(
            "Thank you for playing the Journey to Winter Haven demo."
        ))
        print()
        print(wrap(
            "More content coming soon."
        ))
        print()
        print("=" * 50)
        combat_core.prompt_play_again()  # v0.6.14: ask y/n instead of just closing

    # Strip the temporary max AP bonus granted before the fight
    warrior.max_ap = max(1, warrior.max_ap - 2)
    warrior.ap     = min(warrior.ap, warrior.max_ap)

    return result


def battle(warrior, enemy, skip_rest=False, round_num=0):
    """
    Wrapper that runs battle_inner and handles control-flow exceptions.
    Returns:
      True  -> warrior won
      False -> warrior lost
      "win" -> special tournament win condition (fallen warrior)
    """
    try:
        result = battle_inner(warrior, enemy, skip_rest=skip_rest, round_num=round_num)

        # battle_inner now always returns True, False, or "win".
        # This guard handles any unexpected None as a loss (should never fire).
        if result is None:
            print("[DEBUG] battle_inner returned None — treating as loss. Please report this!")
            return False

        return result

    except RestartException:
        # v0.8.01: re-raise so intro_story()'s handler creates a fresh
        # warrior and restarts cleanly.  Previously called intro_story()
        # directly with stale GAME_WARRIOR, causing chained exceptions.
        raise

    except QuickCombatException:
        # Dev shortcut ('!c' / '!combat') fallback while already in battle():
        # end the current fight as a loss. Real quick-combat routing happens
        # in the arena/story layer that raises this.
        return False

def update_defence_warp_after_enemy_turn(warrior):
    """
    Multi-turn armour destabilisation from Defence Warp.

    Phases:
      0 -> set defence to 0, move to phase 1
      1 -> set defence to 50% of original, move to phase 2
      2 -> restore full defence and clear state
    """
    phase = getattr(warrior, "defence_warp_phase", None)
    if phase is None:
        return

    if not warrior.is_alive():
        return

    orig = getattr(warrior, "defence_warp_original_defence", warrior.defence)

    if phase == 0:
        warrior.defence = 0
        warrior.defence_warp_phase = 1
        print(wrap("🛡️ Your defences collapse under the warped curse — you lose all defence!"))

    elif phase == 1:
        if orig > 0:
            half = max(1, orig // 2)
        else:
            half = 0
        warrior.defence = half
        warrior.defence_warp_phase = 2
        print(wrap("🛡️ Your defences begin to stabilise, partially restoring your defence."))

    elif phase == 2:
        warrior.defence = orig
        print(wrap("🛡️ Your defences fully stabilise — your defence returns to normal."))
        del warrior.defence_warp_phase
        if hasattr(warrior, "defence_warp_original_defence"):
            del warrior.defence_warp_original_defence


def battle_inner(warrior, enemy, skip_rest=False, round_num=0):
    global ALLOW_MONSTER_SELECT
    ALLOW_MONSTER_SELECT = True

    try:
        print(f"\n{warrior.name} enters the arena!")
        print(f"You face a {enemy.display_name}!")

        # Reset bonus action for every new opponent
        warrior.bonus_action_used = False

        # v0.6.21: reset per-fight scoring flags. These mirror berserk_used /
        # death_defier_used at their trigger sites but, unlike those, are
        # cleared at the START of every fight so record_fight_score only
        # awards the +20 / +50 bonuses for the fight they actually fired in.
        # (berserk_used / death_defier_used can't be used for this — they
        # carry across fights by design to gate re-triggering.)
        warrior.berserk_used_this_fight = False
        warrior.death_defier_used_this_fight = False

        # v0.8.05: Store enemy ref so in-combat consumables (Monster Candy)
        # can find their target via hero._current_enemy
        warrior._current_enemy = enemy

        # v0.8.17: Ring of Blizzard — charges are per-run, NOT per-fight.
        # 3 charges total for the entire run. No refill.
        # (Future: D&D-style long-rest recharge system)

        # Charismatic Speaker mastery — +15% ATK for the entire fight
        if "charismatic_speaker" in getattr(warrior, "titles", set()):
            bonus = max(1, math.ceil(warrior.max_atk * 0.15))
            warrior.min_atk += bonus
            warrior.max_atk += bonus
            warrior.charismatic_speaker_bonus = bonus  # stored so reset strips the exact amount
            print(wrap(f"🎤 Charismatic Speaker: Your presence surges — +{bonus} ATK for this fight! (15% of ATK)"))

        # Flayed One: starts with 1 charge — immediately apply ATK boost and player debuff
        if hasattr(enemy, "flayed_charges"):
            enemy.flayed_base_min_atk = enemy.min_atk
            enemy.flayed_base_max_atk = enemy.max_atk
            charges = enemy.flayed_charges  # = 1 at spawn
            enemy.min_atk = enemy.flayed_base_min_atk + charges
            enemy.max_atk = enemy.flayed_base_max_atk + charges
            print(wrap(
                f"🧠 {enemy.display_name}'s psychic aura is already pulsing — "
                f"you feel your body weaken before the fight even begins! "
                f"Your ATK and DEF are reduced by 1."
            ))
            # v0.7.17: route through the same incremental path used for
            # mid-fight charge gains, so there's one system of record and
            # cleanup always restores exactly what was applied — even if
            # the player picks up a stat point (e.g. Defence) mid-fight.
            _flayed_apply_player_debuff(enemy, warrior, charges, announce=False)

        log()
        log("=" * 40)
        log(f"BATTLE START: {warrior.name} vs {enemy.display_name}")
        try:
            log(f"  {warrior.name}  HP:{warrior.hp}/{warrior.max_hp}  ATK:{warrior.min_atk}-{warrior.max_atk}  DEF:{warrior.defence}")
            log(f"  {enemy.display_name}  HP:{enemy.hp}/{enemy.max_hp}  ATK:{enemy.min_atk}-{enemy.max_atk}  DEF:{getattr(enemy, 'defence', 0)}")
        except AttributeError as e:
            log(f"  (stat snapshot unavailable: {e})")
        log("=" * 40)
        reset_battle_stats()

        # Decide who starts
        # always_first flag: monster is guaranteed to strike first every fight
        if getattr(enemy, "always_first", False):
            warrior_turn = False
        else:
            warrior_turn = random.choice([True, False])
        player_turn_started = False

        if warrior_turn:
            warrior.current_bonus_damage = compute_adrenaline_bonus(warrior)
            print("You get the first move!")
            COMBAT_LOG.append(f"{warrior.name} gets the first move!")
            enemy_went_first = False
            
            # Show HUD immediately
            

        else:
            print(f"{enemy.display_name} makes the first move!")
            COMBAT_LOG.append(f"{enemy.display_name} makes the first move!")
            enemy_went_first = True

            # Enemy attacks immediately BEFORE the loop
            _eatk = enemy_attack(enemy, warrior)
            if _eatk:
                _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)

            # Update adrenaline/berserk from damage taken
            check_berserk_trigger(warrior)
            warrior.current_bonus_damage = compute_adrenaline_bonus(warrior)

            # 🔁 Apply any Defence Warp phase after this enemy turn
            update_defence_warp_after_enemy_turn(warrior)


            # After their opening strike, it becomes the warrior's turn
            warrior_turn = True
            player_turn_started = False


        # ==============================
        # MAIN COMBAT LOOP
        # ==============================
        # If the enemy went first (pre-loop attack already happened),
        # start turn_count at 2 so monster_ai_check doesn't re-trigger
        # the guaranteed turn-1 special on their first loop turn.
        turn_count = 2 if enemy_went_first else 1
        while warrior.is_alive() and enemy.is_alive():
            turn_spent = False
            # Reset per-turn Dealth Defier flag
        
            

            # ---------------------------------------
            # PLAYER TURN
            # ---------------------------------------
            if warrior_turn:
                log()
                log(f"--- Turn {turn_count}: {warrior.name}'s turn  (HP:{warrior.hp}/{warrior.max_hp}) ---")

                
                

                # ---------------------------------------
                # TURN STOP (stun/freeze/paralyze/etc.)
                # ---------------------------------------
                if not player_turn_started:
                    player_turn_started = True

                    # v0.6.14: Combat fatigue save (player side).
                    # Fires once per player turn after the threshold (10 for
                    # regular fights, 15 for bosses). Silent d20 vs escalating
                    # DC — pass = focus holds, fail = lose 1-2 DEF and tier
                    # resets. See roll_fatigue_save() for full mechanic.
                    roll_fatigue_save(warrior, turn_count, enemy, is_player=True)

                    # --- Blood Frenzy Charm: restore DEF + tick cooldown ---
                    tick_blood_frenzy_charm(warrior)

                    # --- GOBLIN DUST STAGE 1 (The only stage that skips a turn) ---
                    if getattr(warrior, "blind_type", "") == "goblin_dust" and warrior.blind_turns == 3:
                        # If we already skipped last turn (e.g. Paralyzed then Blinded)
                        if getattr(warrior, "last_turn_skipped", False):
                            print(wrap("\n🛡️ The Arena intervenes! You resist the blinding dust and stand your ground!"))
                            log("  [STATUS] Arena intervenes — blindness resisted (consecutive skip guard).")
                            warrior.is_blinded = False
                            warrior.blind_turns = 0
                            warrior.last_turn_skipped = False
                        else:
                            print(wrap("\n😵 You are completely blind! You swing wildly and miss your turn!"))
                            log("  [STATUS] BLINDED (goblin dust) — turn skipped.")
                            warrior.blind_turns -= 1
                            turn_spent = True
                            warrior.last_turn_skipped = True 
                            warrior_turn = False
                            player_turn_started = False
                            continue 

                    # --- OTHER TURN STOPS (Paralyze, Standard Blind, etc.) ---
                    elif resolve_player_turn_stop(warrior):
                        if getattr(warrior, "last_turn_skipped", False) and getattr(enemy, "name", "") != "Young Chimera":
                            print("\n🛡️ The Arena intervenes! You shake off the stun!")
                            log("  [STATUS] Arena intervenes — stun resisted (consecutive skip guard).")
                            # Clear the specific stop reason
                            warrior.is_blinded = False
                            warrior.is_paralyzed = False
                            warrior.paralyzed = False
                            warrior.last_turn_skipped = False
                            # Arena grants a free turn — fall through to let player act
                        elif getattr(warrior, "paralyzed", False) and warrior.skill_ranks.get("heal", 0) >= 4:
                            # Paralyzed + First Aid R4+ — player can choose to use it or struggle
                            heal_rank = warrior.skill_ranks.get("heal", 0)
                            print(f"\n🧊⚡ Your muscles seize up — you are PARALYZED!")
                            print(f"🩹 Your training kicks in... you might be able to fight through it.")
                            print(f"\n  1) Use First Aid (Rank {heal_rank}) — cure Paralyze")
                            print(f"  2) Struggle — lose your turn (Paralyze fades next turn)")
                            para_choice = input("\nChoice: ").strip()
                            if para_choice == "1":
                                result = heal(warrior, mode="combat")
                                if result:
                                    # First Aid cured it — clear turn stop so they don't lose next turn
                                    warrior.paralyzed = False
                                    warrior.turn_stop = 0
                                    warrior.turn_stop_reason = ""
                                    warrior.turn_stop_chain_guard = False
                                    warrior.last_turn_skipped = False
                                    log("  [STATUS] PARALYZED — player used First Aid (Rank {}) to cure it. Turn spent.".format(warrior.skill_ranks.get("heal", 0)))
                                    # First Aid used their action — end player turn
                                    warrior_turn = False
                                    player_turn_started = False
                                    continue
                                else:
                                    # Not enough AP or cancelled — fall through to struggle
                                    print("⚡ You can't break free in time — you lose your action!")
                                    log("  [STATUS] PARALYZED — First Aid failed/cancelled. Turn lost.")
                                    turn_spent = True
                                    warrior.last_turn_skipped = True
                                    warrior_turn = False
                                    player_turn_started = False
                                    continue
                            else:
                                # Struggle — paralyze fades via chain guard next turn
                                print("⚡ You grit your teeth and endure... the paralysis will fade!")
                                log("  [STATUS] PARALYZED — player chose to struggle. Turn lost.")
                                turn_spent = True
                                warrior.last_turn_skipped = True
                                warrior_turn = False
                                player_turn_started = False
                                continue
                        elif getattr(warrior, "is_blinded", False) and warrior.skill_ranks.get("heal", 0) >= 2:
                            # Blinded + First Aid R2+ — player can cure it
                            heal_rank = warrior.skill_ranks.get("heal", 0)
                            print(f"\n👁️ Your vision is gone — you are BLINDED!")
                            print(f"🩹 Your training kicks in... you might be able to treat this.")
                            print(f"\n  1) Use First Aid (Rank {heal_rank}) — cure Blind")
                            print(f"  2) Struggle — lose your turn (Blind fades eventually)")
                            blind_choice = input("\nChoice: ").strip()
                            if blind_choice == "1":
                                result = heal(warrior, mode="combat")
                                if result:
                                    warrior.is_blinded = False
                                    warrior.blind_turns = 0
                                    warrior.blind_long = False
                                    warrior.turn_stop = 0
                                    warrior.turn_stop_reason = ""
                                    warrior.turn_stop_chain_guard = False
                                    warrior.last_turn_skipped = False
                                    log(f"  [STATUS] BLINDED — player used First Aid (Rank {heal_rank}) to cure it. Turn spent.")
                                    warrior_turn = False
                                    player_turn_started = False
                                    continue
                                else:
                                    print("👁️ You can't treat your eyes in time — you lose your action!")
                                    log("  [STATUS] BLINDED — First Aid failed/cancelled. Turn lost.")
                                    turn_spent = True
                                    warrior.last_turn_skipped = True
                                    warrior_turn = False
                                    player_turn_started = False
                                    continue
                            else:
                                print("👁️ You endure the darkness... your vision may return.")
                                log("  [STATUS] BLINDED — player chose to struggle. Turn lost.")
                                turn_spent = True
                                warrior.last_turn_skipped = True
                                warrior_turn = False
                                player_turn_started = False
                                continue
                        else:
                            print(f"🧊⚡ Your muscles lock up — you're {warrior.turn_stop_reason.upper()} and lose your action!")
                            log(f"  [STATUS] {warrior.turn_stop_reason.upper()} — turn lost.")
                            warrior.last_turn_skipped = True
                            turn_spent = True
                            warrior_turn = False
                            player_turn_started = False
                            continue

                    # --- STAGE 2 & 3 SAFETY ---
                    # If we get here, it means we didn't skip. 
                    # We must reset last_turn_skipped so the Arena doesn't intervene LATER.
                    else:
                        warrior.last_turn_skipped = False
                    

                    # ==========================
                    # DOT TICKS (Poison + Burn + Acid) — unified
                    # ==========================
                    dot_total, dot_parts, dot_fades = collect_dot_ticks(warrior, is_player=True)

                    if dot_total > 0:
                        warrior.hp = max(0, warrior.hp - dot_total)

                        # ✅ Death Defier can trigger on DOT deaths (single place)
                        if warrior.hp <= 0:
                            try_death_defier(warrior, "dot", enemy=enemy)

                        dot_math_breakdown(warrior, dot_parts, tag="DOT")
                        _dot_breakdown = ", ".join(f"{n} {v}" for n, v in dot_parts)
                        log(f"  [DOT] {warrior.name} takes {dot_total} damage ({_dot_breakdown}). HP now: {warrior.hp}/{warrior.max_hp}")
                        log_dot(warrior.name, dot_total, is_player_target=True)
                        for _fade in dot_fades:
                            print(_fade)

                        # Lollipop Lick — Trickster heals from bleed damage
                        pending_heal = getattr(warrior, "_trickster_heal_pending", 0)
                        if pending_heal > 0 and enemy.is_alive():
                            overheal_cap = getattr(enemy, "max_overheal", int(enemy.max_hp * 1.5))
                            actual_heal = min(pending_heal, overheal_cap - enemy.hp)
                            if actual_heal > 0:
                                enemy.hp += actual_heal
                                oh_tag = " (overheal!)" if enemy.hp > enemy.max_hp else ""
                                print(f"      🍭 The Trickster licks its bloody lollipop! +{actual_heal} HP{oh_tag}!")
                                log(f"  [HEAL] Trickster Lollipop Lick — +{actual_heal} HP (from bleed)")
                            warrior._trickster_heal_pending = 0
                    if not warrior.is_alive():
                        print("You have succumbed to your wounds...")
                        log(f"  [DEATH] {warrior.name} killed by DoT (poison/burn/acid) on turn {turn_count}.")
                        # Check Chimera/Patronus intervention — DoT death on player turn
                        # still qualifies if enough cycles survived
                        if hasattr(enemy, "combat_cycles") and getattr(enemy, "combat_cycles", 0) >= 4:
                            log(f"  [RESULT] DEFEAT (DoT) — but {warrior.name} survived 4+ cycles.")
                            log_battle_summary(warrior.name, enemy.display_name, "DEFEAT", turn_count)
                            return False  # chimera_fight/patronus_fight checks cycles on False
                        log(f"  [RESULT] DEFEAT — {warrior.name} fell to status damage.")
                        log_battle_summary(warrior.name, enemy.display_name, "DEFEAT", turn_count)
                        return False




                    # (Arcane DoT ticks now handled by collect_dot_ticks above)

                    # ==========================
                    # 4) APPLY BLEED DAMAGE (1 turn only)
                    # ==========================
                    '''if warrior.bleed_turns > 0:
                        bleed_damage = 3
                        warrior.hp = max(0, warrior.hp - bleed_damage)

                        print(wrap(
                            "🩸 Blood drips from your wound. You take 3 bleed damage."
                        ))
                        print(f"❤️ Your HP is now {warrior.hp}/{warrior.max_hp}")

                        warrior.bleed_turns = 0'''
            
                
                # ==========================
                # 5) COMBAT MEDIC PASSIVE (First Aid rank 5 mastery)
                # ==========================
                if "combat_medic" in getattr(warrior, "titles", set()) and warrior.is_alive():
                    regen = max(1, int(warrior.max_hp * 0.10))
                    before = warrior.hp
                    warrior.hp = min(warrior.max_hp, warrior.hp + regen)
                    gained = warrior.hp - before
                    if gained > 0:
                        print(wrap(f"🩹 Combat Medic: You recover {gained} HP."))

                # ==========================
                # 5b) WINTER'S EMBRACE TICK (v0.8.08)
                # ==========================
                from collectibles import winters_embrace_tick
                winters_embrace_tick(warrior, enemy)
                # v0.8.17: If Winter's Embrace dealt the killing blow,
                # skip straight to victory instead of showing action menu.
                if not enemy.is_alive():
                    break

                # ==========================
                # 5c) SUGAR RUSH TICK (v0.8.04)
                # ==========================
                from collectibles import tick_sugar_rush
                tick_sugar_rush(warrior)

                # ==========================
                # 5c) NOB'S SECRET SAUCE TICK (v0.8.05)
                # ==========================
                if getattr(warrior, "nobs_sauce_turns", 0) > 0:
                    warrior.nobs_sauce_turns -= 1
                    if warrior.nobs_sauce_turns <= 0:
                        # Remove buffs
                        warrior.min_atk -= getattr(warrior, "nobs_sauce_min_boost", 0)
                        warrior.max_atk -= getattr(warrior, "nobs_sauce_atk_boost", 0)
                        warrior.defence -= 1
                        warrior.nobs_sauce_atk_boost = 0
                        warrior.nobs_sauce_min_boost = 0
                        print("🧪 Nob's Secret Sauce wears off.")
                    else:
                        print(f"🧪 Nob's Secret Sauce: {warrior.nobs_sauce_turns} turn(s) remaining.")

                # ==========================
                # 6) CHECK BERSERK TRIGGER
                # ==========================
                check_berserk_trigger(warrior)

                # ==========================
                # 7) ADRENALINE UPDATE
                # ==========================
                warrior.current_bonus_damage = compute_adrenaline_bonus(warrior)
                warrior.total_special = warrior.current_bonus_damage

                # ==========================
                # 7) SHOW UI
                # ==========================
                # Player is taking a real free action — clear post-paralyze
                # protection so the enemy can attempt to paralyze again after
                # this full turn cycle completes.
                if getattr(warrior, "post_paralyze_guard", False):
                    warrior.post_paralyze_guard = False
                warrior.show_game_stats(enemy=enemy)

                # ==========================
                # 8) INPUT + DEBUG + Monster Select COMMANDS
                # ==========================
                has_weapon    = warrior.get_weapon() is not None   # v0.6.16
                has_accessory = warrior.equipment.get("accessory") is not None
                trinket_item  = warrior.equipment.get("trinket")
                # Trinket counts as a combat-menu option if it uses charges (Waterlogged Stone)
                # or is a one-shot consumable (Trinket of Berserk).
                trinket_is_charge_based = trinket_item is not None and getattr(trinket_item, "stone_max_charges", 0) > 0
                trinket_is_consumable   = trinket_item is not None and getattr(trinket_item, "consume_on_use", False)
                trinket_is_charm        = trinket_item is not None and getattr(trinket_item, "charm_cooldown", 0) > 0
                has_trinket   = trinket_is_charge_based or trinket_is_consumable or trinket_is_charm
                trinket_charges = trinket_item.stone_charges if trinket_is_charge_based else 0
                trinket_max     = trinket_item.stone_max_charges if trinket_is_charge_based else 0
                # Build the menu label based on which type of trinket
                if trinket_is_charge_based:
                    trinket_label = f"Stone ({trinket_charges}/{trinket_max})"
                elif trinket_is_consumable:
                    trinket_label = f"Crush ({trinket_item.name})"
                elif trinket_is_charm:
                    cd_left = getattr(trinket_item, "charm_cd_left", 0)
                    trinket_label = "Blood Frenzy (Ready)" if cd_left <= 0 else f"Blood Frenzy (CD:{cd_left})"
                else:
                    trinket_label = ""

                # --- Build dynamic attack lines and slot numbers ---
                # Scenario A: both equipped  → 1) Weapon Attack  2) Accessory Attack  3) Special ...
                # Scenario B: accessory only → 1) Attack (Accessory Name)  2) Special ...
                # Scenario C: weapon only / neither → 1) Attack  2) Special ...
                # Trinket always appears before Potion if equipped
                # v0.8.06: Defend removed from main menu — Iron Guard is now
                # a ranked skill in the Special menu. Menu slots shift down by 1.
                if has_weapon and has_accessory:
                    acc_name      = warrior.equipment["accessory"].name
                    special_num   = "3"
                    if has_trinket:
                        trinket_num   = "4"
                        potion_num    = "5"
                        stats_num     = "6"
                        run_num       = "7"
                        valid_choices = ("1", "2", "3", "4", "5", "6", "7")
                        prompt = (
                            "Your move:\n"
                            f"1) Weapon Attack\n"
                            f"2) Accessory Attack ({acc_name})   "
                            f"{special_num}) Special   {trinket_num}) {trinket_label}   "
                            f"{potion_num}) Potion   {stats_num}) Stats   {run_num}) Run"
                        )
                    else:
                        trinket_num   = None
                        potion_num    = "4"
                        stats_num     = "5"
                        run_num       = "6"
                        valid_choices = ("1", "2", "3", "4", "5", "6")
                        prompt = (
                            "Your move:\n"
                            f"1) Weapon Attack\n"
                            f"2) Accessory Attack ({acc_name})   "
                            f"{special_num}) Special   {potion_num}) Potion   "
                            f"{stats_num}) Stats   {run_num}) Run"
                        )
                elif has_accessory and not has_weapon:
                    acc_name      = warrior.equipment["accessory"].name
                    special_num   = "2"
                    if has_trinket:
                        trinket_num   = "3"
                        potion_num    = "4"
                        stats_num     = "5"
                        run_num       = "6"
                        valid_choices = ("1", "2", "3", "4", "5", "6")
                        prompt = (
                            f"Your move:   1) Attack ({acc_name})   "
                            f"{special_num}) Special   {trinket_num}) {trinket_label}   "
                            f"{potion_num}) Potion   {stats_num}) Stats   {run_num}) Run"
                        )
                    else:
                        trinket_num   = None
                        potion_num    = "3"
                        stats_num     = "4"
                        run_num       = "5"
                        valid_choices = ("1", "2", "3", "4", "5")
                        prompt = (
                            f"Your move:   1) Attack ({acc_name})   "
                            f"{special_num}) Special   {potion_num}) Potion   "
                            f"{stats_num}) Stats   {run_num}) Run"
                        )
                else:
                    special_num   = "2"
                    if has_trinket:
                        trinket_num   = "3"
                        potion_num    = "4"
                        stats_num     = "5"
                        run_num       = "6"
                        valid_choices = ("1", "2", "3", "4", "5", "6")
                        prompt = (
                            f"Your move:   1) Attack   "
                            f"{special_num}) Special   {trinket_num}) {trinket_label}   "
                            f"{potion_num}) Potion   {stats_num}) Stats   {run_num}) Run"
                        )
                    else:
                        trinket_num   = None
                        potion_num    = "3"
                        stats_num     = "4"
                        run_num       = "5"
                        valid_choices = ("1", "2", "3", "4", "5")
                        prompt = (
                            f"Your move:   1) Attack   "
                            f"{special_num}) Special   {potion_num}) Potion   "
                            f"{stats_num}) Stats   {run_num}) Run"
                        )
                raw = input(prompt + "\n> ")

                handled, payload = combat_core.handle_monster_select_shortcut(
                    raw,
                    warrior=warrior,
                    in_combat=True
                )

                if handled:
                    if isinstance(payload, tuple) and payload[0] == "monster_select":
                        monster = payload[1]
                        print("\n⚔️ Combat Debug: Swapping to a custom monster!\n")
                        return battle_inner(warrior, monster)
                    # handled but cancelled or ran something else → re-prompt
                    continue

                # ----------------------------------------------------
                # 🧬 UNIVERSAL MONSTER SELECT (COMBAT VERSION)
                # ----------------------------------------------------
                if isinstance(raw, tuple) and raw[0] == "monster_select":
                    monster = raw[1]
                    if monster:
                        print("\n⚔️ Combat Debug: Swapping to a custom monster!\n")
                        return battle_inner(warrior, monster)  # restart combat vs new monster
                    # If cancelled, just re-prompt combat choices
                    continue

                # ----------------------------------------------------
                # From here on we expect a normal text input
                # ----------------------------------------------------
                if not isinstance(raw, str):
                    print("Invalid input, try again.")
                    continue

                cleaned = raw.strip().lower()

                # --- Developer shortcut: quit / pause (v0.6.19: ! prefix) ---
                if cleaned in ("!q", "!quit"):
                    print("\n🔄 Developer Shortcut: Quit / Pause triggered.")
                    raise RestartException


                # ----------------------------------------------------
                # Debug console shortcut (v0.6.19: ! prefix)
                # ----------------------------------------------------
                if cleaned == "!debug":
                    combat_core.debug_menu(warrior, enemy)
                    continue

                # Started with '!' but wasn't a known combat shortcut.
                # Bail before invalid-choice handler so the user gets a
                # useful message rather than "Invalid choice, try again."
                if cleaned.startswith("!"):
                    print(f"Unknown dev shortcut in combat: {raw}")
                    print("Available: !debug, !quit (or !q)")
                    continue

                # ----------------------------------------------------
                # Validate combat choices
                # ----------------------------------------------------
                if cleaned not in valid_choices:
                    print("Invalid choice, try again.")
                    continue

                choice = cleaned

                # ==========================
                # 9) PLAYER ACTIONS
                # ==========================

                # --- Stats and Run Away use dynamic slot numbers ---
                if choice == stats_num:
                    clear_screen()
                    warrior.show_combat_stats()
                    input("\nPress Enter...")
                    continue

                elif choice == run_num:
                    print(wrap(
                        "You turn your back on the crowd and attempt to flee the arena! "
                        "The crowd boos and you are shot in the back.", WIDTH))
                    space()
                    print(wrap(
                        "Death comes slowly. The arrow drips with lethal poison. "
                        "Five minutes of agony follow.", WIDTH))
                    space()
                    print(wrap(
                        "As you take your final breath, the monster shaman whispers:"
                        " 'You are not even worthy of resurrection.'", WIDTH))
                    warrior.hp = 0
                    warrior.death_reason = "ran away"
                    continue_text()

                    warrior.fate_titles.add("coward")
                    warrior.endings.add("Disgraced One")
                    # v0.6.11: Coward death now flows through normal end-of-run sequence
                    # so the player sees stats → score → combat log → leaderboard
                    # instead of an abrupt quit().
                    combat_core.show_end_summary(warrior)
                    _final_score = show_run_score(warrior, outcome="coward")
                    view_combat_log()
                    display_at_end_of_run(warrior, _final_score or 0, outcome="coward")
                    input("\nPress Enter to quit.")
                    quit()

                elif choice == "1":
                    # Choice 1 is always a weapon attack when weapon is equipped,
                    # or the only attack (accessory-only / bare-handed) otherwise.
                    use_acc = has_accessory and not has_weapon
                    reduction = 1.0
                    if warrior.is_blinded and getattr(warrior, "blind_type", "") == "goblin_dust":
                        if warrior.blind_turns == 2:
                            reduction = 0.50
                            print("👁️ Vision blurry... (50% power)")
                        elif warrior.blind_turns == 1:
                            reduction = 0.75
                            print("👁️ Vision clearing... (75% power)")
                    atk_type = "Accessory Attack" if use_acc else "Weapon Attack"
                    log(f"  [PLAYER] chose {atk_type}" + (f" (blind x{reduction})" if reduction < 1.0 else ""))
                    _atk = player_basic_attack(warrior, enemy, multiplier=reduction, use_accessory=use_acc)
                    if _atk:
                        log_attack(warrior.name, enemy.display_name, _atk["roll"], _atk["actual"], _atk["blocked"],
                                   bonus_parts=_atk.get("bonus_parts"), effect_tag=_atk.get("elem_tag", ""), is_player=True, is_special=False)
                        # Armor Piercer — -1 enemy DEF on every basic attack
                        if "armor_piercer" in getattr(warrior, "titles", set()):
                            if getattr(enemy, "defence", 0) > 0:
                                enemy.defence = max(0, enemy.defence - 1)
                                print(wrap(f"🪖 Armor Piercer: {enemy.display_name}'s defence reduced to {enemy.defence}!"))
                    # Speed potion double attack (v0.8.05)
                    if getattr(warrior, "speed_potion_active", False) and enemy.hp > 0:
                        warrior.speed_potion_active = False
                        space()
                        print("💨 Speed surge! You strike again!")
                        space()
                        _atk2 = player_basic_attack(warrior, enemy, multiplier=reduction, use_accessory=use_acc)
                        if _atk2:
                            log_attack(warrior.name, enemy.display_name, _atk2["roll"], _atk2["actual"], _atk2["blocked"],
                                       bonus_parts=_atk2.get("bonus_parts"), effect_tag=_atk2.get("elem_tag", ""), is_player=True, is_special=False)
                            if "armor_piercer" in getattr(warrior, "titles", set()):
                                if getattr(enemy, "defence", 0) > 0:
                                    enemy.defence = max(0, enemy.defence - 1)
                                    print(wrap(f"🪖 Armor Piercer: {enemy.display_name}'s defence reduced to {enemy.defence}!"))
                        log(f"  [SPEED POTION] second attack — {enemy.display_name} HP: {enemy.hp}/{enemy.max_hp}")
                    log(f"  [RESULT] {enemy.display_name} HP: {enemy.hp}/{enemy.max_hp}")
                    turn_spent = True

                elif choice == "2" and has_weapon and has_accessory:
                    # Both equipped → choice 2 is always the accessory attack
                    # ── VINE TOTEM ENTANGLE (v0.8.09) ──
                    _acc = warrior.equipment.get("accessory")
                    if _acc and getattr(_acc, "vine_charges", 0) > 0 and not getattr(enemy, "entangled", False):
                        _acc.vine_charges -= 1
                        print(f"\n   🎃 You squeeze the {_acc.name}!")
                        apply_entangle(enemy, _acc.vine_dc, _acc.vine_dmg, _acc.vine_max_turns)
                        print(f"       ({_acc.vine_charges}/{_acc.vine_max_charges} charges remaining)")
                        log(f"  [PLAYER] Used Vine Totem — {_acc.vine_charges}/{_acc.vine_max_charges} charges left")
                        turn_spent = True
                        continue

                    elif _acc and getattr(_acc, "vine_charges", 0) > 0 and getattr(enemy, "entangled", False):
                        print("\n   🌿 Your foe is already entangled!")
                        print("       The totem pulses but holds its charge.")
                        continue
                    elif _acc and getattr(_acc, "vine_max_charges", 0) > 0 and _acc.vine_charges <= 0:
                        print(f"\n   🎃 The {_acc.name} is spent — no charges remain.")
                        print("       You swing it as a blunt weapon instead!")
                        reduction = 1.0
                        if warrior.is_blinded and getattr(warrior, "blind_type", "") == "goblin_dust":
                            if warrior.blind_turns == 2:
                                reduction = 0.50
                                print("👁️ Vision blurry... (50% power)")
                            elif warrior.blind_turns == 1:
                                reduction = 0.75
                                print("👁️ Vision clearing... (75% power)")
                        log(f"  [PLAYER] chose Accessory Attack (Vine Totem empty)" + (f" (blind x{reduction})" if reduction < 1.0 else ""))
                        _atk = player_basic_attack(warrior, enemy, multiplier=reduction, use_accessory=True)
                        if _atk:
                            log_attack(warrior.name, enemy.display_name, _atk["roll"], _atk["actual"], _atk["blocked"],
                                       bonus_parts=_atk.get("bonus_parts"), effect_tag=_atk.get("elem_tag", ""), is_player=True, is_special=False)
                        turn_spent = True
                    else:
                        # Normal accessory attack (non-vine-totem accessory)
                        reduction = 1.0
                    if warrior.is_blinded and getattr(warrior, "blind_type", "") == "goblin_dust":
                        if warrior.blind_turns == 2:
                            reduction = 0.50
                            print("👁️ Vision blurry... (50% power)")
                        elif warrior.blind_turns == 1:
                            reduction = 0.75
                            print("👁️ Vision clearing... (75% power)")
                    log(f"  [PLAYER] chose Accessory Attack" + (f" (blind x{reduction})" if reduction < 1.0 else ""))
                    _atk = player_basic_attack(warrior, enemy, multiplier=reduction, use_accessory=True)
                    if _atk:
                        log_attack(warrior.name, enemy.display_name, _atk["roll"], _atk["actual"], _atk["blocked"],
                                   bonus_parts=_atk.get("bonus_parts"), effect_tag=_atk.get("elem_tag", ""), is_player=True, is_special=False)
                        # Armor Piercer — -1 enemy DEF on every basic attack
                        if "armor_piercer" in getattr(warrior, "titles", set()):
                            if getattr(enemy, "defence", 0) > 0:
                                enemy.defence = max(0, enemy.defence - 1)
                                print(wrap(f"🪖 Armor Piercer: {enemy.display_name}'s defence reduced to {enemy.defence}!"))
                    # Speed potion double attack (v0.8.05)
                    if getattr(warrior, "speed_potion_active", False) and enemy.hp > 0:
                        warrior.speed_potion_active = False
                        space()
                        print("💨 Speed surge! You strike again!")
                        space()
                        _atk2 = player_basic_attack(warrior, enemy, multiplier=reduction, use_accessory=True)
                        if _atk2:
                            log_attack(warrior.name, enemy.display_name, _atk2["roll"], _atk2["actual"], _atk2["blocked"],
                                       bonus_parts=_atk2.get("bonus_parts"), effect_tag=_atk2.get("elem_tag", ""), is_player=True, is_special=False)
                            if "armor_piercer" in getattr(warrior, "titles", set()):
                                if getattr(enemy, "defence", 0) > 0:
                                    enemy.defence = max(0, enemy.defence - 1)
                                    print(wrap(f"🪖 Armor Piercer: {enemy.display_name}'s defence reduced to {enemy.defence}!"))
                        log(f"  [SPEED POTION] second attack — {enemy.display_name} HP: {enemy.hp}/{enemy.max_hp}")
                    log(f"  [RESULT] {enemy.display_name} HP: {enemy.hp}/{enemy.max_hp}")
                    turn_spent = True

                elif choice == special_num:  # Special
                    log(f"  [PLAYER] chose Special Move")
                    used = skill_menu(warrior, enemy)
                    if used:
                        log(f"  [RESULT] {enemy.display_name} HP: {enemy.hp}/{enemy.max_hp}  |  {warrior.name} HP: {warrior.hp}/{warrior.max_hp}")
                        turn_spent = True

                elif choice == potion_num:
                    log(f"  [PLAYER] chose Potion")
                    used = use_potion_menu(warrior, in_combat=True)
                    if used == "bonus":
                        log(f"  [RESULT] {warrior.name} HP: {warrior.hp}/{warrior.max_hp} (bonus action — turn not spent)")
                        print(wrap("⚡ Bonus action used — you still have your turn!"))
                        continue  # turn NOT spent
                    elif used:
                        log(f"  [RESULT] {warrior.name} HP: {warrior.hp}/{warrior.max_hp}")
                        turn_spent = True
                    else:
                        continue

                elif trinket_num and choice == trinket_num:
                    if trinket_is_consumable:
                        # One-shot consumable trinket — currently Trinket of Berserk
                        log(f"  [PLAYER] crushed {trinket_item.name}")
                        used = use_consumable_trinket(warrior, trinket_item)
                        if used:
                            log(f"  [RESULT] {warrior.name} HP: {warrior.hp}/{warrior.max_hp}")
                            turn_spent = True
                        else:
                            continue
                    elif trinket_is_charm:
                        # Cooldown-based activatable trinket (Blood Frenzy Charm)
                        log(f"  [PLAYER] chose Blood Frenzy Charm")
                        used = use_blood_frenzy_charm(warrior, enemy)
                        if used:
                            log(f"  [RESULT] {enemy.display_name} HP: {enemy.hp}/{enemy.max_hp}")
                            turn_spent = True
                        else:
                            continue
                    else:
                        # Charge-based trinket (Waterlogged Stone)
                        log(f"  [PLAYER] chose Waterlogged Stone")
                        used = use_waterlogged_stone(warrior)
                        if used == "bonus":
                            log(f"  [RESULT] {warrior.name} AP: {warrior.ap}/{warrior.max_ap} (bonus action — turn not spent)")
                            print(wrap("⚡ Bonus action used — you still have your turn!"))
                            continue  # turn NOT spent
                        elif used:
                            log(f"  [RESULT] {warrior.name} AP: {warrior.ap}/{warrior.max_ap}")
                            turn_spent = True
                        else:
                            continue
                    

                # ==========================
                #  BLINDNESS TICK DOWN
                # ==========================
                if turn_spent and warrior.blind_turns > 0:

                    warrior.blind_turns -= 1

                    # When blindness ends
                    if warrior.blind_turns == 0 and warrior.blind_long:
                        print("✨ Your vision fully clears.")
                        warrior.blind_long = False

                # ==========================
                # 10) ENEMY DEATH CHECK
                # ==========================
                if not enemy.is_alive():
                    # --- Patronus Death Defier ---
                    # Lore: Patronus is a demi-god and cannot be killed outright.
                    # His ancient blood refuses to give out — he RISES, shield gone,
                    # intent on continuing. But the Beast Gods surround the player
                    # in a stronger shield. Patronus strikes it — no effect. Then
                    # the Beast Gods banish him. Mechanically: fight ENDS in victory.
                    # The disgrace exit cutscene runs in patronus_fight() after this.
                    if (enemy.name == "Patronus"
                            and getattr(enemy, "death_defier_active", False)
                            and not getattr(enemy, "death_defier_used", True)):
                        enemy.death_defier_used   = True
                        enemy.death_defier_active = False

                        # Strip shield — Beast Gods withdraw their favour
                        if getattr(enemy, "shield_equipped", False):
                            enemy.defence        = max(0, enemy.defence - Patronus.SHIELD_DEF_BONUS)
                            enemy.shield_equipped = False

                        # Reset Smite meter — revival resets divine power
                        enemy.smite_meter = 0
                        enemy.smite_overloading = False

                        print("\n" + "=" * 50)
                        print("   ⚡ DEATH DEFIER — ANCIENT BLOOD REFUSES")
                        print("=" * 50)
                        print(wrap(
                            "Patronus drops to the sand. The arena holds its breath. "
                            "Then — a pulse. Ancient blood refusing to give out. "
                            "He rises, slower, shield gone, but still standing."
                        ))
                        print()
                        input("Press Enter...")
                        print()
                        print(wrap(
                            "The air around you crackles. A shield — stronger than before, "
                            "denser, woven with the same burning energy that healed you — "
                            "blooms outward and wraps you completely. The Beast Gods speak "
                            "in your bones, not your ears."
                        ))
                        print()
                        print(wrap(
                            "\"HE WILL NOT TOUCH YOU.\""
                        ))
                        print()
                        input("Press Enter...")
                        print()
                        print(wrap(
                            "Patronus charges. He swings — a strike that would have "
                            "shattered stone a moment ago."
                        ))
                        print()
                        print(wrap(
                            "The shield does not move. The blow lands and dies against it "
                            "without a sound. His weapon arm drops. He looks at you "
                            "through the barrier, and something in his face goes still."
                        ))
                        print()
                        print(wrap(
                            "He understands. The Beast Gods are done with him."
                        ))
                        print()
                        log(f"  [DEATH DEFIER] Patronus rises but Beast Gods shield the player — his strike has no effect. Banishment follows.")
                        input("Press Enter...")
                        # Fall through — battle resolves as victory.
                        # patronus_fight() will run the banishment + disgrace exit cutscene.

                    # Reset defense
                    if hasattr(warrior, "original_defence"):
                        warrior.defence = warrior.original_defence
                        del warrior.original_defence

                    print(f"\nYou have defeated {enemy.display_name}!")
                    log(f"  [DEATH] {enemy.display_name} defeated by {warrior.name} on turn {turn_count}.")
                    award_gold(warrior, enemy.gold)
                    warrior.monster_essence.extend(enemy.essence)

                    # v0.6.08: record per-fight score (threat-based, with bonuses)
                    record_fight_score(warrior, enemy, turn_count)

                   

                    # v0.6.14: clear combat fatigue (and reset save tier) BEFORE
                    # the loot offer. Equipping armour while fatigue is still
                    # active means the effective DEF math momentarily looks
                    # weird (new base DEF minus old fatigue). Numerically it
                    # all comes out right after reset_between_rounds, but we
                    # match the defence_warp fix pattern and clear it here so
                    # there's no intermediate confusing state.
                    warrior.fatigue_def_loss  = 0
                    warrior.fatigue_save_tier = 0

                    # 1. LOOT DROP — skip for Fallen Warrior, Chimera, Patronus (handled in their own fight functions)
                    if enemy.name not in ("Fallen Warrior", "Young Chimera", "Patronus"):
                        loot = make_loot(enemy.name, monster_level=getattr(enemy, "level", 1), round_num=round_num)
                        if loot:
                            offer_loot(warrior, loot)

                    # 1a. HALLOWEEN DROP — seasonal gear from Halloween monsters
                    # Fires during October, OR any time for a Halloween monster
                    # (so debug-spawned Halloween fights always roll for drops)
                    try:
                        from collectibles import roll_halloween_drop, is_october, HALLOWEEN_DROPS
                        if is_october() or enemy.name in HALLOWEEN_DROPS:
                            halloween_loot = roll_halloween_drop(warrior, enemy.name)
                            if halloween_loot:
                                offer_loot(warrior, halloween_loot)
                    except ImportError:
                        pass

                    # 1a-ws. WINTER SOLSTICE DROP — seasonal gear from Dark Folklore monsters
                    # Fires during December, OR any time for a Winter Solstice monster
                    # (so debug-spawned fights always roll for drops)
                    try:
                        from collectibles import roll_winter_solstice_drop, is_december, WINTER_SOLSTICE_DROPS
                        if is_december() or enemy.name in WINTER_SOLSTICE_DROPS:
                            ws_loot = roll_winter_solstice_drop(
                                warrior, enemy.name,
                                monster_level=getattr(enemy, "level", 1),
                                round_num=round_num)
                            if ws_loot:
                                offer_loot(warrior, ws_loot)
                    except ImportError:
                        pass

                    # 1a-ii. WEREWOLF DEFEAT SCENE — after drop, before XP
                    if enemy.name == "Female Werewolf":
                        try:
                            from story import werewolf_defeat_scene
                            werewolf_defeat_scene(warrior)
                        except ImportError:
                            pass
                    # 1a-iii. HALLOWEEN CANDY — award candy for seasonal kills
                    try:
                        from collectibles import award_halloween_candy
                        candy_earned = award_halloween_candy(warrior, enemy)
                        if candy_earned > 0:
                            print(f"\n  🍬 +{candy_earned} candy! Total: {warrior.halloween_candy} candy.")
                    except ImportError:
                        pass
                    # 1a-iv. BLACKFROST SHARDS — award shards for winter seasonal kills
                    try:
                        from collectibles import award_blackfrost_shards
                        shards_earned = award_blackfrost_shards(warrior, enemy)
                        if shards_earned > 0:
                            print(f"\n  🖤 +{shards_earned} Blackfrost Shard{'s' if shards_earned != 1 else ''}! Total: {warrior.blackfrost_shards}")
                    except ImportError:
                        pass
                    # 1b. BESTIARY — record defeated monster (v0.8.04)
                    from bestiary import record_monster, check_bestiary_completion
                    record_monster(enemy)
                    check_bestiary_completion(warrior)

                    # 2. XP — skip for Fallen Warrior, Chimera, Patronus
                    if enemy.name not in ("Fallen Warrior", "Young Chimera", "Patronus"):
                        animate_xp_results(warrior, _xp_with_difficulty_mult(enemy.xp), spend_points_fn=combat_core.spend_points_menu)

                    # 3. BOSS/VICTORY CHECK
                    if enemy.name == "Fallen Warrior":
                        # Clamp to 1 HP — moral choice delivers the killing blow
                        enemy.hp = 1
                        _award_defence_break(warrior)

                        print("\n✨ The Fallen Warrior collapses to his knees, barely breathing...")
                        print(wrap(
                            "He is beaten. Broken. One blow away from the end. "
                            "The crowd holds its breath."
                        ))
                        input("\nPress Enter...")

                        # Moral choice fires — weapon offered, choice does killing blow, title awarded inside
                        fallen_warrior_moral_choice(warrior, fallen=enemy)

                        # Now finish him — enemy.hp already set to 0 inside moral choice

                        # Session 19 hotfix: this branch returns "win" directly
                        # and skips the "PAUSE AND REST" section below, which is
                        # where reset_between_rounds() normally fires. That meant
                        # any defence warp/erosion picked up mid-fight (Defence
                        # Warp, acid, etc.) carried uncorrected straight into the
                        # next round (e.g. Young Chimera). Same root cause as the
                        # v0.7.12 Defence Warp fix — just a second return path
                        # that fix didn't cover. Call it here too.
                        reset_between_rounds(warrior)
                        log(f"  [RESULT] VICTORY — {warrior.name} defeated the Fallen Warrior! (Champion ending)")
                        return "win"

                    # 4. PAUSE AND REST
                    log(f"  [RESULT] VICTORY — {warrior.name} defeated {enemy.display_name}. Final HP: {warrior.hp}/{warrior.max_hp}")
                    log_battle_summary(warrior.name, enemy.display_name, "VICTORY", turn_count)
                    if enemy.name not in ("Young Chimera", "Patronus"):
                        input("\nPress Enter to continue.")
                    if not skip_rest and enemy.name not in ("Young Chimera", "Patronus"):
                        rest_phase(warrior)

                    # reset_between_rounds handles all status clearing cleanly
                    reset_between_rounds(warrior)

                    # Award gold — Chimera pays nothing, Patronus handled post-tournament
                    if enemy.name not in ("Young Chimera", "Patronus"):
                        _gold_result = calculate_gold_reward(enemy, turn_count, warrior)
                        display_gold_earned(_gold_result)
                        award_pending_gold(warrior, _gold_result)

                    # Final bosses return immediately — their fight functions handle endings
                    if enemy.name in ("Young Chimera", "Patronus"):
                        return True

                    return True

        
            # ---------------------------------------
            # ENEMY TURN
            # ---------------------------------------
            
            else:
                log()
                log(f"--- Turn {turn_count}: {enemy.display_name}'s turn  (HP:{enemy.hp}/{enemy.max_hp}) ---")

                # v0.6.14: Combat fatigue save (monster side). Independent from
                # the player's save — both sides roll their own d20s. Fires
                # once per monster turn after the threshold (10 regular / 15 boss).
                roll_fatigue_save(enemy, turn_count, enemy, is_player=False)

                # Tick any DoT the player's accessory applied to the enemy.
                # collect_dot_ticks() already exists for the hero — we just
                # pass the enemy instead.  Same function, zero new code.
                enemy_dot, enemy_dot_parts, enemy_dot_fades = collect_dot_ticks(enemy)
                if enemy_dot > 0:
                    enemy.hp = max(0, enemy.hp - enemy_dot)
                    dot_math_breakdown(enemy, enemy_dot_parts, tag="Your DoT")
                    _edot_breakdown = ", ".join(f"{n} {v}" for n, v in enemy_dot_parts)
                    log(f"  [DOT] {enemy.display_name} takes {enemy_dot} damage ({_edot_breakdown}). HP now: {enemy.hp}/{enemy.max_hp}")
                    log_dot(enemy.display_name, enemy_dot, is_player_target=False)
                    for _fade in enemy_dot_fades:
                        print(_fade)
                    if not enemy.is_alive():
                        print(wrap(f"\n{enemy.display_name.title()} collapses from your damage over time!"))
                        log(f"  [DEATH] {enemy.display_name} killed by DoT on turn {turn_count}.")

                        # === FULL DEATH / LOOT BLOCK (mirrors the player-turn death block) ===
                        if hasattr(warrior, "original_defence"):
                            warrior.defence = warrior.original_defence
                            del warrior.original_defence

                        print(f"\nYou have defeated {enemy.display_name}!")
                        award_gold(warrior, enemy.gold)
                        warrior.monster_essence.extend(enemy.essence)

                        # v0.6.08: record per-fight score (threat-based, with bonuses)
                        record_fight_score(warrior, enemy, turn_count)

                        if enemy.name == "Fallen Warrior":
                            # Clamp to 1 — moral choice delivers the killing blow
                            enemy.hp = 1
                            _award_defence_break(warrior)
                            print("\n✨ The Fallen Warrior collapses to his knees, barely breathing...")
                            print(wrap(
                                "Your poison/burn finishes what your blade started. "
                                "He is one breath from the end."
                            ))
                            input("\nPress Enter...")
                            fallen_warrior_moral_choice(warrior, fallen=enemy)
                            log(f"  [RESULT] VICTORY — {warrior.name} defeated the Fallen Warrior via DoT! (Champion ending)")
                            return "win"

                        loot = make_loot(enemy.name, monster_level=getattr(enemy, "level", 1), round_num=round_num) if enemy.name not in ("Young Chimera", "Patronus") else None
                        # v0.6.14: clear combat fatigue before loot offer.
                        # Mirrors the player-turn death block — same rationale,
                        # see notes there.
                        warrior.fatigue_def_loss  = 0
                        warrior.fatigue_save_tier = 0
                        if loot:
                            offer_loot(warrior, loot)

                        # Halloween seasonal drop — DoT kill path
                        try:
                            from collectibles import roll_halloween_drop, is_october, HALLOWEEN_DROPS
                            if is_october() or enemy.name in HALLOWEEN_DROPS:
                                halloween_loot = roll_halloween_drop(warrior, enemy.name)
                                if halloween_loot:
                                    offer_loot(warrior, halloween_loot)
                        except ImportError:
                            pass

                        # Winter Solstice seasonal drop — DoT kill path
                        try:
                            from collectibles import roll_winter_solstice_drop, is_december, WINTER_SOLSTICE_DROPS
                            if is_december() or enemy.name in WINTER_SOLSTICE_DROPS:
                                ws_loot = roll_winter_solstice_drop(
                                    warrior, enemy.name,
                                    monster_level=getattr(enemy, "level", 1),
                                    round_num=round_num)
                                if ws_loot:
                                    offer_loot(warrior, ws_loot)
                        except ImportError:
                            pass

                        # Werewolf defeat scene — DoT kill path
                        if enemy.name == "Female Werewolf":
                            try:
                                from story import werewolf_defeat_scene
                                werewolf_defeat_scene(warrior)
                            except ImportError:
                                pass
                        # Halloween candy — DoT kill path
                        try:
                            from collectibles import award_halloween_candy
                            candy_earned = award_halloween_candy(warrior, enemy)
                            if candy_earned > 0:
                                print(f"\n  🍬 +{candy_earned} candy! Total: {warrior.halloween_candy} candy.")
                        except ImportError:
                            pass
                        # Blackfrost Shards — DoT kill path
                        try:
                            from collectibles import award_blackfrost_shards
                            shards_earned = award_blackfrost_shards(warrior, enemy)
                            if shards_earned > 0:
                                print(f"\n  🖤 +{shards_earned} Blackfrost Shard{'s' if shards_earned != 1 else ''}! Total: {warrior.blackfrost_shards}")
                        except ImportError:
                            pass
                        if enemy.name not in ("Young Chimera", "Patronus"):
                            animate_xp_results(warrior, _xp_with_difficulty_mult(enemy.xp), spend_points_fn=combat_core.spend_points_menu)

                        # v0.8.06: bestiary recording (was missing for DoT kills)
                        from bestiary import record_monster, check_bestiary_completion
                        record_monster(enemy)
                        check_bestiary_completion(warrior)

                        log(f"  [RESULT] VICTORY — {warrior.name} defeated {enemy.display_name} via DoT.")
                        log_battle_summary(warrior.name, enemy.display_name, "VICTORY", turn_count)

                        if enemy.name not in ("Young Chimera", "Patronus"):
                            input("\nPress Enter to continue.")
                        if not skip_rest and enemy.name not in ("Young Chimera", "Patronus"):
                            rest_phase(warrior)

                        # reset_between_rounds handles all status clearing cleanly
                        reset_between_rounds(warrior)

                        # Award gold — Chimera pays nothing, Patronus handled post-tournament
                        if enemy.name not in ("Young Chimera", "Patronus"):
                            _gold_result = calculate_gold_reward(enemy, turn_count, warrior)
                            display_gold_earned(_gold_result)
                            award_pending_gold(warrior, _gold_result)

                        return True

                # -----------------------------------------------
                # ENEMY PARALYZE CHECK  (applied by Goblin Shortbow weapon proc)
                # -----------------------------------------------
                # v0.7.18: the Defence Warp cooldown clear used to live here,
                # at the start of every enemy turn — but that ran BEFORE
                # fallen_warp_should_trigger's cooldown check, making the
                # guaranteed breather dead code. The trigger check itself now
                # consumes the cooldown (see monsters.py).

                # Reset stone charge flag — one charge per enemy turn max
                warrior._stone_charged_this_turn = False

                # Tick Defence Break duration down each enemy turn
                _tick_defence_break(enemy)

                enemy_blind = getattr(enemy, "blind_turns", 0)
                if getattr(enemy, "skip_turns", 0) > 0:
                    print(wrap(f"🧊⚡ {enemy.display_name.title()} is PARALYZED — they lose their action!"))
                    log(f"  [STATUS] {enemy.display_name} PARALYZED — turn skipped. ({enemy.skip_turns} turn(s) remaining)")
                    enemy.skip_turns -= 1
                    update_defence_warp_after_enemy_turn(warrior)
                    warrior_turn = True
                    player_turn_started = False
                    turn_spent = True
                    continue  # v0.7.19: was missing — enemy attacked after "PARALYZED" message
                # -----------------------------------------------
                # ENEMY BLIND CHECK  (applied by Goblin Dagger)
                # blind_turns 3 = lost turn | 2 = 50% dmg | 1 = 75% dmg
                # -----------------------------------------------
                elif enemy_blind > 0:
                    if enemy_blind == 3:
                        print(wrap(f"👁️ {enemy.display_name.title()} is blinded — they stumble and lose their action!"))
                        log(f"  [STATUS] {enemy.display_name} BLINDED — turn skipped.")
                        enemy.blind_turns -= 1
                        update_defence_warp_after_enemy_turn(warrior)
                        warrior_turn = True
                        player_turn_started = False
                        continue
                        

                    else:
                        # blind_turns 2 or 1: attack at reduced effectiveness
                        if enemy_blind == 2:
                            reduction = 0.50
                            print(wrap(f"👁️ {enemy.display_name.title()} is still blinded — attack at 50% power!"))
                        else:  # blind_turns == 1
                            reduction = 0.75
                            print(wrap(f"👁️ {enemy.display_name.title()} is nearly recovered — attack at 75% power!"))

                        # Scale enemy's attack roll for this turn only
                        original_max = enemy.max_atk
                        original_min = enemy.min_atk
                        enemy.max_atk = max(1, int(enemy.max_atk * reduction))
                        enemy.min_atk = max(1, int(enemy.min_atk * reduction))

                        if monster_ai_check(enemy, turn_count):
                            _smove_name = SPECIAL_MOVE_NAMES.get(getattr(enemy.special_move, "__name__", ""), "Special Move")
                            log(f"  [ENEMY] {enemy.display_name} uses {_smove_name} (blind x{reduction})")
                            _sdmg = enemy.special_move(enemy, warrior)
                            _stone_absorb_charge(warrior)
                            if _sdmg:
                                _sdmg_val = _sdmg["damage"] if isinstance(_sdmg, dict) else _sdmg
                                log_attack(enemy.display_name, warrior.name, _sdmg_val, _sdmg_val, 0,
                                           effect_tag=f"[{_smove_name}]", is_player=False)
                        else:
                            log(f"  [ENEMY] {enemy.display_name} attacks (blind x{reduction})")
                            _eatk = enemy_attack(enemy, warrior, resolve_special=False)
                            if _eatk:
                                _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                                log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)
                        log(f"  [RESULT] {warrior.name} HP: {warrior.hp}/{warrior.max_hp}")

                        enemy.max_atk = original_max
                        enemy.min_atk = original_min
                        enemy.blind_turns -= 1
                        if enemy.blind_turns == 0:
                            print(wrap(f"✨ {enemy.display_name.title()}'s vision fully clears."))

                else:
                    # --- Psychic Drown: flat ATK boost when locked out ---
                    # If drown is active and warrior can't afford cheapest move,
                    # enemy gets a flat +2 ATK this turn. Consistent penalty
                    # regardless of gap size — defence still applies normally.
                    drown_stacks = getattr(warrior, "drown_stacks", 0)
                    drown_gap_boost = 0
                    if drown_stacks > 0:
                        cheapest_cost = 1 + drown_stacks  # rank 1 + inflation
                        if warrior.ap < cheapest_cost:
                            drown_gap_boost = 2
                            enemy.min_atk += drown_gap_boost
                            enemy.max_atk += drown_gap_boost
                            print(wrap(
                                f"💧 The drowning pressure overwhelms you — "
                                f"{enemy.display_name} senses your weakness! "
                                f"(+{drown_gap_boost} ATK this turn)"
                            ))

                    # Fallen Warrior uses desperation-aware trigger; all others use tiered AI
                    if enemy.name == "Fallen Warrior":
                        should_special = fallen_warp_should_trigger(enemy, warrior)
                    else:
                        should_special = monster_ai_check(enemy, turn_count)

                    # Flayed One / Drowned One: always basic attacks, THEN 33% chance to also use special
                    if enemy.name in ("Flayed One", "Drowned One"):
                        log(f"  [ENEMY] {enemy.display_name} attacks")
                        # v0.8.12: snapshot Death Defier state before basic attack so
                        # the follow-up special is skipped if DD just saved the player.
                        # Same pattern as Young Chimera fury overload (v0.7.17).
                        _dd_used_before = getattr(warrior, "death_defier_used", False)
                        _eatk = enemy_attack(enemy, warrior, resolve_special=False)
                        if _eatk:
                            _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                            log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)
                        _dd_just_fired = (
                            not _dd_used_before
                            and getattr(warrior, "death_defier_used", False)
                        )
                        if warrior.is_alive() and not _dd_just_fired and monster_ai_check(enemy, turn_count):
                            _smove_name = SPECIAL_MOVE_NAMES.get(getattr(enemy.special_move, "__name__", ""), "Special Move")
                            log(f"  [ENEMY] {enemy.display_name} follows with {_smove_name}")
                            # v0.8.13: Drowned One / Flayed One follow-up nerf —
                            # special deals half the basic attack's damage when
                            # both fire in the same turn, preventing excessive
                            # burst from a non-boss enemy.
                            if enemy.name in ("Drowned One", "Flayed One") and _eatk:
                                _sdmg = enemy.special_move(enemy, warrior, followup_basic_dmg=_eatk)
                            else:
                                _sdmg = enemy.special_move(enemy, warrior)
                            _stone_absorb_charge(warrior)
                            if _sdmg:
                                _sdmg_val = _sdmg["damage"] if isinstance(_sdmg, dict) else _sdmg
                                log_attack(enemy.display_name, warrior.name, _sdmg_val, _sdmg_val, 0,
                                           effect_tag=f"[{_smove_name}]", is_player=False)
                            # v0.6.19: Death Defier check for the chained special.
                            # Basic attack above goes through enemy_attack (has its own check),
                            # but the follow-up special dispatches directly and bypasses it.
                            if warrior.hp <= 0:
                                try_death_defier(warrior, f"{enemy.name} {_smove_name}", enemy=enemy)
                    elif enemy.name == "Young Chimera":
                        # --- FURY OVERLOAD CHECK — fires before normal turn logic ---
                        if getattr(enemy, "chimera_fury_overloading", False):
                            print(wrap(
                                f"\n💥 THE YOUNG CHIMERA UNLEASHES ITS FURY!"
                            ))
                            # v0.7.17: snapshot before the basic attack so we can tell
                            # whether THIS hit is what just spent Death Defier — if so,
                            # the follow-up Surge below is skipped. Otherwise a single
                            # enemy turn could burn your one-time save on the basic
                            # attack and then kill you anyway with the Surge immediately
                            # after, with no turn in between to do anything about it.
                            _dd_used_before_fury = getattr(warrior, "death_defier_used", False)
                            # Basic attack first (normal defence applies)
                            _eatk = enemy_attack(enemy, warrior, resolve_special=False)
                            if _eatk:
                                _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                                log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)
                            _dd_just_fired_on_basic = (
                                not _dd_used_before_fury
                                and getattr(warrior, "death_defier_used", False)
                            )
                            # Then Chaos Breath as true damage (fury_triggered=True suppresses charge display)
                            # Capture actual damage so the combat log reports it correctly
                            # (was previously hardcoded to 0 — bug fixed v0.6.11)
                            _surge_fired = False
                            if warrior.is_alive() and not _dd_just_fired_on_basic:
                                _surge_fired = True
                                from monsters import chaos_breath as _ps
                                _surge_dmg = _ps(enemy, warrior, fury_triggered=True)
                                _surge_dmg = _surge_dmg if _surge_dmg is not None else 0
                                log_attack(enemy.display_name, warrior.name,
                                           _surge_dmg, _surge_dmg, 0,
                                           effect_tag="[Chaos Breath — Fury, true dmg]",
                                           is_player=False)
                                # If Surge killed the player, fire Death Defier
                                if warrior.hp <= 0:
                                    try_death_defier(warrior, f"{enemy.name} fury surge", enemy=enemy)
                            elif _dd_just_fired_on_basic:
                                print(wrap(
                                    "😮‍💨 Still reeling from cheating death, you brace against the "
                                    "follow-up surge — it doesn't come. The Chimera's fury passes."
                                ))
                                log(f"  [ENEMY] Young Chimera — Fury Overload: Surge withheld, Death Defier just fired on the basic attack.")
                            # Log overall fury outcome — only mention surge if it actually fired
                            if _surge_fired:
                                log(f"  [ENEMY] Young Chimera — Fury Overload: basic ATK + Chaos Breath")
                            elif not _dd_just_fired_on_basic:
                                log(f"  [ENEMY] Young Chimera — Fury Overload: basic ATK landed killing blow (Surge skipped)")
                            # Reset fury
                            enemy.chimera_fury_charge      = 0
                            enemy.chimera_fury_overloading = False
                        # Strict alternation — special then rest, repeat.
                        # Charge-based — no AP gating. should_special from monster_ai_check tier 5.
                        elif getattr(enemy, "chimera_used_special", False):
                            # Rest turn — basic attack only, no AP regen
                            log(f"  [ENEMY] Young Chimera rests — basic attack")
                            _eatk = enemy_attack(enemy, warrior, resolve_special=False)
                            if _eatk:
                                _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                                log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)
                            enemy.chimera_used_special = False
                        elif should_special and random.random() > 0.25:
                            # Special turn — 75% chance to fire, 25% basic attack feint
                            _sdmg = enemy.special_move(enemy, warrior)
                            _stone_absorb_charge(warrior)
                            # Read move name set by dispatcher after it chose
                            _smove_name = getattr(enemy, "chimera_last_move_name", "Special Move")
                            log(f"  [ENEMY] Young Chimera uses {_smove_name}")
                            if _sdmg:
                                _sdmg_val = _sdmg["damage"] if isinstance(_sdmg, dict) else _sdmg
                                log_attack(enemy.display_name, warrior.name, _sdmg_val, _sdmg_val, 0,
                                           effect_tag=f"[{_smove_name}]", is_player=False)
                            enemy.chimera_used_special = True
                            # v0.6.19: Death Defier check for Chimera's main special path.
                            # The Fury Overload path above already has this check (v0.6.11),
                            # but this regular special-turn path was missing it. Same class
                            # of bug as the generic _smove dispatcher.
                            if warrior.hp <= 0:
                                try_death_defier(warrior, f"{enemy.name} {_smove_name}", enemy=enemy)
                        else:
                            # 25% basic attack feint — retry special next turn
                            log(f"  [ENEMY] Young Chimera attacks")
                            _eatk = enemy_attack(enemy, warrior, resolve_special=False)
                            if _eatk:
                                _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                                log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)
                    elif enemy.name == "Patronus":
                        # Restore DEF from previous Smite if active
                        if getattr(enemy, "smite_strip_active", False):
                            restored = enemy.smite_def_stripped
                            warrior.defence += restored
                            enemy.smite_strip_active = False
                            enemy.smite_def_stripped = 0
                            if restored > 0:
                                print(wrap(f"  🛡️ Your defence returns. (+{restored} DEF)"))

                        # Tick buffs/debuffs each enemy turn
                        _tick_patronus_war_cry(enemy)
                        _tick_patronus_def_break(warrior)
                        # v0.6.15: passive First Aid trigger — fires once when
                        # HP first drops below 50%. Acts before action picker
                        # so the heal lands before any double-strike attempt.
                        _tick_patronus_passive_first_aid(enemy)

                        # Passive AP regen — only used for Power Charge (costs 2 AP)
                        enemy.ap = min(enemy.max_ap, enemy.ap + 1)

                        # --- SMITE OVERLOAD CHECK — fires before normal AI ---
                        if getattr(enemy, "smite_overloading", False):
                            log(f"  [ENEMY] Patronus unleashes DIVINE SMITE!")
                            _sdmg = patronus_smite(enemy, warrior)
                            if _sdmg:
                                log_attack("Patronus", warrior.name, _sdmg, _sdmg, 0,
                                           effect_tag="[Divine Smite — DEF ignored]", is_player=False)
                            _stone_absorb_charge(warrior)
                        else:
                            action = patronus_ai(enemy, warrior, turn_count)

                            if action == "war_cry":
                                log(f"  [ENEMY] Patronus uses War Cry")
                                patronus_war_cry(enemy)
                                COMBAT_LOG.append(f"  [EFFECT] Patronus War Cry — ATK buffed for next turns")
                                _stone_absorb_charge(warrior)
                            elif action == "double_strike":
                                log(f"  [ENEMY] Patronus uses Double Strike")
                                _sdmg = patronus_double_strike(enemy, warrior)
                                if _sdmg:
                                    log_attack("Patronus", warrior.name, _sdmg, _sdmg, 0,
                                               effect_tag="[Double Strike — 2 hits]", is_player=False)
                                _stone_absorb_charge(warrior)
                            elif action == "power_charge":
                                log(f"  [ENEMY] Patronus uses Power Charge")
                                _sdmg = patronus_power_charge(enemy, warrior)
                                if _sdmg:
                                    log_attack("Patronus", warrior.name, _sdmg, _sdmg, 0,
                                               effect_tag="[Power Charge — ATK buffed]", is_player=False)
                                _stone_absorb_charge(warrior)
                            elif action == "first_aid":
                                log(f"  [ENEMY] Patronus uses First Aid")
                                patronus_first_aid(enemy)
                                COMBAT_LOG.append(f"  [EFFECT] Patronus First Aid — HP restored")
                                _stone_absorb_charge(warrior)
                            elif action == "defence_break":
                                log(f"  [ENEMY] Patronus uses Defence Break")
                                _def_red = patronus_defence_break(enemy, warrior)
                                COMBAT_LOG.append(f"  [EFFECT] Patronus Defence Break — your DEF reduced by {_def_red}")
                                _stone_absorb_charge(warrior)
                            else:
                                log(f"  [ENEMY] Patronus attacks")
                                _eatk = enemy_attack(enemy, warrior, resolve_special=False)
                                if _eatk:
                                    _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                                    log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)
                        # v0.6.19: Death Defier check for Patronus damage-dealing actions
                        # (double_strike, power_charge, smite). The basic attack branch already
                        # routes through enemy_attack which has its own check, but the
                        # special actions bypass it — same class of bug as Fallen Warrior.
                        if warrior.hp <= 0:
                            try_death_defier(warrior, f"{enemy.name} smite" if getattr(enemy, "smite_overloading", False) else f"{enemy.name} {action}", enemy=enemy)
                    elif should_special:
                        _smove_name = SPECIAL_MOVE_NAMES.get(getattr(enemy.special_move, "__name__", ""), "Special Move")
                        log(f"  [ENEMY] {enemy.display_name} uses {_smove_name}")
                        _sdmg = enemy.special_move(enemy, warrior)
                        _stone_absorb_charge(warrior)
                        if _sdmg:
                            _sdmg_val = _sdmg["damage"] if isinstance(_sdmg, dict) else _sdmg
                            log_attack(enemy.display_name, warrior.name, _sdmg_val, _sdmg_val, 0,
                                       effect_tag=f"[{_smove_name}]", is_player=False)
                        # v0.6.19: Death Defier check for special-move dispatch path.
                        # The enemy_attack() function has its own check for the basic-attack
                        # path, but specials dispatched here bypass it — that's how a tester
                        # died to Fallen Warrior's Defence Warp with River Spirit primed.
                        # Mirrors the Chimera Fury Surge fix from v0.6.11 changelog.
                        if warrior.hp <= 0:
                            try_death_defier(warrior, f"{enemy.name} special", enemy=enemy)
                    else:
                        log(f"  [ENEMY] {enemy.display_name} attacks")
                        _eatk = enemy_attack(enemy, warrior, resolve_special=False)
                        if _eatk:
                            _eroll = _eatk + max(0, getattr(warrior, "defence", 0))
                            log_attack(enemy.display_name, warrior.name, _eroll, _eatk, _eroll - _eatk, is_player=False)
                    log(f"  [RESULT] {warrior.name} HP: {warrior.hp}/{warrior.max_hp}")

                    # Restore drown gap boost after attack
                    if drown_gap_boost > 0:
                        enemy.min_atk -= drown_gap_boost
                        enemy.max_atk -= drown_gap_boost

                turn_spent = True

                if not warrior.is_alive():
                    print("\nYou collapse as the arena roars...")
                    log(f"  [DEATH] {warrior.name} was killed by {enemy.display_name} on turn {turn_count}.")
                    log(f"  [RESULT] DEFEAT — {warrior.name} fell to {enemy.display_name}.")
                    log_battle_summary(warrior.name, enemy.display_name, "DEFEAT", turn_count)
                    # End-of-run wrap-up (stats, score, combat log, thanks for playing)
                    # is handled by arena_battle's death block — single source of truth.
                    return False

                # Multi-turn defence effects from Fallen's Defence Warp
                update_defence_warp_after_enemy_turn(warrior)

                
        

            # ---------------------------------------
            # END OF TURN: advance turn if an action happened
            # ---------------------------------------
            if turn_spent:
                # Tick War Cry and Iron Guard ONLY after a PLAYER action
                if warrior_turn:
                    tick_war_cry(warrior)
                    tick_iron_guard(warrior)
                    turn_count += 1
                    # Store turn count for chimera divine intervention check
                    # (updated here so both player and enemy turns count)
                    enemy.turns_survived = turn_count
                else:
                    # Enemy turn just completed — increment cycle counter if tracking
                    if hasattr(enemy, "combat_cycles"):
                        enemy.combat_cycles += 1

                    # Chimera passive fury build — +10% per full round of combat,
                    # stacked on top of any ranked-skill bonuses the player
                    # contributed during their turn. Caps at 100. Triggers the
                    # overload warning the same way chimera_fury_add() does.
                    if enemy.name == "Young Chimera" and not enemy.chimera_fury_overloading:
                        gain = 10
                        enemy.chimera_fury_charge = min(100, enemy.chimera_fury_charge + gain)
                        bar_filled = int(enemy.chimera_fury_charge / 10)
                        bar = "█" * bar_filled + "░" * (10 - bar_filled)
                        print(wrap(
                            f"⚡ Chimera Fury: [{bar}] {enemy.chimera_fury_charge}%  "
                            f"(+{gain} from a full round of combat)"
                        ))
                        if enemy.chimera_fury_charge >= 100 and not enemy.chimera_fury_overloading:
                            enemy.chimera_fury_overloading = True
                            print(wrap(
                                f"\n🔴 THE YOUNG CHIMERA IS OVERLOADING! "
                                f"It has absorbed your power — brace yourself!"
                            ))

                    # Patronus passive smite build — +10% per full round of combat,
                    # stacked on top of any ranked-skill bonuses the player
                    # contributed during their turn.
                    if enemy.name == "Patronus" and not getattr(enemy, "smite_overloading", False):
                        gain = 10
                        enemy.smite_meter = min(100, enemy.smite_meter + gain)
                        bar_filled = int(enemy.smite_meter / 10)
                        bar = "█" * bar_filled + "░" * (10 - bar_filled)
                        print(wrap(
                            f"🔥 Patronus Smite: [{bar}] {enemy.smite_meter}%  "
                            f"(+{gain} from a full round of combat)"
                        ))
                        if enemy.smite_meter >= 100 and not enemy.smite_overloading:
                            enemy.smite_overloading = True
                            print(wrap(
                                f"\n⚠️ PATRONUS'S EYES BLAZE WITH DIVINE FURY! "
                                f"He is channeling Smite — brace yourself!"
                            ))

                # v0.8.06: War Cry R5 extra turn — skip the toggle so the
                # player acts again instead of the enemy.
                if getattr(warrior, "war_cry_extra_turn", False) and warrior_turn:
                    warrior.war_cry_extra_turn = False
                    # warrior_turn stays True — player goes again
                else:
                    warrior_turn = not warrior_turn
                player_turn_started = False

        # -------------------------------------------------------
        # SAFETY FALLBACK: while loop exited cleanly
        # If warrior is alive and enemy is dead → warrior won.
        # This catches any edge case where the loop condition
        # (enemy.is_alive()) terminated the loop before an explicit
        # return True could fire (e.g. Power Strike kill, DoT kill
        # edge cases, or any future path we haven't anticipated).
        # -------------------------------------------------------
        if warrior.is_alive() and not enemy.is_alive():
            log(f"  [RESULT] VICTORY (safety fallback) — {warrior.name} defeated {enemy.display_name}. Final HP: {warrior.hp}/{warrior.max_hp}")
            log_battle_summary(warrior.name, enemy.display_name, "VICTORY", turn_count)
            # Patronus and Chimera are called from their own fight wrappers —
            # return "win" so the arena loop breaks cleanly
            if enemy.name in ("Patronus", "Young Chimera"):
                return "win"
            # Award candy (Halloween)
            try:
                from collectibles import award_halloween_candy
                candy_earned = award_halloween_candy(warrior, enemy)
                if candy_earned:
                    print(f"\n  🍬 +{candy_earned} candy! Total: {warrior.halloween_candy} candy.")
            except ImportError:
                pass
            # Award Blackfrost Shards (Winter Solstice)
            try:
                from collectibles import award_blackfrost_shards
                shards_earned = award_blackfrost_shards(warrior, enemy)
                if shards_earned:
                    print(f"\n  🖤 +{shards_earned} Blackfrost Shard{'s' if shards_earned != 1 else ''}! Total: {warrior.blackfrost_shards}")
            except ImportError:
                pass
            input("\nPress Enter to continue.")
            if not skip_rest:
                rest_phase(warrior)
            reset_between_rounds(warrior)
            # Award gold on safety fallback victory too
            _gold_result = calculate_gold_reward(enemy, turn_count, warrior)
            display_gold_earned(_gold_result)
            award_pending_gold(warrior, _gold_result)
            return True

        # If warrior is also dead, it's a loss
        log(f"  [RESULT] DEFEAT (safety fallback) — {warrior.name} fell to {enemy.display_name}.")
        log_battle_summary(warrior.name, enemy.display_name, "DEFEAT", turn_count)
        return False

    finally:
        # ALWAYS turns off monster select when combat exits
        ALLOW_MONSTER_SELECT = False









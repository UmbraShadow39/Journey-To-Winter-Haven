# Journey to Winter Haven — Changelog

A high-level summary of major changes across the project's full development history.
For full version-by-version detail see [DEVLOG.md](DEVLOG.md).

**Platform roadmap:** itch.io terminal demo (May 2026) → Pygame port (Dec 2026) → Godot/Steam Early Access (May 2027)

---

## v0.8 ERA — Terminal Polish & Quest Foundations

## v0.8.18 — Orc Private (T3 Champion), Blood Frenzy Charm & Cooldown Trinket System
*December 2026 | Session 45 | T3 Champion-exclusive alpha monster, new cooldown-based trinket type, 7 files changed*

Built the **Orc Private** (T3 Champion-exclusive alpha_regular, HP 42, ATK 6-11, DEF 3, AP 4, XP 40) — a disciplined orcish soldier with Blood Frenzy special (converts own DEF to bonus ATK for one devastating strike, DEF restores next turn). Uses `alpha_regular` AI: guaranteed special turn 1, 50% chance after. Built the **Blood Frenzy Charm** trinket — a new **cooldown-based trinket type** (the game's third, alongside charge-based Waterlogged Stone and consumable Trinket of Berserk). Activation converts a percentage of player DEF into bonus ATK for one immediate attack; DEF is reduced for 1 turn then auto-restores. Rarity scaling: 20% DEF conversion (Poor) → 80% (Mythril), cooldown 3 turns (Poor) → 1 turn (Mythril). Minimum 1 ATK bonus guaranteed. Added `trinket_is_charm` detection flag in combat menu, cooldown display label ("Blood Frenzy (Ready)" / "Blood Frenzy (CD:X)"), and full cleanup in `reset_between_rounds()`. Added 5 new Equipment attributes (`def_convert_pct`, `charm_cooldown`, `charm_cd_left`, `charm_def_lost`, `charm_active`). Added Orc Private to bestiary, debug monster spawner (#27), and debug loot manager (#51). Files changed: `shared.py`, `equipment.py`, `combat_core.py`, `combat_boss.py`, `combat_attacks.py`, `debug.py`, `bestiary.py`.

## v0.8.17 — Frost Bolt Rework, Berserk Nerf, Magic Damage Tracking
*December 2026 | Session 44 | Frost Bolt learning overhaul, frost DoT, auto-rank casting, magic damage pipeline, berserk rebalance, 8 files changed*

Overhauled the **Frost Bolt learning system**: equip Frost Ring → Frost Bolt appears in skill tree → spend 1 skill point for R1 (permanent, ring NOT consumed) → rank up R2-R5 with Blackfrost Shards at Lady of Winter's shop (cost 2/3/4/5 shards). Ring is preserved for Ice Bolt. Spell persists even if ring is sold. Arcane Proficiency now unlocks once `frost_bolt_learned = True` (R1 purchased). Added **Frost DoT** — Frost Bolt now deals full damage immediately plus half as a 1-turn lingering frost DoT using the existing `arcane_dots` system with `skip: True` to prevent same-turn double tick. **Auto-rank casting** — Frost Bolt defaults to highest affordable rank (removed rank picker menu). Built **magic damage tracking pipeline**: new `log_magic()` function in `combat_log.py` tracks `player_magic_dmg` and `total_magic_dmg` stats; Frost Bolt, Blizzard Bolt, and Ice Bolt all converted from `log()` to `log_magic()`; battle summary now shows magic damage line. **Berserk nerf** — natural berserk (triggered at ≤10% HP) now lasts rest of current fight only (no turn countdown, no kill extension); trinket berserk unchanged. Fixed berserk tick-down in both `combat_attacks.py` and `combat_skills.py` (power strike) to skip natural berserk via `berserk_natural` flag. Between-fights cleanup clears natural berserk on rest/interlude. Renamed "Ye Olde Nog" → "Ye Ole Nog" across all display strings. Debug menu reorganized to 18 items, removed proven status effect tools. Files changed: `hero.py`, `collectibles.py`, `combat_skills.py`, `combat_log.py`, `combat_core.py`, `combat_attacks.py`, `debug.py`, `Journey_To_Winter_Haven_v_08_10.py`.

## v0.8.16 — Frost Duergar (T3 Dark Folklore), Frost Shield, Winter Cloak & Winter Gear Set
*December 2026 | Session 43 | T3 alpha monster, first shield drop, vendor cloak, 4-piece set detection, 1 file changed*

Built the **Frost Duergar** (T3 Winter Solstice alpha, HP 35, ATK 4-6, DEF 6, AP 3, XP 35) — the tanky bruiser anchor of the Year 1 Dark Folklore roster. Uses `alpha_special` AI (guaranteed special turn 1, 50% after). `frost_shield_bash` special: two-part attack (physical 8-12 bash + ice burst 4-6 ignoring DEF/reduced by magic_res) with 50% stun chance and anti-chain guard. Built the **Frost Shield** — the game's first shield item (DEF 3-6, magic_res 0-3 by rarity). Built the **Winter Cloak** — purchased from the Lady of Winter for 15 Blackfrost Shards (DEF 2-5, magic_res 0-3, max_hp 3-12 by rarity). Implemented **Winter Gear Set 4-piece detection**: `WINTER_GEAR_PIECE_NAMES` tracks {Frost Ring, Frost Sword, Frost Shield, Winter Cloak}, `winter_gear_full_set(warrior)` checks all 4 equipped, `winters_embrace_tick()` fires set bonus. All 4 Winter Gear pieces support rarity upgrades through the Lady of Winter. Year 1 seasonal roster complete: Frost Sprite (T1, weight 1), Frost Goblin (T2, weight 2), Frost Duergar (T3, weight 3). File changed: `collectibles.py`.

## v0.8.15 — Balance Sim, Psychic True Damage, Fallen Warrior Buff & Wolf Pup Rider Rework
*December 2026 | Session 42 | Balance simulation suite, 4 monster rebalances, frost crash fix, 5 files changed*

Built **BalanceBot** — a headless AI simulation suite (`jtwh_test.py --only balance`) that plays thousands of automated fights to surface win-rate outliers. Uses `_PrintCapture` to intercept all print/input calls, supports per-monster and escalating trial runs (1/5/10/25/50), and builds warriors with 5 distinct profiles (new_player, healer_tank, glass_cannon, balanced_fighter, def_break_specialist). Seasonal monster roster cleaned: only finalized Halloween monsters (Giant_Animated_Jack_O_Lantern, The_Trickster, Female_Werewolf) included; Winter Solstice concepts excluded until finalized.

**Psychic Shred & Psychic Drown now bypass defence** — added `bypass_defence` flag to `monster_deal_damage()` in both `combat.py` and `shared.py`. Psychic attacks are mental, not physical — armour can't block them. Both still feed into the Flayed One charge system normally.

**Flayed One charge cap** — added 1-charge-per-attack cap in `_flayed_charge_tick()` (`ui.py`) to prevent double-charging when player defence is stripped. Charge gain formula: `max(0.25, actual_damage * fill_rate)` capped at `_CJR_POOL_PER_CHARGE = 1.0`.

**Fallen Warrior buffed** to tier 4 mini-boss stats: HP 65→70, ATK 7-11→8-13, DEF 6→7. Defence Warp now guaranteed on turn 1 (was 10%), with buffed HP-threshold trigger rates (25%/33%/50%/75% scaling). Warp swing now deals 13-16 true damage.

**Wolf Pup Rider combo rework** — `blinding_charge` replaced with a two-hit combo: Wolf Bite (normal ATK roll, defence applies, heals monster for half raw roll) + Goblin Strike (half bite roll, defence applies, blinds player 1 turn). Sim win rate dropped from 100% to 76% — now a legitimate tier 3 threat. Arena intervention system prevents consecutive blind-locks.

**Sim HP inflation fix** — level 5 bonus stat points reduced from 5 to 2, leftover HP dumps capped at 2, random buff HP weighting 38%→25%. Sim warriors now get ~50-60 HP (matching real gameplay) instead of inflated 75.

**Frost DoT crash fix** — `collect_dot_ticks(warrior)` on line 7188 was missing `is_player=True`, causing `AttributeError: 'Warrior' object has no attribute 'display_name'` when frost dots expired in December combat. Added `getattr` safety net on line 691. Files changed: `combat.py`, `monsters.py`, `shared.py`, `ui.py`, `jtwh_test.py`.

## v0.8.14 — Frost Goblin (T2 Dark Folklore), Frost Sword & Elemental DoT System
*December 2026 | Session 41 | T2 Winter Solstice monster, frost weapon drop, weapon-ATK-only DoT, Arcane Proficiency elemental boost, 4 files changed*

Built the Frost Goblin (T2 Winter Solstice alpha, HP 20, ATK 4-7, DEF 2, AP 3, XP 20) — a corrupted goblin channelling blackfrost energy, the second "Dark Folklore" seasonal monster. Uses `frost_slash` special: physical slash damage plus a frost DoT (half of total attack damage, 2–3 ticks scaling by rarity). Anti-chain freeze guard prevents stunlock. Built the Frost Sword — the game's first melee weapon with elemental DoT (T2, rarity-scaled ATK 4-5 poor → 10-11 mythril). Player-side frost DoT uses a deliberately weaker formula than the monster version: `max(1, weapon_avg // 2)` where `weapon_avg = (atk_min + atk_max) // 2` — based on weapon ATK only, not total damage dealt, to prevent hero stat inflation from snowballing DoT damage. Freeze chance (15–35% by rarity) and stacking frost DoTs (1–3 max stacks by rarity). Part of the Winter Gear set. Expanded **Arcane Proficiency** from spell-only to cover all elemental weapon DoTs (frost, fire, acid, arcane) — same `1.0 + (rank * 0.10)` formula, R0=1.0× to R5=1.5×. Physical DoTs (bleed, rot/disease) deliberately excluded — Arcane Proficiency represents magical training, not physical combat mastery. The multiplier works seamlessly whether or not the player has met the Lady of Winter (`skill_ranks.get()` returns 0 → 1.0× multiplier). Blackfrost Shard currency drops wired via `award_blackfrost_shards()`. Debug menu: Frost Goblin (#25), Frost Sword (#47), Winter Solstice loot category filter updated. Files changed: `collectibles.py`, `combat.py`, `debug.py`, `shared.py`.

## v0.8.13 — Iron Guard (Defend Rework) & Tank Mastery Title
*December 2026 | Session 40 | New ranked defensive skill replacing old Defend, mastery title, 5 files changed*

Replaced the old simple Defend action (double DEF for 1 turn — useless against DEF-ignoring boss specials) with **Iron Guard**, a fully ranked skill (R1–R5) providing percentage-based physical damage reduction over multiple turns. R1: 25% reduction for 2 turns (1 AP). R2: 30%/2T (2 AP). R3: 35%/3T (3 AP). R4: 40%/3T (4 AP). R5: 50%/4T with **Impenetrable** capstone — first turn absorbs 100% physical damage, remaining 3 turns at 50% (5 AP). Unlocks at level 3 (same as Defence Break). Supports downcasting — use a lower rank if low on AP. Reduction applies inside `apply_defence()` BEFORE normal DEF calculation; DEF-ignoring specials (Chaos Breath, Patronus Smite, Psychic Shred) bypass it entirely by design. Old Defend menu option completely removed from all 6 combat menu branches; menu slots renumbered. Added `tick_iron_guard()` with `skip_first_tick` pattern (matches War Cry). Iron Guard state cleared in `reset_between_rounds()`. Added **Tank** mastery title for reaching Iron Guard rank 5 (350 score points, passive effect TBD). Tier 2 teaser: "Adamantine Wall" (locked in demo). Files changed: `combat.py`, `hero.py`, `shared.py`, `titles.py`, `score.py`.

## v0.8.12 — Lady of Winter, Frost Bolt, Arcane Proficiency & R5 Capstones
*December 2026 | Sessions 38-39 | Winter vendor NPC, innate magic skill, passive magic scaling, AP cost rework, R5 capstone bonuses for all 7 skills, 4 files changed*

Built the Lady of Winter — the game's second seasonal vendor (after Tom), an ancient entity who IS winter itself. Appears in Underhelen as neutral ground; called "The Lady of Winter" in Sky Harbor (reverent) and "The Witch of Everwinter" in Winter Haven (fearful). Collects Blackfrost Shards as research into the nature of corruption. Teaches Frost Bolt as an innate skill in exchange for a Frost Ring + Blackfrost Shards (total cost 10, ring counts as 1 per rarity tier). Built Frost Bolt as a 5-rank innate magic skill (1 AP flat cost, base damage 6-10 at rank 1, scaling with rank, pure magic damage ignoring DEF). Built Arcane Proficiency passive skill (5 ranks, +10% magic damage per rank applied to Frost Bolt, Ice Bolt, and Imbue Arrow DoT). Reworked AP costs across ALL combat skills to scale with rank: cost = rank (1/2/3/4/5) for Power Strike, First Aid, War Cry, Defence Break, Frost Bolt; cost = rank + 1 (2/3/4/5/6) for Death Defier. Converted Power Strike from flat bonus damage to percentage-based scaling (50/60/70/80/90% of attack roll per rank). Built Rank 5 capstone bonuses for all 7 combat skills: Power Strike (25% chance double strike), First Aid (25% chance free heal at 50% AP cost), War Cry (25% chance extra turn), Defence Break (25% chance shatter enemy DEF to 0 for 2 turns), Death Defier (+3 bonus AP on revival), Frost Bolt (25% chance double bolt — fires a second projectile), Arcane Proficiency (25% chance to double magic damage on all spells). Fixed debug menu to set `frost_bolt_learned = True` when granting Arcane Bow or Frost Ring (4 creation paths). Files changed: `combat.py`, `hero.py`, `debug.py`, `story.py`.

## v0.8.11 — Frost Sprite, Frost Ring & Ice Bolt (Year 1 Dark Folklore — Winter Solstice)
*November 2026 | Sessions 36-37 | T1 Winter Solstice monster, first ring item, charge-based magic attack, 5 files changed*

Built the Frost Sprite (T1 Winter Solstice alpha, HP 5, ATK 1-3, DEF 0, AP 2, XP 10) — the game's first "Dark Folklore" seasonal monster, replacing the placeholder Elf_On_A_Shelf. Glass-cannon ambush predator with `always_first` flag (guaranteed first strike every fight, distinct from `alpha_special`'s 66% after turn 1) and `special_always` flag (uses `ice_bolt` 100% until AP exhausted — 2 bolts per fight). `ice_bolt` special deals pure magic damage (ignores DEF, reduced by `magic_resistance`), consuming 1 AP per bolt. Built the Frost Ring — the game's first ring item (finger_1/finger_2 slot). Rarity-scaled across 7 tiers: charges 2-8, damage 2-3 (poor) → 5-8 (mythril), refill cost 2-1 AP. Player-side **Ice Bolt** combat skill: spend 1 charge for pure magic damage (ignores enemy DEF, reduced by MR). Player-side **Frost Ring Refill**: spend AP to restore charges to max. Winter Solstice drop hooks in both victory paths (normal kill + DoT kill). Frost Sprite injected into seasonal monster pool via `SEASONAL_MONSTERS` (December only). Debug menu: Frost Sprite (#24), Frost Ring (#46). Files changed: `collectibles.py`, `combat.py`, `hero.py`, `debug.py`, `shared.py`.

## v0.8.10 — Hobgoblin Arcane Archer Apprentice, Arcane Bow & Imbue Arrow
*October 2026 | Sessions 34-35 | T2 Warrior-exclusive alpha monster, rarity-scaled weapon, player ability, 7 files changed*

Built the Hobgoblin Arcane Archer Apprentice (T2 Warrior-exclusive alpha, HP 23, ATK 6-8, DEF 2, AP 3) with `arcane_shot` special — fires elemental arrows (fire/poison/acid/ice) dealing physical damage plus a **decaying DoT** (halves each tick, min 1). Ice variant freezes the player with chain-paralyze protection. Uses `alpha_regular` AI (guaranteed special turn 1, 50% after). First non-Halloween difficulty-exclusive monster. Built the Arcane Bow as a two-handed rarity-scaled weapon drop (7 rarities, ATK 3-4 poor → 9-10 mythril, scaling DoT/freeze durations). Built **Imbue Arrow** — a "learned warrior trick" (not magic) costing 1 AP, available only when Arcane Bow is equipped. Player fires elemental arrows back at enemies using the same decaying DoT system. Added `dot_turns` and `freeze_turns` to `Equipment.__init__` in shared.py. Unified arcane DoT processing through `collect_dot_ticks()` for both player-side and enemy-side dots. Fixed two integration bugs: Equipment crash on Arcane Bow creation (missing kwargs in shared.py), and player arcane dots double-ticking via redundant standalone handler. Debug menu entries: Arcane Bow (#45), Hobgoblin (#23). Files changed: `monsters.py`, `equipment.py`, `combat.py`, `hero.py`, `debug.py`, `shared.py`, `bestiary.py`.

## v0.8.09 — Tom's Emporium of Darkness (Halloween Vendor NPC)
*September 28, 2026 | Session 33 | Seasonal vendor, candy shop, upgrade system, premium buyback, 4 files changed*

Built Tom, the Halloween seasonal vendor — a corrupted Teraan dark magic practitioner who believes he is "Darkness Incarnate." Disguise potion illusion entrance crumbles to reveal a pudgy balding man in front of a broom closet. First visit gets the full demon illusion; return visits the player shuts him down ("Tom, stop"). Tom is the single hub for all Halloween commerce: candy shop (Silver Tonic 3, Vine Totem 12, Pumpkin Head 20 candy), Halloween gear rarity upgrades (5/8/12/18/25/35 candy scaling poor→mythril), candy↔gold exchange (10g per candy, moved from merchant), and premium buyback (Soul Pendant, Charged Jagged Rock, Waterlogged Stone at 1.5× merchant rate). Added 7 new Equipment fields in shared.py (magic_res, dread_aura_chance, vine_dc, vine_dmg, vine_max_turns, vine_max_charges, vine_charges). Builder functions create Pumpkin Head and Vine Totem at any rarity from existing stat tables. Wired into interlude via "H" option with talked_tom flag. Removed candy exchange from merchant. Files changed: `collectibles.py`, `shared.py`, `story.py`, `merchant.py`.

## v0.8.08 — Sharpened Sucker Bug Fixes, Trickster Heal, Alpha Monster AI
*September 15, 2026 | Session 32 | 4 bug fixes, alpha monster AI system, 4 files changed*

Fixed four bugs in the Halloween Trickster/Sharpened Sucker system: debug menu couldn't give a Sharpened Sucker (missing if/elif branch); vampiric heal was a dead attribute (set on item, never read in combat); Trickster's Lollipop Lick heal never fired (`collect_dot_ticks(warrior)` missing `is_player=True`); weapon bleed dialogue hardcoded to Javelina Tusk text (added weapon name branching). Built alpha monster AI: `alpha_special` for seasonal monsters (guaranteed first special + 66% after) and `alpha_regular` framework for difficulty-exclusive alphas (guaranteed first + 50%). Files changed: `combat.py`, `debug.py`, `monsters.py`, `collectibles.py`.

## v0.8.07 — The Trickster (T2 Halloween Alpha), Sharpened Sucker Weapon
*September 2–14, 2026 | Session 31 | T2 Halloween monster, rarity-scaled weapon, dual wield fixes*

Built The Trickster (T2 Halloween alpha, HP 25, ATK 3-5, DEF 2, AP 3) with Lollipop Flurry special (basic swing + cascading jabs with stacking bleeds) and Lollipop Lick passive (heals 50% of bleed damage, can overheal to 150%). Built the Sharpened Sucker rarity-scaled weapon with three-tier unlock (damage → bleed → vampiric heal → multi-strike across 7 rarities). Changed Enchanted Seed Launcher from accessory to weapon slot with dual wield support. Fixed `roll_halloween_drop` to use `roll_rarity()`, 100% drop chance, removed duplicate check. Files changed: `collectibles.py`, `combat.py`, `debug.py`, `monsters.py`.

## v0.8.06 — Jack O'Lantern, Diseased Rat, Bestiary Rewrite, Difficulty Exclusives
*September 2–14, 2026 | Session 30 | T1 Halloween monster, Noob-exclusive alpha, bestiary overhaul, magic resistance, 9 files changed*

Built Giant Animated Jack O'Lantern (T1 Halloween alpha, HP 18, ATK 2-4, Exploding Pumpkin Seeds special, drops Enchanted Seed Launcher). Built Giant Diseased Rat (Noob-exclusive T1 alpha, Plague Bite with escalating disease stacks). Built difficulty-exclusive monster framework (3-tuple MONSTER_TYPES, filtered by difficulty). Rewrote bestiary.py with per-difficulty bestiaries, auto-scaled stats, completion titles. Added magic_resistance stat (flat -1 elemental damage per point). Fixed ashenvale gate tuple bug, double stat/skill point on broke_bo_hold, !monster debug shortcut, T1 first-turn special timing (`rounds_in_combat <= 1`). Added leaderboard difficulty icons. Files changed: `collectibles.py`, `combat.py`, `debug.py`, `monsters.py`, `bestiary.py`, `hero.py`, `equipment.py`, `game.py`, `story.py`.

## v0.8.05 — Stay with Bo Path, Gender Select Fix, Chaos Breath Rename, T1 Weight Shift
*August 31, 2026 | Session 29 | 3 new story branches, mouse fix, boss move rename, balance tweak*

Built the complete "Stay with Bo" story path (`fading_darkness == "2"`): willing participant yes/no → yes gets Might Draught (+1 permanent bonus damage), Nob arena greeting, +3 XP; no gets cell → Nob training ground → fight Nob yes/no — yes earns combat training (+1 max ATK, +4 XP), no earns hardship (+3 XP, +0.10 score multiplier, no stat/skill points, Nob ignores you). Five new story flags: `bo_stayed_still`, `bo_stayed_willing`, `bo_stayed_unwilling`, `bo_stayed_fought_nob`, `bo_stayed_refused_nob`. All flags wired into `simple_trainer_reaction` and the few-hours interlude with unique dialogue. Fixed Ashenvale Gate gender selection — mouse clicks now detect which label was clicked instead of always returning Male; added mouse hover highlighting. Renamed "Primordial Surge" → "Chaos Breath" across `monsters.py` and `combat.py` (Young Chimera is a first boss, not an endgame threat — name should match power level). Shifted Round 1 tier weights from 80/20 T1/T2 to 60/40 — nearly half of opening fights now draw a Tier 2 opponent instead of a free Slime/Goblin. Files changed: `story.py`, `score.py`, `ashenvale_gate.py`, `monsters.py`, `combat.py`.

## v0.8.04 — Seasonal Collectibles System
*August 11, 2026 | Session 28 | 4 seasonal events, 8 monsters, Collection Book, permanent score multipliers*

Built `collectibles.py` (1,963 lines) — a full seasonal event system with real-world month detection, persistent collection tracking (seasonal_data.json), and a Collection Book with permanent score multiplier rewards. August: Birthday Cake replaces Frostpine Tonic (+50 if saved, +0.10 collection mult). March: Tome of Knowledge found in explorable bookshelf room (skill rank-up, +0.10 mult). October: 4-tier Halloween roster (Jack O'Lantern/Trickster/Werewolf/Horseman) with unique gear drops forming a 4-piece Halloween Warrior set — Dread Aura set bonus (guaranteed first-turn fear, 25% per turn after, +0.25 mult). December: Winter Solstice 4-tier roster (Elf/Gingerbread/Frosty/Krampus, +0.25 mult). Max permanent bonus: +0.70 across all collections. Integration hooks documented but not yet wired. Files changed: `collectibles.py` (new).

## v0.8.03 — Pygame Scene Manager, Ashenvale Gate Cutscene, XP Bar & Crafter QoL
*August 2, 2026 | Session 27 | Scene system, first cutscene, two XP bar fixes, crafter cost estimate*

Built the pygame scene manager (`game.py`) that keeps one window alive and routes between scenes via return strings — replaces the old subprocess launch. Refactored `title_screen.py` to receive `(screen, clock)` instead of creating its own window. Built the first visual-novel cutscene (`ashenvale_gate.py`): Ashenvale Gates pixel art backdrop with semi-transparent text box, 9 pages of Enter-to-advance narration, cyan "Press Enter" prompt. Files changed: `game.py` (new), `ashenvale_gate.py` (new), `title_screen.py`, `ui.py`, `crafter.py`.

**New: Pygame scene system:**
- `game.py` — master loop: `pygame.init()` once, creates window, dispatches to scene functions via `while scene != "quit"` loop
- Each scene accepts `(screen, clock)`, returns a string (`"new_game"`, `"quit"`, `"day_one"`, etc.)
- Title screen no longer calls `pygame.init()` or `sys.exit()` — just returns choice strings

**New: Ashenvale Gate cutscene:**
- Loads Ashenvale Gates pixel art (384×216 ×3 scale) as backdrop
- Semi-transparent text box (`set_alpha(180)`) at bottom quarter of screen
- 9 story pages with Enter-to-advance, "Press Enter to continue..." prompt in cyan
- Returns `"day_one"` on completion (placeholder for next scene)

**Bug fixes:**
- **XP bar invisible at low XP** — at 1/45 XP the fill math rounded to 0 blocks; now forces `filled = 1` when `current > 0`
- **Double XP bar after level-up** — animation's last `\r` frame was committed as a permanent line, then the final bar printed again. Removed the `else` newline write; added `\r` + clear before the single final bar print

**QoL:**
- **Crafter recipe cost estimate** — new `_estimate_recipe_cost()` shows total gold needed (component buy cost + craft fee) in the recipe menu when components are missing. Displayed as `💰 Est. total: 51g (36g components + 15g craft fee)`. No estimate shown when recipe is already craftable

## v0.8.02 — Submit Path Branching, Universal Dev Shortcuts, Latent Bug Sweep
*July 26, 2026 | Session 26 | Story branching, Nob dialogue flags, and four pre-existing bug fixes*

First session of the v0.8 era. Expanded the submit path from a bare two-line ending into a full branching Nob interaction with three distinct outcomes, wired unique story flags into Nob's interlude and trainer reactions, added a score multiplier for handicap paths, and fixed four pre-existing bugs that have been lurking since v0.7. Files changed: `Journey_To_Winter_Haven_v_08_02.py`, `story.py`, `hero.py`, `combat.py`, `score.py`.

**New: Sex-based stat profiles (v0.8.01):**
- **Male:** 30 HP, ATK 1-6, 0 DEF, 3 AP — raw power, high variance
- **Female:** 27 HP, ATK 2-4, 1 DEF, 4 AP — tighter damage, innate armor, extra action point
- Asymmetric by design: extra AP compensates lower ATK average (3.0 vs 3.5)

**New: Submit path — full Nob interaction (v0.8.02):**
- After submitting, Bo escorts player to Under-Haven → meets Nob → locked in cell → Nob wakes you and roars in your face
- **Cower** → flag `nob_submit_cower`, 2 XP, +0.10 score multiplier ("Nob's bet")
- **Stand firm → Hit Nob** → flag `nob_submit_hit`, +1 min ATK, +1 stat point, +1 skill point, 2 XP
- **Stand firm → Refrain** → flag `nob_submit_refrain`, 2 XP, +0.10 score multiplier ("Nob's bet")
- Nob's interlude and trainer reaction both deliver unique dialogue per flag
- Score multiplier functions as a handicap reward — sacrifice training stats for a permanent score boost

**New: Universal dev shortcuts (v0.8.02):**
- `!debug`, `!q`, `!c` now work from ANY input prompt (rest menu, equip screen, merchant, everywhere) via the universal `input()` override

**Balance:**
- **Champion jackpot chances bumped:** Part 1 bonus buff 20% → 30%, Part 2 double specialization 10% → 15%

**Bug fixes (all pre-existing):**
- **`warrior_arena_submit` flag was never added to `story_flags`** — `arena_origin` was set but the flag check in `simple_trainer_reaction` and `nob_interlude_scene` was dead code
- **NoneType crash on `!q` restart** — bare `warrior` parameter reference went stale during restart; fixed to `_get_gw()`
- **`RestartException` in combat called `intro_story()` with stale `GAME_WARRIOR`** — now re-raises to `intro_story()`'s proper handler; added safety net in main loop
- **Escape path trainer text** now references Bo by name

## v0.8.01 — Sex Stat Profiles
*July 26, 2026 | Session 26 | Foundation change — stat profiles differ by sex*

Expanded sex selection from ATK-range-only (both averaging 3.5) to full stat profiles with intentionally asymmetric design.

## v0.7.18 — Champion Difficulty Fix, Mastery Rework, Armor Socket Expansion, End-Game Polish
*July 23, 2026 | Session 25 | Playtest-driven fixes from live Champion runs (Patronus & Dark Champion paths)*

Major playtest session that uncovered a stale-multiplier bug silently weakening every Champion run since v0.7.11, reworked the Brawl Master mastery, expanded armor sockets to support six new item types, fixed the boss intervention timing, and added end-game narrative foreshadowing. Files changed: `Journey_To_Winter_Haven_v_07_17.py`, `combat.py`, `crafter.py`, `equipment.py`, `monsters.py`, `titles.py`, `score.py`, `combat_log.py`, `leaderboard.py`, `gold.py`.

**Critical bug fix:**
- **Champion difficulty multipliers were never actually 1.50x.** The main file held stale copies of the five `DIFFICULTY_*_MULT` tables (pre-v0.7.11 values) and injected them into `combat.py` at import, silently overriding the intended values. Boss stats ran at 1.30x instead of 1.50x, score at 1.35x instead of 1.50x, gold at 1.25x instead of 1.50x. Fix: main now imports all five tables from `combat.py` (single source of truth). Every Champion run prior to this fix was against weaker bosses paying less score/gold than designed.

**Bug fixes:**
- **Boss intervention gated on combat_cycles instead of rounds survived.** The lose-with-dignity path checked `combat_cycles >= 4`, but cycles only tick at the end of the enemy's turn — dying during a boss's turn lost that tick. Fix: both Chimera and Patronus interventions now gate on `rounds_survived >= 5` (on-screen round number).
- **Champion difficulty select screen showed stale multiplier text** (1.35x score, 1.25x gold instead of 1.5x/1.5x). Updated to match actual values.

**Mastery rework:**
- **Brawl Master** (Power Strike Rank 5 mastery) changed from flat +2 min/max ATK to a permanent **20% ATK multiplier**. Scales with gear/stats/dual-wield instead of being a fixed add. Power Strike Rank 5 impact scaling bumped from 100% to 120% of base roll — total PS R5 output is now 220% of base.

**Armor socket expansion — six new item types:**
- **Reinforcement Crystals** (AP/HP/Defence/ATK) now socketable into armor. Grant their stat bonus at 75% socket power with live delta application on insert/remove.
- **Javelina Tusk / Sharpened Tusk** — "Spiked Armor": enemies that land a basic attack on the player take retaliation bleed (tusk's own stats at 75% socket power). Does not proc on DoT damage.
- **Soul Pendant** — "Soul Ward": player heals HP when hit by enemy basic attacks (pendant's drain_heal stats at 75% socket power). Defensive mirror of weapon-socket drain.

**Balance:**
- **Wolf Pup Rider** base DEF reduced 5 → 4. Hardened + Champion was hitting 7 DEF, too close to the Fallen Warrior boss (9 DEF at Champion).
- **SS rank threshold** bumped 9,000 → 9,500. First real 1.50x Champion score (9,237, Dark Champion female run) landed SS too comfortably — God Champion should require optimization.

**New features:**
- **Big Spender title latch**: now locks the instant gold first hits exactly 0 (in `spend_gold`), so gold earned later (e.g. Patronus path's +100 gold) can no longer void it.
- **Weapon-weakening foreshadowing** added to both victory endings. Good/flee path: the blade goes quiet as the hero escapes. Evil/Beast Gods path: the weapon dulls under the brand. Flavour only — diegetic justification for the Game 1→2 weapon reset.
- **End-of-run prompt de-duplication**: three back-to-back screens now name themselves ("close the score screen", "close the combat log", "finish your run") instead of identical "Press Enter to continue..." prompts.

**Title update:**
- Game renamed to **Journey to Winter Haven: A New Champion Rises**.

---

## v0.7.17 — Bug Fix Sweep, Pelt Curing & Armor Sockets, Reinforcement Crystals
*July 7, 2026 | Session 24 | Chat-driven bug hunt that grew into a full crafting system build*

Started as a handful of real bugs traced back from lost fights and frustrating moments in actual play, then expanded into finishing off the "Coming Soon" armor socket system that's been stubbed out since v0.6.20. Files changed: `combat.py`, `ui.py`, `equipment.py`, `merchant.py`, `shared.py`, `crafter.py`, `Journey_To_Winter_Haven_v_07_17.py`.

**Bug fixes:**
- **Flayed One debuff rewritten to track deltas incrementally** instead of a stale "snapshot once, recompute from it" pattern — a mid-fight Defence stat point no longer gets silently erased the next time the enemy's charge count ticks up.
- **Skill Rank-Up Potion no longer wipes banked partial SP.** Using the potion on a skill with SP already invested toward its next rank used to zero that progress out on rank-up; it now carries forward toward the new next rank.
- **base_defence desync bug fixed** — the main Level-Up Menu's "+1 Defense" option and the Stat Point Potion's "+1 Defense" option only ever updated `hero.defence`, never `hero.base_defence`. Since end-of-fight cleanup fully recomputes defence from `base_defence` (the v0.7.12 Defence Warp fix), any point spent this way was silently erased after the very next fight. Both paths now update both.
- **Merchant weapon tier-pricing bug fixed** — Goblin Shortbow and Goblin War Blade were missing the `tier` attribute in the merchant's stock factories (present in the drop-table version), so both silently priced as tier-1 alongside a basic Rusted Sword. Normal-rarity War Blade: 10g → 30g.
- **Equip routing now warns before an untrained off-hand weapon.** Equipping a second one-handed weapon used to silently drop it in the off-hand (half damage without Dual Wielder training) with zero warning — now asks first, with the option to replace main-hand instead.
- **Chimera's Fury Overload could burn a fresh Death Defier save and then kill you anyway** with the same combo's follow-up hit, same enemy turn, no chance to react. The follow-up Primordial Surge now withholds if Death Defier just fired on the preceding basic attack.

**New: Pelt Curing & Armor Sockets** (previously a "Coming Soon" stub since v0.6.20):
- Armor socket counts rebalanced: Poor/Normal 0, Uncommon 1, Rare/Epic 2, Legendary 3, Mythril 4.
- Raw Wolf Pelt / Dire Wolf Pelt remain directly wearable as basic armor. New crafter action **Cure Pelts** (flat 5g) turns one into a Cured Pelt — a dedicated crafting material, not wearable itself.
- Cured Pelts can now actually be socketed into any armor piece (real insert/remove UI, not a preview) for an always-on +DEF/+HP reinforcement at 75% power, floored at +1/+1 minimum.
- Wolf-Hide / Dire Wolf recipes reworked: they now require Cured Pelts (not raw), and the crafted piece's stats AND gold cost scale with the pelt's rarity (Poor through Mythril) — replacing the old fixed-stat/discount-for-rarity model, so a high-rarity pelt is never "wasted" on a recipe.
- New **Reinforcement Crystal** components (AP/HP/Defence/ATK), sold only by the crafter with their own full rarity tiers and a simple linear per-tier bonus (Poor +1 up to Mythril +7, scaled per crystal type). Wolf-Hide/Dire Wolf Hood now requires an AP Crystal, Cloak an HP Crystal — each piece's crystal-derived bonus scales independently from the pelt's rarity.
- Champion difficulty's shop rarity ceiling extended to a genuine independent 20% chance at Epic (pelts and crystals alike), mirroring the merchant's existing epic-weapon-variant roll exactly.
- Crafter stock scarcity: every component type now independently rolls a 75% chance to appear at all per visit (guaranteed-minimum-2 stock still applies when it does) — nothing the crafter sells is a sure thing anymore, matching how merchant gear already works.

---

## v0.7.16 (pending) — Bar Recoloring, Bleed-Cleanse Fix, War Cry/Defence Break Damage Rework, Assassin's Strike
*July 6, 2026 | Session 23 | Sparked by a real Champion-run death to Hardened Goblin Warrior's bleed stacking*

A chat-driven session that started as a small visual tweak and snowballed into a real bug fix, two skill reworks, and a brand-new hidden move, after a lost Champion run traced back to a cleanse potion silently not doing its job. Files changed: `ui_bars.py`, `combat.py`, `hero.py`.

- **HP bars now color-coded by identity, not just health state:** enemies render in a red family (bright → dark red as they die), heroes in blue, with a hard override to red under 25% HP so the classic "low health" warning cue is preserved. Previously both sides used the same green/yellow/red convention, making them visually identical apart from the label.
- **Bug fix: Frostpine Tonic and Cure-All Tonic never cleared bleed.** Both potions' "clear all status effects" block was missing `bleed_turns` and `warrior_bleed_dots` (the Goblin War Blade/Pack Hunter-style stacking bleed) — confirmed as the direct cause of a lost Champion run against Hardened Goblin Warrior, whose Savage Slash bleed stacks were uncleansable. Both potions now clear bleed correctly.
- **War Cry and Defence Break now deal real damage** instead of being pure no-damage buff/debuff. War Cry lands a main-hand strike with the same rank% as bonus damage, on top of its existing ATK buff. Defence Break strikes through the freshly-lowered DEF it just created, instead of only dealing damage in the corner case of DEF hitting exactly 0 (that case still adds +1 true damage on top).
- **New hidden capstone: Assassin's Strike.** Unlocks automatically at Power Strike Rank 5 + Dual Wielder Rank 5 + two weapons equipped — no separate skill point needed. Both weapons swing as one attack (summed rolls) with a flat +75% fusion bonus, and each weapon independently rolls its own 75% proc chance (vs. main-hand's normal guaranteed proc / off-hand's normal 50% at Dual Wielder R5). Costs 3 AP.
- **Dual Wielder now actually matters for Power Strike, War Cry, and Defence Break** when two weapons are equipped — previously these three skills only ever rolled the main-hand weapon, so a dual-wielder's second weapon contributed nothing. Gated correctly on skill rank: two weapons equipped with 0 ranks in Dual Wielder (untrained) still only hits with the main hand, exactly as before.
- **Bonus-stacking gap closed:** War Cry, Defence Break, and Assassin's Strike now pick up adrenaline/Berserk/equipment bonus damage/an already-active War Cry buff as a flat addition, same as every normal attack and Power Strike already did. Previously these three moves' own strikes ignored all of that.
- **Balance pass:** confirmed via simulation (20,000 casts) that a dual-wielding Power Strike Rank 5 was outperforming Assassin's Strike on both raw damage and damage-per-AP — the capstone move was strictly worse than a component skill. Assassin's Strike's AP cost dropped 4 → 3 to close most of that gap; the remaining edge to Power Strike is accepted as fine, since Assassin's Strike's real value is its double-proc potential (bleed/poison/acid/blind landing together), not raw numbers.

---

## v0.7.15 (pending) — Rich HP/AP Bars

*July 5, 2026 | Session 22 | Kept separate from the v0.7.14 balance pass, which is still pending its own playtest*

Added a visual bar rendering layer using the `rich` library, replacing plain "current/max" number prints with color-coded bars (green above 50%, yellow 25–50%, red below 25%) for HP and AP. New `ui_bars.py` module — `hp_line()`, `ap_line()`, `sp_line()` — falls back to plain text automatically if `rich` isn't installed, so it's safe to import anywhere. Wired into `combat.py`: all potion-use HP/AP displays (heal/super/mega/full potions, all AP potion tiers, the Elixir combo restore) and the post-attack enemy HP display now render as bars. `rich` and `ruff` (dev linter) added to `requirements.txt`.

---

## v0.7.14 (pending) — Champion Balance Pass, Combat Detail Toggle, Tusk Sharpening Rework, Chimera Turn-Skip Fix
*July 1, 2026 | Session 21 | Playtested live against Champion difficulty during the session*

A tuning-heavy session sparked directly by a Champion run in progress — balance numbers got checked against real combat math as they came up, and one real death (poison + a Chimera paralyze chain with zero counterplay) turned into a boss-fairness fix. Files changed: `Journey_To_Winter_Haven_v_07_13.py`, `combat.py`, `equipment.py`, `crafter.py`, `monsters.py`.

### Champion Difficulty — Score Multiplier Rebalanced
- `DIFFICULTY_SCORE_MULT["champion"]`: 1.50 → **1.35**, brought in line with the boss stat multiplier (1.30) instead of overshooting it
- Fixed a stale hardcoded string on the difficulty-select screen that still read "1.5x score" after the multiplier changed — now pulled in sync

### New: Combat Detail Toggle
- New one-time prompt at game start (right after difficulty select): **Summary** (default, final damage number only) or **Full breakdown** (per-hand dual-wield split printed on every dual-wield swing)
- The main/off-hand breakdown math already existed but was gated behind `debug_mode` only — now available to anyone without needing debug tools, similar to the Replit sister project's own combat-detail setting
- New `COMBAT_DETAIL` global, synced into `combat.py` the same way `DIFFICULTY` already is

### Imp Trident — Rare Through Mythril Rebalanced
- **Bug:** Rare tier was numerically identical to Uncommon (2/2 ATK, 50% proc) — only proc bonus differed. A whole rarity tier added nothing.
- Rare → Mythril now step in a clean +1 ATK / +1 proc bonus / +10% proc chance staircase per tier: Rare 3/3 @ 60% (+2), Epic 4/4 @ 70% (+3), Legendary 5/5 @ 80% (+4), Mythril 6/6 @ 90% (+5)

### Javelina Tusk Sharpening — Full Rework
- **Gold cost** now scales with the tusk's input rarity (5g Poor → 35g Mythril, +5g per tier) instead of a flat 15g regardless of rarity
- **Rarity bump:** sharpening now produces a Sharpened Tusk ONE rarity tier above the tusk you fed in (Normal → Uncommon, Rare → Epic, etc.) — previously the output matched input rarity exactly, so it was a same-tier stat remix, not real progression
- **Bleed stats computed live:** bleed turns / bleed damage are now 50% up from the RAW Javelina Tusk's own numbers at input rarity (rounded up, minimum 1) — output bleed scales with what you fed in rather than a fixed table. ATK bonus still comes from the static table, keyed to the new output rarity
- **New: Mythril+ tier**, exclusive to this one item — sharpening a Mythril tusk no longer caps out with "nowhere higher to go," it produces a Mythril+ Sharpened Tusk instead
- Built via a new extensible `EXTRA_RARITY_TIERS` registry in `equipment.py` — deliberately scoped so it does NOT touch the global `RARITY_ORDER` used everywhere else (merchant pricing, drop tables, other recipes). Adding a "+" tier for a different item later is just a new registry entry plus an `overrides` dict, following the same pattern

### Chimera — Turn-Skip Fairness Fix
- **The problem:** the "Arena intervenes" mercy mechanic that breaks consecutive turn-skip chains for every other monster in the game is explicitly disabled for Young Chimera. Combined with 2 full hard-locked turns on both paralyze and blind, a poison + paralyze chain could kill a player with zero turns of agency and two free, unanswered Chimera actions (including its passive heal) in between — confirmed as the actual cause of a Session 21 death, not bad luck
- Chimera's paralyze and blind both reduced from **2 hard-locked turns → 1**
- New: a single **weakened follow-up turn** replaces the old second hard lock — player can act, but the swing lands at 50% damage. New `chimera_weakened_multiplier()` in `combat.py`, wired into both basic attack and Power Strike, consumed on read (single-turn flag)
- Scoped entirely to Chimera's own move branches (`blinding_charge`'s `is_chimera` path, the dispatcher's `paralyzing_shot` call) — regular monster paralyze/blind (Goblin Archer, standard blind procs) untouched
- Poison damage and passive heal (15% on Champion) confirmed as-is, no changes — the death was a turn-skip stacking problem, not a numbers problem

---

## v0.7.13 (pending) — Dual Wielder Full Build-Out, Power Strike/War Cry Decoupling, Arena Inheritance Lore
*June 27, 2026 | Session 19 | Built remotely (tablet, no dev environment) — needs playtesting before version is finalized*

Picked up the Dual Wielder full rank system sketched out back in Session 18 and actually built it — then caught and fixed a real damage-compounding bug along the way. Also closed a loop on lore design (Arena Inheritance / genetic markers) that had been discussed in past sessions but never made it into LORE.md.

### Dual Wielder — Full Rank System, Built
- Rank 1 (unchanged, was already live): off-hand deals full damage instead of half
- Ranks 2-5 ATK% bonus **actually implemented** — was description-only before tonight. New values: +10/+15/+20/+25%
- Skill point costs changed to a flat 1/2/3/4/5 scale (was 1/2/3/4/4)
- Rank 5: off-hand now gets its own separate 50% chance to fire weapon-native procs (trident, blind, rot, bleed) on a hit — main-hand's own proc chance is completely unaffected
- **New `Assassin` mastery title** scaffolded at rank 5 — 250 score points, slots into the existing mastery-title tier alongside Brawl Master/Combat Medic/etc. The passive 10%-chance bleed effect itself is **not yet implemented** — dmg/turns numbers still need confirming, flagged as TODO in code

### Critical Fix — Power Strike / War Cry Damage Compounding
- **Found:** Dual Wielder's bonuses were baked directly into the hero's general ATK stat, which Power Strike and War Cry both read from — so a fully-ranked dual wielder's "impact" math was compounding on top of an already-inflated base roll (~4-5x instead of the intended ~2x)
- **Fixed:** Power Strike and War Cry now calculate as if powered by the main-hand weapon alone (same idea as a D&D feature that only triggers on your primary attack) — basic attacks are unaffected and still get full dual-wield benefit

### Dual Wield Damage Model — Reworked
- Replaced the original "pool both weapons into one shared ATK range" model with **two independent rolls, summed** — main-hand and off-hand each roll their own range now
- Rank 0 (untrained) halves the off-hand roll specifically, instead of pre-baking the penalty into a static stat
- Rank 2-5's ATK% now applies to the *summed total* of both rolls
- This also simplified the Power Strike/War Cry fix above considerably — those skills now just read the hero's normal ATK stat directly, since off-hand is never pooled into it in the first place

### Lore — Arena Inheritance & Genetic Markers
- New LORE.md section: difficulty selection (Noob/Warrior/Champion/Debug) confirmed as arena-only content, never a main-story setting
- Umbra's original Prologue Arena run established as the first instance of the same "one perfect run, then roguelike forever" system the son will use on every arena he discovers later
- Reconciled an April 2026 design decision that had never made it into LORE.md — title stat buffs persist whether equipped or not, and the son inherits them silently (no title shown), surfaced via a path-dependent flavor line
- Clarified resets are to **Arena Level** only, never the character's actual main-game level
- Added the "Mario Kart cup" framing — each newly discovered arena pays gold once on first clear, then folds permanently into one shared roguelike pool with its own score system

---

## v0.7.12 — Global Leaderboard, Defence Warp Fix, Solforged/Voidforged Scaling, Debug Overhaul
*June 12, 2026 | Session 17*

Largest single-session update of the v0.7 era. Global leaderboard live on Supabase, foundational defence architecture fixed, weapon core difficulty scaling implemented, debug system overhauled, and major lore pass completed.

### Global Leaderboard (Supabase)
- **Live on Supabase** — REST API backend, Oregon region, free tier
- Four difficulty tiers: 🛡️ Noob, ⚔️ Warrior, 👑 Champion, 🐛 Debug ("How Badly Can You Break It?")
- Top 25 per difficulty, submitted automatically after each run
- Credentials loaded from `.env` file — never hardcoded, safe for GitHub
- **Debug run detection** — `warrior.debug_mode = True` flags the run on first debug menu entry
- Warning screen shown once per run: *"Debug Mode Activated — your run routes to the Debug board"*
- Offline-safe — if Supabase unreachable, local leaderboard still works
- Main menu updated: `[2] View Local Leaderboard`, `[3] View Global Leaderboard 🌐`, `[4] Quit`
- First ever entry: "Debug King, S rank, Coward, 5667 pts" 🐛

### Defence Warp — Architecture Fix
- **Root cause identified:** delta-restore pattern broke when title buffs and set bonuses were stacked — `defence_warp_original_defence` captured a stale baseline
- **Fix:** added `base_defence` field to Warrior — tracks stat-point defence only, no gear
- New `recalculate_defence(hero)` in `equipment.py` — recomputes from `base_defence + gear + set bonuses`
- `clear_all_status_effects` and `reset_between_rounds` now call `recalculate_defence()` instead of delta restore
- `award_title_with_buff`, Jack of All Trades, and random level buff now increment `base_defence` alongside `hero.defence`
- `reset_between_rounds()` called after Fallen Warrior "win" result in `arena_battle()` — was previously skipped

### Weapon Core — Difficulty Scaling (Solforged Steel / Voidforged)
- Weapon core material names canonised: **Solforged Steel** (good path), **Voidforged** (evil path)
- Stats now scale with difficulty — Noob fixed, Warrior fixed, Champion rolls uncommon or rare variant
- Champion variant rolled BEFORE player chooses 1H/2H — shows real numbers upfront
- DEF penalty on evil path: `floor(ATK / 2)` — scales cleanly at every tier
- Lightrender, Destiny Definer, Duskbringer, Destiny Destroyer all show material name in selection screen
- Old `WEAPON_CORE_ONEHANDED_STATS` / `WEAPON_CORE_TWOHANDED_STATS` kept as aliases

### Debug System Overhaul
- **Rarity bug fixed** — `globals()` hack replaced with `make_loot(forced_rarity=chosen_rarity)` — patch was only affecting `debug.py` namespace, never reaching `equipment.py` where `roll_rarity` lives
- **Lightrender/Destiny Definer split** — was one entry, now four separate entries: Lightrender, Destiny Definer, Duskbringer, Destiny Destroyer
- **Weapon core keys added** to DEBUG_ sentinel handler in both mode A and mode B — bypasses path-dependent `make_loot` logic
- **Dual Wielder fix** — granting via title menu now auto-sets `skill_ranks["dual_wielder"] = 1` so the title actually functions

### Balance
- `DIFFICULTY_BOSS_MULT` Noob bumped from 0.80 → 0.90 — regular monsters stay 0.80, bosses deserve more HP
- Patronus base HP rebased to 162 effective (was 135) so Noob/Warrior/Champion scale feels right
- Chimera 2-turn kill on Noob identified as too easy — boss multiplier fix addresses this

### End of Run
- **Final stats screen** added before score breakdown — shows difficulty, level, HP, AP, ATK, DEF, gold, titles earned, skills at final rank

### Lore
- Full **Solforged Steel & Voidforged** lore entries in `LORE.md`
- **Boss loot grade system** designed — Chimera drops Voidforged Scale purified by divine blood → Solforged Breastplate; Patronus drops Solforged Shield/Breastplate corrupted on contact → Voidforged (contextual 1H/2H)
- **Grade progression** documented: Fractured/Brittle → Worn → Tempered → Refined → Pure Solforged/True Voidforged
- Set bonus compounding across grades established

---


*June 2026 | main: ~2,543 lines | 9 modules extracted*

The v0.7 era is defined by two parallel workstreams: a full modular refactor of the codebase (14,601 → 2,543 lines in main) and a substantial feature/balance pass. The refactor is now complete. Main is a thin orchestrator; all game logic lives in purpose-built modules.

### Modular Refactor — Complete

Starting from `Journey_To_Winter_Haven_v_06_21.py` at 14,601 lines, the main file was systematically broken into modules across v0.7.01–v0.7.10:

| Module | Lines | Contents |
|--------|-------|----------|
| `hero.py` | ~1,573 | Hero/Warrior classes, skill system, SKILL_DEFS |
| `equipment.py` | ~1,100 | equip/unequip, inventory menu, loot generation |
| `ui.py` | ~324 | Meters, bars, XP animation, state refresh |
| `combat.py` | ~5,800 | Full combat engine, special moves, battle loop |
| `story.py` | ~2,161 | Prologue, interludes, narrative flow |
| `debug.py` | ~990 | Debug menu, skill/loot/title/potion editors |
| `shared.py` | existing | Extended with new Equipment params |
| `monsters.py` | existing | Extended with difficulty scaling |
| `score.py` | existing | Extended with difficulty multiplier |
| `leaderboard.py` | existing | Extended with difficulty column |
| **main** | **2,543** | Game loop, menus, difficulty, orchestration |

**Architecture pattern used throughout:** functions that needed to call back into main (to avoid circular imports) were handled via runtime stubs — `None` placeholders defined at module level, injected by main after import via `import module as _m; _m.fn = lambda: fn()`. This pattern was used in `combat.py`, `story.py`, `hero.py`, `equipment.py`, and `debug.py`.

### Difficulty System

New difficulty selection at new game start, locked for the run:

| | 🛡️ Noob | ⚔️ Warrior | 👑 Champion |
|---|---|---|---|
| Regular monsters | ×0.90 | ×1.0 | ×1.20 |
| Bosses (Chimera/Patronus) | ×0.90 | ×1.20 | ×1.30 |
| Fallen Warrior | ×0.90 | ×1.0 | ×1.20 |
| Score | ×0.75 | ×1.0 | ×1.50 |
| Gold | ×0.75 | ×1.0 | ×1.25 |
| Loot drops | normal | normal | rare possible |
| Merchant epic gear | no | no | 20% chance |

Difficulty stored on `warrior.difficulty`, displayed in score screen and leaderboard.

### Bug Fixes

- **Death Defier not triggering on DoT deaths** — `try_death_defier` in `shared.py` had signature `(hero, reason="")` missing `enemy=None`, so combat's `try_death_defier(warrior, "dot", enemy=enemy)` silently failed. Fixed.
- **DoT deaths not respecting Chimera/Patronus intervention threshold** — dying to poison/acid on your player turn now checks `combat_cycles >= 4` and routes through intervention correctly.
- **Defence Break not clearing before final boss** — `reset_between_rounds(full_rest=True)` now fires on both good and evil paths before boss fight.  
- **Player stats reduced going into final boss** — caused by `reset_between_rounds(full_rest=False)` being called after Fallen Warrior death; now `full_rest=True` so Defence Warp and Patronus DEF reduction are properly restored.
- **`Equipment.__init__` silently dropping 8 new params** — `flavour`, `atk_bonus`, `max_rage_bonus`, `consume_on_use`, `berserk_turns`, `rot_chance`, `rot_stacks`, `rot_hp_per_stack` were in the signature but never assigned to `self`. All fixed.
- **Berserk trinket invisible in combat menu** — caused by the above; `consume_on_use` always returned False so `has_trinket` was never True.
- **Merchant crash on stats lookup** — `merchant.py` was looking up weapon stat tables on `main` module; now imports directly from `equipment.py`.
- **Waterfall path deaths not offering play again** — `sys.exit(0)` replaced with `prompt_play_again()` on both flayed and drowned death paths.
- **2H → 1H weapon swap hard-blocking** — now prompts player to swap instead of refusing.
- **Fallen Warrior difficulty not scaling** — `random_tier4_boss()` bypassed `apply_difficulty_scaling()`; fixed.
- **Patronus/Chimera not scaling with difficulty** — `_apply_boss_difficulty()` was defined but never called; now applied after instantiation.

### New Features

- **Javelina Tusk redesigned** — changed from weapon to accessory. Raw tusk equips to accessory slot, procs bleed on hit. Crafter can sharpen it into Sharpened Tusk (better bleed + ATK bonus, costs 15g + tusk).
- **Trinket of Berserk reworked** — weighted rarity system (50% appear chance). Poor: 1 turn/25g, Normal: 2 turns/35g, Uncommon: 3 turns/50g, Rare: 4 turns/65g. Turns now read from trinket object.
- **Crafter set bonus display** — recipe menu now shows pieces equipped, active bonus, and next threshold with pieces needed.
- **Debug title menu expanded** — all 21 titles now listed with buff notes, organized by category, duplicate protection added.


---

## v0.6.21 — Bug Fix Pass: Dev Shortcut Safety, Equipment Display, Score Flags, Primordial Surge Exploit
*May 2026*

Five HIGH-severity fixes surfaced by a pre-push code audit. No new features — all five are correctness or safety fixes.

**Monster-select dev shortcut moved behind the `!` prefix.** The global `input()` override triggered a debug monster battle on bare `m` or `monster` typed at any of the ~200 input prompts in the game — yes/no confirms, Press-Enter pauses, even the merchant's "equip now?" prompt. A fat-finger could pull the player into a debug fight mid-session. The v0.6.19 patch added `!`-prefix protection to every other dev shortcut but missed this one. Now `!m` / `!monster` (case-insensitive) emit the existing `__MONSTER_SELECT__` sentinel — which `handle_monster_select_shortcut` resolves combat-aware (swap enemy mid-fight vs. start a debug fight out of combat) — and bare `m` / `monster` / player names pass through as ordinary text. The override no longer calls `battle()` directly, which was wrong anyway since it had no idea whether it was mid-combat. Docstrings for `continue_text`, `check`, and `_try_dev_shortcut` updated to match.

**Equipment lists fixed to use the v0.6.16 slot keys.** Four display loops still iterated the pre-v0.6.16 keys `("weapon", "armor", ...)` instead of the current dict keys `(main_hand, off_hand, armor, helm, cape, ...)`. Weapons, shields, helms, and capes had been invisible in every equipment display since v0.6.16. The most visible was `show_end_summary` — the win/loss screen every player sees, where your weapon simply never appeared. Also fixed: the combat HUD gear line (`show_game_stats`), the detailed stats screen (`show_combat_stats`), and the debug-menu unequip tool (whose slot map is now generated from the slot list so it can't drift again). This pairs with the v0.6.20 dual-wield and set-bonus blocks — between them every equipped item is now visible.

**Berserk / Death Defier score bonuses no longer double-count across fights.** `record_fight_score` awarded +20 for berserk and +50 for Death Defier by reading `berserk_used` / `death_defier_used`. But those flags carry across fights by design — `berserk_used` gates the natural low-HP re-trigger until HP recovers above 20%, and `death_defier_used` only resets at the full-rest interlude. So once either fired, every subsequent fight that round silently collected the bonus again. Added dedicated per-fight flags (`berserk_used_this_fight` / `death_defier_used_this_fight`), set at every trigger site, reset at the start of each fight in `battle_inner`, and read by the score system. The run-wide flags keep their original gating behaviour untouched — only the score read changed.

**Primordial Surge stat restore no longer over-credits (was a permanent stat exploit).** Primordial Surge degrades the player's ATK/DEF/max-HP by 10% per hit and restores it after combat. But the subtraction was floored (`max(1, ...)`/`max(0, ...)`) while the *recorded* loss was the intended pre-floor amount. When a stat was low enough to clamp at the floor, the restore added back more than was taken — a permanent stat *gain* from being attacked. Reproduced: `min_atk` 2 → 4 after three surges and a restore. Fixed by capturing the actual before/after delta, and by tracking min and max ATK separately (they floor against different bounds). A typical level-5 warrior never hit the floor so most runs never saw the drift, but it was a real accounting bug. Verified to net zero across low-stat, typical, and extreme-floor cases.

**Debug menu option 11 no longer crashes.** "Trigger Death Defier (test)" called `try_death_defier(warrior, source="debug")` — but the function takes `reason`, not `source`, so it raised `TypeError`. One-word fix. Dev-only.

**Noted but deferred (from the audit):** off-hand weapon procs don't fire when dual-wielding (needs a design decision on one-swing vs. two-swing); triplicate dead-code class definitions in the main file shadow the `shared.py` imports (refactor hazard, no live bug); two divergent `try_death_defier` definitions; non-atomic leaderboard save; a few dead `TITLE_BUFFS` entries and stale docstrings. Design flag: the Chimera's unconditional 10%-max-HP-per-turn heal can soft-lock under-DPS players — balance review, not a code bug.

---

## v0.6.20 — Stats Visibility & Armor Socket UI Scaffolding
*May 2026*

**Interlude stats clearing instantly.** In `arena_quarters_interlude`, options 9 ("Check your status") and 11 ("View all game stats") printed their output and then immediately looped back to the menu top, which calls `clear_screen()`. Stats flashed and vanished before the player could read them. Both options now pause on `_real_input("Press Enter to return to the menu...")` after printing — matching the pattern already used by option 14 (Waterlogged Stone). Used `_real_input` (the saved-off bypass of the dev-shortcut wrapper) so debug shortcuts can't trigger from the pause prompt and skip the menu reset.

**Wolf-Hide / Dire Wolf set bonus tracker.** Set bonuses were correctly applied at equip time by `apply_all_set_bonuses`, but the only place piece counts were visible was inside the crafter scene. A player at 3/4 pieces had no way to see that +5 HP and +1 AP were active, or that 4pc would unlock +2 DEF/ATK + Pack Hunter. New helper `_format_set_bonus_lines(hero)` builds a status block for both `show_combat_stats` and `show_all_game_stats`:

```
🐺 Wolf-Hide: 3/4 pieces
   • +5 max HP
   • +1 max AP
   (4pc unlocks +2 DEF/ATK + Pack Hunter)
```

Skipped silently when no set pieces are equipped. The bonus thresholds and labels mirror `apply_wolf_set_bonus` and `apply_dire_wolf_set_bonus` exactly — must be kept in sync if either set's bonus table changes. Both Wolf-Hide and Dire Wolf shown independently, since a player shuffling pieces can briefly have items from both sets equipped at once.

**Dual-wield ATK breakdown.** The blended ATK range made it impossible to tell what the off-hand was actually contributing to a build. A player at "ATK 8-19" with sword + dagger had no way to verify that "off-hand halved" was happening — it just looked like a big number. New helper `_format_dual_wield_lines(hero)` shows the math:

```
⚔️  Dual Wielding:
   Main: Iron Sword (5-10 ATK, full)
   Off:  Bone Dagger (3-6 → 1-3 ATK, halved)
   Dual Wielder title: +1/+1 ATK passive
```

Skipped silently when not dual-wielding (single weapon, weapon+shield, no weapons). The halving math (`floor(off_atk / 2)`) mirrors `apply_dual_wield_modifier` — kept in sync if the formula ever changes (e.g. the future Dual Wielder skill that grants full off-hand damage). Title-held variant shows "+1/+1 ATK passive"; title-not-yet-earned shows "(Dual Wielder title unlocks +1/+1 ATK passive)" as a discoverability hint.

**No mechanical changes in this version.** All three fixes are pure visibility — the underlying math (set bonus application, dual-wield halving, Dual Wielder title bonus) was already correct in v0.6.16/v0.6.18. The player just had no way to verify it from the UI.

**Noted but not fixed — equipment list loop still uses old slot names.** `show_combat_stats` and `show_all_game_stats` (and a couple of debug-loot displays) iterate `("weapon", "armor", "accessory", "trinket", "finger_1", "finger_2")` instead of the v0.6.16 dict keys `("main_hand", "off_hand", "armor", "helm", "cape", "accessory", "trinket", "finger_1", "finger_2")`. Weapons and shields haven't appeared in the equipment list since v0.6.16. The new set-bonus and dual-wield blocks partly mitigate this (you can see weapons via the dual-wield block now, and helm/cape via the set-bonus block), but the equipment-list loop is still wrong and should be fixed in a separate pass.

**Armor socket UI scaffolding (Phase 2 preview).** Armor sockets have been discussed since v0.6.16 — `Equipment` items with `slot == "armor"` have been spawning with empty socket lists this whole time (1 socket for Normal/Uncommon, 2 for Rare+), inert because no combat hooks read them. v0.6.20 adds the UI surface without committing to mechanics: the crafter's socketing option now opens a "What to socket?" front-menu (1) Weapon, 2) Armor (💤 coming soon), 0) Back) and the armor branch shows a preview of the player's socketable armor pieces with current socket counts. The crafter flavor line: *"Armor sockets — aye, the thought's there. Got the holes punched, but the runes to make them sing? Not yet. Come back later."* Filtered to chest armor only (`slot == "armor"`) — helms and capes aren't socketable in the Phase 2 design. The old `_socket_loop` (weapon picker) was renamed `_weapon_socket_loop`; the new `_socket_loop` is the front-menu; `_armor_socket_preview` is the new coming-soon screen.

A new "PHASE 2 DESIGN NOTES" comment block in `crafter.py` documents the two planned armor-socket items so future-me doesn't have to reconstruct the design from chat history:

- **Javelina Tusk — retaliation bleed.** When the player is hit by a basic attack that lands physical damage past defence, the attacker takes a bleed DoT. Start at 2 dmg/tick × 2 turns at 75% socket power. Does NOT proc on DoT damage to the player (cascade prevention).
- **Soul Amulet — damage absorb + heal.** When the player takes a hit, absorb a portion of incoming damage and convert it to a small heal. Start at ~20% absorb, half converted to heal. Pairs with weapon-side Soul Pendant (drain on hit) as a lifesteal-build archetype.

Open design questions logged in the same block: should Tusk retaliation count as the player attacking the enemy (bleed mastery title, score)? Should Soul Amulet heal trigger Pack Hunter / Apex Predator multipliers? How does the damage source attribute in combat logs? A future resistance system (poison/fire/acid sacs in armor sockets granting elemental resistance) is explicitly deferred — that's a whole new damage-type-tag system, not part of Phase 2.

---

## v0.6.15 — Score Bug Fix, Blind Unification, Tier-3 Rebalance & QoL
*May 2026*

**Critical score bug — leaderboard was saving every defeat as 0.** The `combat_log.show_run_score()` wrapper (the version actually imported by the main file) was calling through to `score.show_run_score()` but then `return`ing with no value. The full score was computed and displayed correctly on-screen, so it looked like everything was working — but the integer got dropped on the floor before reaching the leaderboard. Every defeat saved with score=0. Detection happened when the player noticed two leaderboard entries (Umbra L3 and beast L5) both showed score=0 despite real damage and bonus accumulation. The fix is a one-line change: `_score_show(...); return` → `return _score_show(...)`. Existing zero-score entries stay as-is in scores.json (they're historical artifacts now); every new run saves the correct score. This was a frustrating bug because everything LOOKED right — the on-screen breakdown showed S/A/B rank assessment, broken-down score components, all the proper numbers. The leaderboard just never received them.

**Blind damage multiplier unified across all attack paths.** Three different blind systems were in flight: Power Strike used an inline 0.5/0.75 table, the `blind_damage_multiplier()` helper returned 0.5/0.25/full, and `player_basic_attack()` ignored blind entirely. User reported a Young Goblin dust hit, then a basic attack landing for 7 damage (max roll) on a 2-6 ATK + walking stick build despite being blinded — that's the bug. Now all three paths funnel through one source of truth: blind_turns=3 → 0.0 (skip turn, handled in turn loop), blind_turns=2 → 0.5, blind_turns≤1 → 1.0. Basic attack and Power Strike both call the helper, both print a "Blinded! Your swing lands at 50% power" line when active.

**Tier 3 + Fallen Warrior rebalance.** Player flagged that hardened tier-3 monsters had more DEF than the Fallen Warrior (prologue boss). On inspection, Goblin Warrior and Drowned One also outhit Fallen on ATK max. Fixed:

| Monster | Old DEF | New DEF | Old ATK | New ATK | HP |
|---|---|---|---|---|---|
| Goblin Warrior | 6 | 5 | 7-11 | 6-10 | 40 |
| Drowned One | 5 | 4 | 7-10 | 6-9 | 37 |
| Hydra Hatchling | 5 | 4 | 5-8 | 5-8 | 35 |
| Flayed One | 4 | 3 | 6-8 | 6-8 | 33 |
| **Fallen Warrior** | **5 → 6** | **6** | **6-10 → 7-11** | **7-11** | **60 → 65** |

Fallen now leads every category at base level. Hardened tier-3 variants can match or barely exceed in one category (hardened Goblin Warrior at DEF 6 ties Fallen, hardened ATK 8-12 at max exceeds Fallen's 11 by 1) but never sweep all three. Boss identity preserved through HP bump and the unique Defence Warp mechanic.

**Interlude potion access bug.** The round 4-5 "day passes" interlude (`arena_quarters_interlude`) had no "Use a potion" option. Player bought a Skill Point Potion from the merchant during the interlude, but had no way to drink it — couldn't use it in combat either (correctly refunded). New option 15 added to the interlude hub menu: "Use a potion". Calls `use_potion_menu(warrior, in_combat=False)` so all 17 potion types work, including the three progression potions (skill_point, stat_point, skill_rank_up) that are out-of-combat only. Full audit of all 17 handlers confirmed correct behavior — healing/AP/MP potions work, status cleansers correctly no-op when not afflicted, Frostpine works fully, progression potions correctly require in_combat=False.

**Debug menu numbering fix.** The debug menu was printing options 1-17 in order, then jumping to 20, then back to 18 and 19. Print order was scrambled, dispatch was correct. Renumbered to clean ascending order: 18 = Title Grant Menu, 19 = Exit Run, 20 = Exit Debug Menu. Dispatch logic updated to match.

**Frostpine Tonic acid_defence_loss "bug" — resolved as not-a-bug.** Previously flagged in v0.6.14 docs: tonics cleared `acid_stacks` but not `acid_defence_loss`. Was suspected as incomplete cleanse. User playtest revealed each new acid stack reapplies its own erosion fresh, so leaving `acid_defence_loss` alone post-tonic is correct behavior — what looked like "tonic didn't work" was actually getting re-acided after the cleanse, with the erosion rebuilding from the new hit. Removed from deferred-bugs list.

---

## v0.6.14 — Combat Fatigue, Hardened Nerfs & Play-Again Prompt
*May 2026*

**New combat fatigue system.** Long fights now apply a focus-streak save mechanic to prevent high-DEF stalemates from grinding into spreadsheet duels. Both player and enemy roll a d20 independently each turn after the threshold (turn 10 for regular fights, turn 15 for Chimera/Patronus boss fights). Save DCs escalate by streak tier: tier 0 needs 10+, tier 1 needs 15+, tier 2 needs 20+. Pass → advance to next tier (tier 2 wraps back to 0). Fail → lose 1 DEF (roll ≤13) or 2 DEF (roll ≥14), tier resets to 0. The streak-and-reset structure means players get satisfying micro-wins (passing DC 15 feels meaningful because DC 20 is next), and the dramatic -2 DEF hit can ONLY happen after a few consecutive passes — so narratively it lands as "you held it together for ages, then finally cracked" rather than random punishment. Rolls are silent; narration only fires on tier 1+ passes ("Your focus holds") and on fails ("Fatigue creeps in"). Monster fatigue gets parallel messaging with the monster's name so the player feels the mutual pressure. State stored in `entity.fatigue_def_loss` (cumulative, fight-only) and `entity.fatigue_save_tier`. Stacks INDEPENDENTLY from acid_defence_loss — both subtract from base DEF in `apply_defence`. Fully cleared via `reset_after_battle` and `reset_between_rounds` between fights.

**Hardened Hydra Hatchling + Goblin Warrior AP nerf.** Hardened (level 2) variants of both monsters now cap at 3 AP (was 4). Higher levels still scale up normally via the existing HP threshold formula. Applied as a name-keyed override inside `apply_level_scaling` — easy to revert. Hardened Hydra's acid spit could chain 4 times in a single fight; even with a Frostpine Tonic mid-fight cleanse, an unlucky player could take 30+ acid tick damage. Capping AP at 3 trims the worst-case tail without removing the threat. Goblin Warrior gets the same treatment for symmetry — its Savage Slash + bleed potential at AP 4 was creating similar burst tails.

**Hardened bleed damage reduced 4-6 → 3-5.** Goblin Warrior's hardened savage_slash bleed now matches the standard bracket per-tick. Hardened still distinguished by 4-turn duration (vs 2 standard) rather than per-tick severity. Was contributing to "level 3 player gets shredded by hardened Goblin Warrior" reports — with AP also dropped from 4 → 3, the old 4-6 bracket made an unlucky double-stack a near-deathblow.

**Hardened acid tick — new softer bracket.** Hardened Hydra Hatchling acid spit now tags its stacks as `hardened=True` and the tick handler rolls 2-4 damage instead of the standard 3-5. Chimera ignores the flag (it has its own x2 multiplier path). Standard hydras unchanged at 3-5. Same logic as bleed: hardened gets longer duration as its identity, not stronger ticks.

**Bug noted (NOT fixed in this version) — Frostpine Tonic and Cure-All Tonic don't clear acid_defence_loss.** Both potions clear `acid_stacks` (the visible DoT) but never touch `acid_defence_loss`. So after drinking the tonic, the sizzling stops and tick damage stops — but effective DEF is still reduced (up to -3) for the rest of the fight. Player thinks the tonic did nothing. Identified during a playtest where the player drank a tonic mid-fight and still succumbed. Logged here so it doesn't get lost; not fixed this version because we wanted to feel-test the AP nerf and fatigue first before stacking changes.

**Demo play-again prompt at all end-points.** All 5 demo end-points (Chimera victory, Chimera defeat, Patronus victory, Patronus defeat, arena death) now end with `prompt_play_again()` instead of `input("Press Enter to close the demo...")`. The prompt loops on invalid input until y or n; yes triggers `os.execv(sys.executable, sys.argv)` which re-execs the script for 100% fresh state. No cleanly exits with a farewell line. os.execv was chosen over an in-process restart because the end-points are nested deep inside `battle_inner` / `chimera_battle` / `patronus_battle` — unwinding to `__main__` from each would require threading a "restart requested" exception or flag through 4 layers of returns. The re-exec sidesteps all of that and guarantees no leftover state (no stale warrior, no leftover combat log, no leftover potions).

**Defensive fatigue cleanup before loot equip.** All 4 loot-equip points (regular monster kill, DoT-kill block, Chimera scale equip, Patronus breastplate equip) now explicitly reset `fatigue_def_loss` and `fatigue_save_tier` to 0 before offering loot. Mirrors the existing defence_warp fix pattern — gear should be evaluated against base DEF, never fight-fatigued DEF. Numerically this wasn't a live bug (equipment is additive on base DEF, and `reset_between_rounds` clears fatigue afterward), but it's defensive scaffolding: if Chimera/Patronus victories ever continue into another fight in the future, this would silently corrupt DEF accounting. Fixed now while the system is fresh.

**New rank — S+ "Demigod Champion" at score 6,500.** Sits above S (4,500), below the eventual SS / SSS tiers sketched as a future roadmap. Description: *"Demigod Champion. The Beast Gods themselves take notice."* Designed to sit at ~70% of the theoretical maximum score (~9,600 on a perfect Chimera path), so S+ is only achievable on a strong run that triggers most of the bonus systems — berserk + Death Defier across many fights, low-HP close-match survival, full gold accumulation, saved potions, jackpot/bookie luck wins. It has to feel earned, not default-great. The `_rank_for_score()` walk-and-return logic handles S+ automatically since the list is now ordered S+ → S → A → B → C → D → F; the rank box display in `show_run_score()` adapts to 2-character ranks via existing dynamic padding. Future tiers sketched in a score.py comment: SS "god champion" (lowercase, greek pantheon tier), SS+ "Elder god champion", SSS "God Champion" (uppercase G — the Holy Trinity tier), SSS+ TBD. Future tiers not implemented — left as a roadmap note for when the run economy supports much higher score ceilings.

---

## v0.6.13 — Progression Potions
*May 2026*

**Three new progression potions.** Added `skill_rank_up`, `stat_point`, and `skill_point` to the potion system. All three are out-of-combat only — using one during a fight refunds it and prints "save it for between battles" rather than disrupting turn flow. The three potions cover the three meta-progression axes: skill ranks, stat points, and skill points.

**Skill Rank-Up Potion.** Player picks one learned skill (rank ≥ 1, not yet at max_rank) from a numbered list; that skill advances by 1 rank. Skips skills already maxed and skips skills the player hasn't learned. Refunds itself if no eligible skills exist. Also clears any partial `skill_progress` on the chosen skill so the next rank starts clean. Useful as a guaranteed rank-up regardless of XP/SP economy.

**Stat Point Potion.** Grants +2 stat points immediately and drops the player into an inline assignment menu (1) +5 Max HP, 2) +1 ATK, 3) +1 DEF, 4) +1 Max AP, 5) Save for later). No per-level cap — the potion is rare and the player paid for it, so they can dump both points into one stat. Max HP gain also bumps current HP and `max_overheal`; Max AP gain bumps current AP. Player can break out of the loop and save remaining points for later if they want.

**Skill Point Potion.** Grants +2 skill points and immediately opens `show_skill_tree()` so the player can spend them right away. The tree handles partial investment, multi-rank, and progress banking — same flow as a level-up. Falls through to a simple "N skill points banked" message if `show_skill_tree` isn't loaded (defensive guard).

**`use_potion_menu` signature change.** Changed from `use_potion_menu(hero)` to `use_potion_menu(hero, in_combat=False)`. Combat-side callers now pass `in_combat=True` so progression potions can detect they're being used mid-fight and refund themselves. Non-combat callers can omit the parameter (defaults to False). The refund path also clears `bonus_action_used` if the potion was being used as a bonus action.

---

## v0.6.12 — Patronus Polish, Death Defier Cinematic, Leaderboard System & Main Menu
*May 2026*

**New module — `leaderboard.py`.** Persistent top 10 leaderboard stored in `scores.json` in the game directory. Captures player name, final score, outcome (Champion / Dark Champion / Intervention / Defeated / Gooed / Flayed / Drowned / Coward), level, final stats snapshot (HP, ATK range, DEF, max AP, gold), and date. Sorts by score descending with date as tiebreaker (newer wins ties). Retains top 10 plus up to 10 most recent non-top-10 runs so a non-qualifying player can still see their placement accurately. Module exposes three public functions: `record_run(warrior, score, outcome)`, `show_leaderboard(highlight_entry=None)`, and `display_at_end_of_run(warrior, score, outcome)` which records + displays together. Includes data validation (corrupted JSON doesn't crash — starts fresh) and graceful disk-write failure handling (warns but doesn't crash the run).

**Score system extended for fate deaths.** `OUTCOME_MULTIPLIERS` in `score.py` now includes three new outcomes for the fate-title deaths that previously bypassed the end-of-run flow entirely: `flayed_one` (0.5×, river rocks in prologue), `drowned_one` (0.5×, waterfall in prologue), and `coward` (0.3×, fled the arena). Coward gets the lowest multiplier — running away is a moral failure on top of dying. `_outcome_label()` extended to match. `show_run_score()` now `return`s the final score so leaderboard can use it (was returning None; backwards-compatible since old callers ignored the return).

**Three fate-death paths refactored to flow through normal end-of-run sequence.** Previously the Coward (`quit()`), Flayed One (`sys.exit(0)`), and Drowned One (`sys.exit(0)`) deaths bypassed the entire wrap-up flow — no `show_end_summary`, no `show_run_score`, no combat log review, no leaderboard. They just dumped raw stats and exited. All three now call the full sequence: `show_end_summary → show_run_score → view_combat_log → display_at_end_of_run` before their final `quit()`/`sys.exit(0)`. Runs that end this way will now show up on the leaderboard (low scores, but visible — and they earn closure).

**New main menu.** Game launch now starts with a simple menu (`[1] New Game  [2] View Leaderboard  [3] Quit`) instead of dropping straight into the prologue. Wraps the existing `intro_story()` call. Leaderboard option lets players check the board without playing — useful for showing off best runs or seeing what they're chasing. The menu loop lets them view the board, return, and then decide whether to start a run.

**End-of-run flow updated across all 5 existing endings.** Chimera victory, Chimera defeat (intervention or overwhelmed), Patronus victory, Patronus defeat (intervention or overwhelmed), and Arena death — all now end with `display_at_end_of_run()` after the existing stats/score/combat-log sequence. Combined with the three fate paths, that's **all 8 run-ending paths** flowing through a single leaderboard hook. Clean, consistent close-out regardless of how the run ended.

**Leaderboard display details.** Board shows rank, name (truncated at 14 chars), level, score (right-aligned), short outcome label, and date in a clean fixed-width layout. If the player's row is in the top 10, it's highlighted with `►...◄` markers. If they didn't make top 10, a divider line appears below the board followed by `Your run: #N` and their highlighted row. First-ever placement gets a `🏆 NEW #1 SCORE!` callout; other top-10 placements get a `🎖️ You placed #N` callout. Empty boards show `(No scores recorded yet — be the first!)`.

**Patronus Death Defier — full cinematic ending now plays correctly (bug fix).** Previously when Patronus hit 0 HP, Death Defier revived him at 30% HP with shield stripped and the battle loop continued (`continue` statement on the death-check branch), forcing the player to kill him a second time. This contradicted the intended cinematic arc — Patronus is a demi-god and **cannot be killed outright**; Death Defier was meant to trigger a full set-piece ending, not a round two. The fight now plays out as designed: Patronus drops, his ancient blood refuses to give out, he RISES (shield gone, intent on continuing) — but the Beast Gods surround the player in a stronger shield. Patronus charges, swings, his strike dies against the barrier without a sound. He understands. The Beast Gods then banish him; he walks out of the arena a shadow of what he was. Patronus survives in the world, weakened and shieldless, setup for hunting him down later on the evil path in a future encounter. Code change: removed the revive-to-30% logic and the `continue` statement, replaced the truncated "He rises, still standing" beat with the full shielded-strike cinematic, then fall through to the existing victory path. The post-fight cutscene was reworked to flow from this ending — no more double "Patronus drops to the sand" beats, the "PATRONUS FALLS" header became "PATRONUS BANISHED," and the "shadow of what he was" line was woven into the exit.

**Beast Gods' death sentence on Patronus.** Banishment alone wasn't enough — Patronus bit the hand that fed him, and the Beast Gods don't forgive that. After "BE GONE" he turns to leave, and just as he's reaching the gate the air changes: *"YOU BIT THE HAND THAT FED YOU, PATRONUS. YOUR TIME IS LIMITED. YOU WILL NOT LONG SURVIVE."* He stops, does not turn around — a century of divine protection withdrawn in a single breath, the mark settling into him like a brand. He glances back once at the player, then walks out disgraced *and under sentence*. This beat does heavy lifting: it (1) makes the banishment land harder — disgrace plus a death prophecy — (2) establishes that the Beast Gods *execute* their fallen champions, deepening their cosmology as not just indifferent harvesters but active enforcers, and (3) sets up the future evil-path hunt as fulfillment of the prophecy rather than convenience. The player isn't just chasing a loose end — they're being used by the Beast Gods to deliver a sentence already spoken.

**Docstrings updated across `Patronus` class, `patronus_fight()` wrapper, and LORE.md** — all three previously described the buggy revival-to-round-2 behavior. All now describe the correct cinematic arc.

**Patronus First Aid — locked at Rank 4, charges reduced to 1, threshold raised to 50% HP.** Previously rolled randomly between rank 1-4 with 2 charges and fired below 40% HP, which made the heal feel inconsistent — sometimes a meaningful sustain phase, sometimes a wasted turn restoring 10% HP. Now it's a single decisive nuke-heal: one charge, guaranteed 40% max HP restore, triggers below 50% so he actually gets to use it before dying. Expected total healing per fight drops from ~50% (2 × random rank avg) to a flat 40%, but the *felt threat* of the heal lands harder when it fires. Earlier 50% threshold also means it triggers in the mid-fight pressure window rather than as a last-ditch panic button.

**Patronus Defence Break — locked at Rank 4 (charges unchanged).** Previously rolled rank 1-4 randomly, averaging rank 2.5 on the opener. Locking at Rank 4 every fight makes the priority opener significantly more punishing — the DEF strip into Double Strike combo lands at maximum strength on every encounter, which lines up with him being the evil-path final boss. The boss should *feel* like a culmination of player skill, not a coin flip on opening tempo. If playtest shows the opener feels too oppressive, easy knob to turn is dropping charges from 3 → 2.

**Design philosophy.** Both changes move Patronus away from "random rank roll = variable difficulty" toward "fixed maximum tier = consistent boss identity." Boss fights should feel designed, not randomized. The randomization made sense early when his kit was being prototyped; now that the rest of his loadout (Double Strike R5, War Cry R5, Power Charge combo, Death Defier) is locked at top-tier, First Aid and Defence Break joining them at max rank completes the picture. The trade-off is on the heal side — one big charge instead of two small ones — which preserves the sustain pressure without letting him cheese low-HP situations indefinitely.

**Docstrings updated** to match the new locked behavior — both functions now explicitly note "locked at Rank 4" in their headers.

---


*May 2026*

**Death Defier — AP cost curve rebalanced.** Old curve was 3/3/4/4/5 AP across ranks 1-5, which felt punitive enough that players saved the skill for emergencies rather than using it. New curve is **1/1/2/3/4**. The skill now feels like an active part of combat decision-making rather than a panic button. Combined with the new Death's Apprentice rebound, this is a meaningful buff — but it's gated by being one-use per tournament and only reachable at level 5.

**River Spirit — discount changed from "always free" to "-1 AP per rank."** The old flat-0 cost made River Spirit functionally identical at every rank, so the path's reward stopped scaling with player investment. Now River Spirit applies a -1 AP discount at every rank, so river-path players still always pay less than regular players, but cost scales with the power of the ability. New river costs: rank 1-2 = 0 AP, rank 3 = 1 AP, rank 4 = 2 AP, rank 5 = 3 AP. The river path's identity (cheap casts, free at low ranks) is preserved while letting SP investment matter.

**New title — Death's Apprentice (renamed from Death Challenger).** The rank-5 Death Defier mastery title got a complete identity overhaul. Old "Death Challenger" framed the skill as defiance against death; new "Death's Apprentice" reframes it — death has *noticed* you, claimed you as a study, and reaches through your body to mark those who tried to kill you. Cold familiarity, not friendship. The mechanical effect is much stronger too: in addition to the existing -1 AP discount on Death Defier, the title now grants a **20% max HP psychic damage rebound** to the enemy whenever Death Defier triggers. Damage ignores defence (it's death's voice itself, not a physical strike). Sets up lore hooks for Game 2.

**Underworld dialogue on rebound.** Five flavor variants picked randomly when the rebound fires. The tone is ancient, bureaucratic, indifferent — death as a *bookkeeper*, not a friend. Each variant has a three-part structure: arena reaction (the ground trembles / pressure settles / dust rises), the voice itself (cold and exact — *"This one is not yours to take" / "The accounting is incomplete" / "I would see what you become"*), and an enemy reaction (psychic damage rendered as flavor — *"a name has just been written down"*). The 🕯️ candle replaces the ⚰️ tombstone — felt more like a vigil than a grave.

**Refactor — single source of truth for Death Defier AP cost.** New `_dd_ap_cost(hero)` helper added in main file. Both `activate_death_defier()` (casting code) and `skill_menu()` (display code) now call the helper instead of duplicating the cost calculation. Previously the same logic existed in two places — a maintenance trap. Discount stacking rule is now centralized: discounts can stack down to 0 AP, but only for River Spirit players. Non-river players always pay at least 1 AP — Death's Apprentice discount alone cannot make the skill free. Free casts remain the unique reward of the river path.

**`try_death_defier()` signature extended.** Added optional `enemy=None` parameter so the rebound knows what to hit. Three call sites updated: special-move death, basic-attack death, and DoT death. DoT case included intentionally — the DoT was inflicted by the enemy, so death still reaches through the apprentice and marks the source. Rebound is guarded by `enemy is not None`, so debug invocations cleanly skip it.

---

---
*May 2026*

**New title — True Jack of All Trades.** Awarded when the player reaches rank 2+ in all five core skills (power_strike, heal, war_cry, defence_break, death_defier). Where Jack of All Trades rewards the first three skills at rank 1 and the breadth pair (Chinker + Death Delver) rewards rank 1 across all five, this is the breadth capstone — the player who chose to spread investment evenly rather than master one. Buffs: +5 Max HP, +1 ATK, +2 DEF, +1 Max AP, +1 Adrenaline, +1 Berserk damage. Tier 3 in the score system, worth 250 points. Fires from both `show_skill_tree()` and `nob_interlude()`, so Nob's free rank-up can be the trigger.

**Endgame title buffs increased.** Guardian (Young Chimera kill) and Dark Champion (Patronus kill) were under-tuned for their tier-4 score value (500 pts). Guardian goes from +2 HP / +2 DEF to **+10 HP / +4 DEF / +1 ATK / +1 Max AP** — the defensive titan identity. Dark Champion goes from +2 ATK / +2 Max AP to **+5 HP / +1 DEF / +4 ATK / +4 Max AP** — the glass-cannon striker identity. Both now feel like the rare, run-defining rewards they're meant to be.

**Removed — Divine Blessing & Beast Gods' Blessing.** Both were dead scaffolding. Defined in `TITLE_DISPLAY`, `TITLE_BUFFS`, and `TITLE_SCORE_VALUES`, but never awarded anywhere in the codebase. Original intent overlapped with the actual ending titles (Guardian / Dark Champion), and the moral-choice "blessing" effect — the full-heal + 2 AP buff granted based on the player's path choice — remains as the in-fight effect it always was. Stripped from all three lookup tables. The tier-3 score header updated from "hereditary blessings" to "breadth capstone."

**River Spirit → Death Defier conversion bug — fixed.** Two related bugs. First, once the player invested any SP into Death Defier, the displayed name still showed as "River Spirit" everywhere — skill menu, HUD, status panel, activation flavour text, post-revival message. Second, and worse: the survive-HP calculation forced rank=1 for any river-flagged hero, so ranking Death Defier from 1 to 2 expecting 10% survive HP still gave 1 HP because the river flag overrode actual rank. Root cause was a flag doing double duty — `death_defier_river` gated both the displayed name AND the 0-AP / -1 SP discounts, and the conversion code intentionally kept it True past rank-up to preserve the discounts. Fixed with two helpers: `_dd_display_as_river(hero)` returns True only when rank == 0, and `_dd_effective_rank(hero)` returns 1 for the rank-0 starter blessing but actual rank once invested. Five display call sites updated. The 0 AP activation cost and -1 SP per rank discount still persist past rank-up — those are the river path's permanent gift, intentional design.

**Nob's training now fires skill mastery.** Bug — Nob's free rank-up bypassed the title-check pipeline, so taking Power Strike from rank 4 to rank 5 via Nob silently skipped the Brawl Master title award. Affected all five mastery titles (Brawl Master, Combat Medic, Charismatic Speaker, Armor Piercer, Death Challenger). `nob_interlude()` now calls `check_skill_mastery(warrior, key)` and `check_true_jack_of_all_trades(warrior)` after applying the rank-up. Both checks idempotent — guard at function top prevents double awards.

**XP curve — level 1→2 raised from 10 to 15.** With the increased XP rewards from the recent monster balance passes, level 5 was being hit before the Fallen Warrior fight, undermining the level-cap-as-pacing-tool design. The 1.75 scaling carries through, so the new curve is 15 → 26 → 45 → 78 (cumulative 164 to hit level 5, was 106). The ~55% bump pushes level 5 reliably past Fallen.

**Walking Staff — `atk_max` lowered from 2 to 1.** Range is now 0 / 1 ATK with +1 DEF. Even the Rusted Sword (poor rarity, 1-2 ATK) felt like only a sidegrade before. Now the staff is clearly the "carried it from home" placeholder it's meant to be — any arena weapon drop is an upgrade.

**Overseer dialogue — temptation rewrite.** The post-Fallen Overseer line "What you are feeling is sentiment. Sentiment is a luxury the arena does not permit." read like a debate-team rebuttal rather than a tempter's voice. Replaced with: *"Their voice settles into your bones, smooth and unhurried. Every word coaxes you toward agreement, as if compliance were the only natural answer."* Better fits the moral-choice tension — the Overseer's words pulling the player toward compliance, almost hypnotic.

**End-of-run score display — total damage prominence.** The score sheet was technically showing `Damage Dealt (350)` next to the `+175` score contribution, but the raw totals were easy to miss as parenthetical labels. The Combat Performance section now leads with prominent **Total Damage Dealt** and **Total Damage Blocked** rows, separated from the weighted score contribution by a divider. Both raw values and scored values are now visible — players can see what they actually did AND how it scored.

**`titles.py` — `award_title_with_buff()` extended.** Previously only handled HP / DEF / ATK / AP stat keys. Now also handles `perm_special` (adrenaline) and `berserk_bonus`, enabling the True Jack of All Trades title to deliver its full buff package via the same standard mechanism.

**File structure.** `Journey_To_Winter_Haven_v_06_08.py` moved to `Old .6 builds/`. New file is `Journey_To_Winter_Haven_v_06_09.py`. `titles.py` and `score.py` updated alongside.

---

### Merchant Shop — full implementation

**New module — `merchant.py`.** The arena merchant in the round 4-5 interlude is now a working shop, replacing the prior "(wip)" placeholder. Single-visit only — the player gets one shot at the catalog, has to plan their gold accordingly. Stock is generated fresh at scene entry and persists for the duration of the visit; sold items stay sold; potion stock decrements per purchase. Closes the long-standing economy loop where gold accumulated with nowhere meaningful to spend it.

**Stock per visit.** 3 weapon types, 2 armors, 2 trinkets, full potion lineup. Weapons drawn from the existing pool (Rusted Sword, Imp Trident, Goblin Dagger, Goblin Shortbow, Goblin War Blade) with variant rolls — Javelina Tusk removed and reclassified as a crafting component. Armors and trinkets are new merchant-only basic items, no rarity variants. Potions cover Heal/Super Potion, AP/Super AP, Antidote, Burn Cream, plus two new types — Cure-All and Elixir.

**Weapon variant rolls — guaranteed normal, optional uncommon and rare.** The merchant has been "holding back the good stock" for late-tournament champions, so he doesn't peddle poor-tier rusted-junk — poor rarity is excluded from the merchant entirely. For each of the 3 weapon types drawn per visit, a normal-rarity listing is guaranteed. On top of that, two independent rolls determine whether the merchant also offers higher tiers of the same weapon: 50% chance of an uncommon variant, 25% chance of a rare variant. This means a single weapon type can appear at 1, 2, or 3 rarity tiers — and the player can pick the rarity their gold can afford. Empirical distribution: ~37% of weapon types appear normal-only, ~37% as normal+uncommon, ~13% as normal+rare, ~13% as all three. Total weapon listings per visit range from 3 (everyone rolls no/no) to 9 (everyone rolls yes/yes), averaging ~5.25. Substantial buff over the prior random-weighted model — rare gear is now a real possibility most visits, but you might also walk in to find three plain normals if luck isn't with you. Single-visit shop means no compounding effect.

**Expandable menu for weapon variants.** With weapon listings potentially expanding to 9 per visit, a flat list would clutter the catalog. Multi-variant weapons now render as a single parent line with a `[+]`/`[-]` indicator and "(N of N variants)" hint — click the parent number to expand the variants inline beneath it, click again to collapse. Variants get sub-letter codes (`1a`, `1b`, `1c`) so the player can tell at a glance which sub-items belong to which parent. Single-variant weapons skip the expand step entirely — they render flat with their price and stat summary visible, and clicking the number goes straight to buy-confirm. Armors, trinkets, and potions also stay flat. Keeps the catalog scannable in both the everyday case (3-5 weapon listings) and the maximum case (9 weapon listings, 4 of which would be Rusted Sword tiers if luck loaded).

**Pricing — anchored against ~60g typical run total.** Equipment by rarity: normal 18g, uncommon 35g, rare 65g. Tier 1 armor 15g through tier 4 80g (Frost-iron — aspirational, more than most runs yield). Trinkets 25-30g flat. Potions 5-30g. Sell-back is half buy-price, rounded down, 1g floor. Sell-back gold goes to `warrior.gold` only — NOT `total_gold_earned` — so reselling gear doesn't artificially inflate the score system's lifetime-earnings bonus.

**Four new merchant-only armors — DEF only, no HP, fixed tiers.** Copper Scale Vest (+1 DEF, 15g), Bronze Hauberk (+2 DEF, 30g), Iron Cuirass (+3 DEF, 50g), Frost-iron Cuirass (+4 DEF, 80g). DEF-only is intentional: the future crafted armor path (using Wolf Pelt et al.) will provide HP. Store-bought is the dependable defensive baseline; crafted is the upgrade path with HP and procs. Tier 1-3 follow copper/bronze/iron metallurgy progression. Tier 4 ties to the world's frost-and-ash atmosphere.

**Four new merchant-only trinkets — single-stat each.** Stoneheart Pendant (+10 max HP, 25g), Tiger Fang (+2 min/max ATK, 30g), Stoneskin (+2 DEF, 25g), Spirit Crystal (+2 max AP, 30g). Drop-table trinkets (Charged Jagged Rock, Waterlogged Stone) keep their rarity rolls and complex charge mechanics — they remain drop-only. Merchant trinkets are the simple, reliable, "I need exactly +2 ATK right now" line.

**Two new potions — Cure-All Tonic and Elixir.** Cure-All (15g) clears poison, burns/fire stacks, acid stacks, paralysis (only paralysis-source `turn_stop` — won't strip psychic-source stops), and blindness. Does NOT clear psychic charge. Elixir (30g) is 50% HP + 50% AP combo restore — the "I need everything right now" premium. Both potions added to `Warrior.__init__`'s default potion dict, the `potion_labels` display map, the use-potion handler in `use_potion_menu`, and the debug potion menu (items 13-14; quick-fill hotkey moved 13 → 15).

**Mega/Full potions deliberately excluded from merchant stock.** Too premium for an arena vendor — those stay in the loot/reward economy.

**Sell-back system.** Player can sell unequipped non-blocked inventory at half price. Crafting components (Wolf Pelt, Dire Wolf Pelt, Poison Sac, Fire Sac, Acid Sac, Soul Pendant, Javelina Tusk) are listed in the sell menu but blocked from sale, with a flavor refusal pointing the player at the future crafter: "*That's a crafter's job, not mine. Take it to the workshop.*" No-resale list also includes boss drops (Tainted Champion's Breastplate, Chimera Scale, Lightrender, Destiny Definer), the prologue Walking Staff (sentimental), and Frostpine Tonic.

**Reclassification of existing drops as crafting components.** Wolf Pelt, Dire Wolf Pelt (previously equippable armor), Poison Sac, Fire Sac, Acid Sac, Soul Pendant (previously equippable accessories), and Javelina Tusk (previously a weapon) are now crafting components. They still drop from the same monsters, still equip into their respective slots if forced, but the merchant won't buy them. The future crafter (currently still a placeholder) will be the destination for selling and combining components. This is groundwork for the crafting system, not a complete implementation.

**Wired into `arena_quarters_interlude`.** The "(wip)" tag dropped from option 5; the placeholder text replaced with `merchant_stock = merchant_scene(warrior, stock=merchant_stock)`. The interlude holds onto the stock dict across choice iterations — first visit rolls fresh inventory, subsequent visits reopen the same catalog with sold items still sold and potion counts decremented. Lets the player leave the merchant to check their bag and come back without losing the catalog or being able to re-roll for better stock.

**Module style.** `merchant.py` follows the same pattern as `gold.py` / `score.py` / `titles.py` — module-level config dicts at top, public functions exposed at the bottom, lazy main-module imports to avoid circular import issues. Documentation comments inline mark the design decisions (why DEF-only armors, why uncommon-leaning rarity, why merchant doesn't refactor `make_loot()`, etc.).

---

---

## v0.6.08 — Score System, Patronus Rebalance & The Gooed One
*May 2026*

**New module — `score.py`.** End-of-run scoring system with a 6-tier rank (S/A/B/C/D/F). Designed to be RNG-resistant, tied to actual difficulty defeated rather than fight count, and rewarding engagement with all systems (combat, gold, titles, potions, luck). Mirrors `gold.py`'s design philosophy — same `cap_rounds` thresholds for speed bonuses, same per-tier weighting principle, same anti-grinder caps.

**Per-fight scoring — threat budget.** Each defeated monster yields a base score equal to its threat value: `HP + (max_atk × 3) + (defence × 2) + (max_ap × 2)`, with AP capped at 8 to handle Chimera's sentinel value. A Hardened Green Slime is worth 40 base; a Goblin Warrior is worth 89; Patronus is worth 205. Five Green Slimes (90 total) is roughly equivalent to one Goblin Warrior — exactly as it should feel.

**Per-fight bonuses.** Speed bonus +threat × 0.5 if cleared within `cap_rounds`. Drag penalty -threat × 0.3 if the fight exceeds `penalty_start`. Berserk +20, Death Defier +50, close-match +threat × 0.5 if surviving at ≤20% HP. Per-fight floor: never below `threat / 2`, so a hard fight is never worthless even if it took forever.

**Run-wide bonuses.** Damage dealt × 0.5 (capped at 1000 contribution to prevent grinder exploits), damage blocked × 0.5 (capped at 500). Gold scored from `total_gold_earned` — a new lifetime field that never decreases on spending, so spending isn't punished. Player level × 25 per level above 1.

**Title scoring — tiered by actual difficulty to earn.** Tier 1 (50 pts each): Jack of All Trades, Chinker, Death Delver — all natural early progression. Tier 2 (150 pts): Champion of the Arena. Tier 3 (250 pts): River Warrior (RNG-gated 30% survival roll), all five skill-mastery titles (rank-5 dedication), and the two hereditary blessings. Tier 4 (500 pts): Guardian and Dark Champion — true ending titles. Fate titles get their own table — most at 50, Coward at 25, **The Gooed One at 1 (the eternal joke).**

**Luck bonuses.** Jackpots × 50 each (level-up specialization rolls). Bookie intimidations × 25 each (both luck and skill — d20 18+ during the bookie encounter).

**Potion bonuses.** All regular potions × 5 each, capped at 100 total contribution — rewards conservation without enabling hoard-and-skip exploits. Frostpine Tonic awarded separately at +25 if saved (Elwyn's gift, unique starting item).

**Outcome multipliers — good path compensated.** Chimera victory ×2.1, Patronus victory ×2.0, Intervention ×1.5, regular Defeat ×1.0. The 0.1 bump on Chimera victory exactly compensates for the no-gold reward on the good path — defying the Beast Gods costs you ~100 gold's worth of score, the multiplier puts it back. **Goo death** also adds a +1 flat pity bonus post-multiplier, because we believe in you. Mostly.

**Rank thresholds.** S 4500+, A 3000+, B 1200+, C 500+, D 150+, F 0+. Tuned to map to outcomes: F-rank is "died early," D-rank is "got somewhere," C-rank is "average run," B-rank is "intervention save," A-rank is "beat the final boss," S-rank is "clean kill with mastery titles."

**Patronus War Cry — converted to percentage scaling.** Was flat +5 ATK; now 50% of `max_atk` (min +1) for 3 turns. Boss-tier scaling exceeds player War Cry Rank 5 (35%). At base stats: +6 ATK (was +5). Future-proofs scaling — if Patronus's base ATK ever rises (sequel/arena tiers), the buff scales automatically.

**Patronus Power Charge — buff scaling fix.** Damage component unchanged (1.5× attack — keeps the "weaker combo" intent). Buff component now applies 25% of base `max_atk` (was flat +3) for 2 turns — half of full War Cry's 50%, reflecting the cost of doing two moves at once. Also fixes a subtle stacking issue: buff calculation now uses base ATK rather than potentially-buffed ATK, so chaining Power Charge with active War Cry math is clean.

**Patronus Victory — +100 gold reward.** The Beast Gods leave 100 gold at your feet. Compensates evil-path payout vs. good-path's score multiplier and gives the dark ending a tangible reward beyond the title and Tainted Breastplate.

**The Gooed One — new fate title.** Awarded when the player dies to a regular (non-Chimera) Green Slime while still having unused healing options (heal/super/mega/full potion, antidote, Frostpine Tonic, or learned First Aid). Replaces the standard Fallen Champion sequence with a custom roast — the crowd boos, the bookkeeper refunds bets, the slime nudges your corpse to ask if you're okay. Designed for the "death by my own stupidity" scenario that became possible after the Hardened Slime tier rebalance gave them real teeth. Death Defier / River Spirit interaction is documented inline — title only fires after Death Defier has had its chance to save the player.

**End-of-run flow consolidation.** Fixed a bug where stats displayed twice on combat death — both `battle_inner` death paths were calling the full end-of-run sequence, then `arena_battle` was calling stats again on top. Now `arena_battle` owns all post-death wrap-up; `battle_inner` death paths only log the death and return False.

**Demo-end "thanks for playing" sequence.** Combat death now ends with a proper demo close: stats → score → optional combat log → "Thank you for playing" banner → tailored retry encouragement → "More content coming soon" → press-Enter exit. Two distinct retry tones — cheeky for Gooed One ("Better luck next time, Goo Guy"), solemn for regular Fallen Champion ("The Beast Gods have claimed another champion").

**"Well fought, warrior" intervention send-off.** When the player survives 4+ cycles against Young Chimera or Patronus and earns the intervention save (without landing the killing blow), they now see a tailored "you proved yourself, care to try again?" message before the standard demo close. Two distinct tones — Chimera's path heroic and hopeful, Patronus's path darker but still encouraging retry. Overwhelmed defeats (cycles < 4) keep the original framing.

**Boss fight close paths fixed.** `chimera_fight` and `patronus_fight` had inverted score order — was thanks-for-playing → score, now score → combat log → thanks-for-playing → press-Enter close. Matches `arena_battle`'s order across all paths.

**`gold.py` — `award_gold(warrior, amount)` helper.** New convenience function that adds to both `warrior.gold` (current pouch) and `warrior.total_gold_earned` (lifetime, never decreases). All 4 bookie sites and all 3 main-file gold sites updated to use it. Single source of truth for gold tracking.

**File structure.** `Journey_To_Winter_Haven_v_06_07.py` moved to `Old .6 builds/`. `score.py` added as a new top-level module alongside `gold.py`, `combat_log.py`, `monsters.py`, `titles.py`, and `shared.py`.

---

## v0.6.07 — Rot System, Weapon Identity Pass & Gold Overhaul
*May 2026*

**New status effect — Rot.** A new damage type distinct from poison and all existing DoTs. Rot drains max HP rather than current HP, making recovery harder as the fight goes on. Two separate versions exist: player-inflicted (Rusted Sword) and enemy-inflicted (Brittle Skeleton / Young Chimera).

**Rusted Sword redesigned around Rot.** Defence removed across all rarities. Poison proc replaced with Rot proc — 15% chance at poor (no proc on other tier 1 weapons at poor, but the payoff is only -1 max HP so it earns the exception), 25% at normal, scaling to 90% at mythril. Each proc applies stacks and HP drain per stack, capped at 30% of the enemy's max HP. Resets between fights.

**Walking Staff — starter rarity, atk_min lowered.** Rarity changed from `poor` to a new `starter` rarity that displays no icon and no rarity prefix — shows as just "Walking Staff." `atk_min` dropped from 1 to 0 so the staff can whiff, making it feel unreliable and giving the Rusted Sword a clearer identity despite both being tier 1.

**Brittle Skeleton special renamed Rot Thrust.** Previously Precise Thrust. 50% chance to apply rot on use — each proc drains 20% of the player's current max HP, stacked, capped at 50% of player base max HP. Stronger variants get 2–3 special uses based on HP tier.

**Young Chimera — Rot Thrust as borrowed move.** When Chimera draws the Brittle Skeleton move it now draws Rot Thrust. Proc chance 75%, cap raised to 60% of player base max HP. Spawn flavour updated when this move is drawn. Defeat intervention only clears rot if Rot Thrust was drawn.

**Rot clearing rules.** Clears on: regular rest (max HP restored, no HP heal), round 4–5 long rest (full restore), Patronus intervention (full restore), Chimera intervention if Rot Thrust was drawn (full restore), Rank 4+ First Aid (max HP restored, no HP heal). Does not clear on level up.

**First Aid rank 4 — rot cure with heal penalty.** 40% heal reduced by the percentage of max HP lost to rot. If 40% of max HP was rotted, the effective heal becomes 24%. Punishing but fair.

**Frostpine Tonic — full rot clear, no penalty.** Clears rot fully before healing so the 40% heal calculates on the restored max HP. No penalty. Mom's recipe beats the rot every time.

**Gold — variant bonus.** Hardened (+5g), Veteran (+10g), Elite (+15g) enemies now pay extra gold per level above normal. Baked into base gold so the floor reflects it. Shows in payout breakdown.

**Goblin Bookie — pickpocket tell removed.** The line revealing the exact amount stolen has been cut. Player sees "something feels off but you can't quite place it." The skim is silent.

**Run score shown on defeat.** `show_all_game_stats()` now fires on both defeat paths. Win or lose, the player sees their full performance rating and rank.

---

## v0.6.05 — shared.py Architecture & Input Standardisation
*May 2026*

**Architecture — shared.py extraction.** Core utilities, constants, and base classes migrated out of the main file into a new `shared.py` module. `SPECIAL_MOVE_NAMES`, `WIDTH`, `DEFENCE_BREAK_STATS`, all utility functions (`wrap`, `space`, `clear_screen`, `continue_text`, `show_health`, `hp_bar`), all combat helpers (`weak_defensive_block` through `full_defensive_block`, `lvl_bonus`, `ap_from_hp`, `scaled_xp_step`, `monster_math_breakdown`, `monster_deal_damage`, `get_ap_inflation`, `inflated_ap_cost`, `apply_turn_stop`, `try_death_defier`), all exception classes, and the `Equipment`, `Creator`, and `Monster` base classes now live in `shared.py` and are imported at the top of the main file. Second major architectural cut of the v0.6 era after `monsters.py`.

**New — End of Run Summary screen.** `show_end_summary()` displays a formatted recap at the end of each run: potions remaining, all equipped gear by slot, and unequipped loot in the bag. Gives players a clear picture of how their run went before the session closes.

**Input standardisation — yes/no → y/n throughout.** All player prompts game-wide switched from `yes`/`no` to single-character `y`/`n` responses. Confirmation prompts, dialogue choices, equip offers, tournament queries, weapon core equip — every interactive prompt updated. Reduces keystrokes and makes input feel snappier.

**Stat cap fix — level-up no longer lets stat dumps at level 5.** Stat cap per category is now `min(2, available points)` instead of a flat 2, preventing level 5's 5-point windfall from being poured entirely into one stat.

---

## v0.6.04 — Monster Balance Pass & Prologue Expansion
*May 2026*

**Balance — Tier 2 monsters buffed across the board.** All five Tier 2 enemies (Red Slime, Noob Ghost, Goblin Archer, Dire Wolf Pup, Javelina) received +5 HP, +1 ATK, +1 DEF, +1 AP, and approximately +10% XP. Previously they were noticeably weaker than Tier 3 enemies introduced earlier.

**Balance — Tier 3 monsters buffed across the board.** All five Tier 3 enemies (Wolf Pup Rider, Hydra Hatchling, Flayed One, Drowned One, Goblin Warrior) received +10 HP, +2 ATK, +2 DEF, +2 AP, and approximately +20% XP.

**Balance — Hardened level scaling doubled.** HP scaling increased from +5 to +10 per level; ATK and DEF scaling from +1 to +2 per level. Hardened enemies now feel meaningfully threatening at higher rounds.

**Balance — DoT hardened values increased.** Poison (Slime), Bleed (Savage Slash), Psychic Shred debuff duration, Psychic Drown damage table, and Acid Spit (Hydra) all received increased damage or duration on hardened variants.

**Story — Aldric sendoff deepened.** A flicker of concern added before "Eyes only" — hints the road to Winter Haven has been too quiet; merchants have mentioned it. Clasp rewritten from a backslap to a held shoulder moment.

**Story — Forest journey expanded to five beats.** Day 1 now opens with eerie animal silence. Day 3 added: no travelers on a road that should have them, slow creeping dread. Day 4 rewritten around deep loneliness. Arrival rewritten: distant city lights and sounds, camps outside rather than pushing through in the dark.

**Story — Elwyn rename and farewell rewrite.** Elwin renamed Elwyn throughout. Farewell scene rewrites her as warm and physical — a hug and a kiss on the cheek — with "Stay out of trouble. And don't dawdle." moved to her line. Aldric's section cleaned accordingly.

**Bug fix — Bo tackle path potion grant corrected.** Tackle path was granting only a heal potion but dialogue implied two potions. Corrected: tackle path grants heal only (dialogue updated to match); tree-branch path correctly grants both heal and AP potion.

**Bug fix — Skill investment loop stale prompt removed.** Phantom `input("Press Enter...")` in `show_skill_tree()` removed; players can now invest stat points back-to-back without an extra keypress.

---

## v0.6.03 — Monster Extraction, Dev Shortcut Refactor & Prologue Polish
*April 30, 2026*

**Architecture — monsters.py extracted.** All 18 monster classes (Green_Slime through Patronus), 51 special-move and AI/encounter functions, and 8 module-level constants moved out of the main file into a new `monsters.py` module. Main file shrank by roughly 2,175 lines (~13,255 → ~11,090). Resolves a latent Python 3.13 partial-module circular-import edge case using an explicit `__all__` export list. First major architectural cut since the v4.x extraction of `combat_log.py` and `titles.py`.

**Developer shortcuts — full parity at every prompt.** New `_try_dev_shortcut()` helper centralizes handling for `q` (restart), `c`/`combat` (jump to arena), and `debug` (open debug menu). Both `continue_text()` and `check()` now route through it, so all three shortcuts work at every story prompt — previously inconsistent (`q` only worked at choice prompts, `debug` only at choice prompts, etc.). Adding a new shortcut is now a one-place edit.

**Bug fix — restart no longer leaks state.** `intro_story()` on `RestartException` now fully replaces `GAME_WARRIOR` with a fresh `Warrior()` and clears the combat log. Previously the existing warrior was reused, leaking the player's name across the restart and causing the framing/name-prompt scene's `name == "warrior"` gate to fail — `q` would land the player mid-prologue with stale state instead of restarting cleanly from the top.

**Story — opening framing scene added.** Three short paragraphs at Ashenveil's eastern gate (cold morning, ash drifting from Frostveil Peak, "first quest — a scouting run") establish tone before the name prompt. Player gets to settle into the world before being asked who they are.

**Story — Aldric scene rewritten for scout mission.** Aldric now checks for buckles that catch light and pack straps that might rattle (visibility/noise hazards) instead of armor weak points (warrior hazards). Mission brief is observe-and-report: "Confirm the dungeon entrance exists. Watch what comes in and out for a day or two. Take notes. Then get back here." Followed by an explicit hard look: "Eyes only. You don't go inside. You don't pick a fight. You don't try to be a hero." Closing line is now "Don't dawdle. And stay out of trouble." Scene split across two screens (advice → exit) so the player isn't scrolling back to re-read.

**Story — forest travel expanded into a four-day trek.** Previously a single afternoon's walk; now five paced beats with daily clear_screen breaks: forest entry, first night camp (sheltered behind a fallen ash trunk, cold rations), day two (something in the trees), day four (rations and aching feet, "you'd trade your boots for a hot meal"), arrival at Winter Haven (legs screaming, ready for warm bed → "you never make it to the dungeon entrance"). Sells the trip's weight and earns the dropped-torch payoff scene.

**Lore canon — Frostveil Peak as semi-active volcano.** The peak vents fine grey ash from somewhere high on the mountain "that has never fully gone quiet." Ash drifts down to Ashenveil and through the Ashen Frost Forest. The "Ashen" naming is now layered: ash trees with pale grey bark + volcanic ash drift. Both meanings real, both canonical. LORE.md updated to reflect.

**Gameplay — Frostpine Tonic replaces starting heal potion.** Elwin's scene now sets `heal=0` and `frostpine_tonic=1`, lampshaded in-fiction: "(It replaces the basic heal flask you'd packed for the trip.)" Player enters the arena with one consumable, not two.

**Word polish.** "In the lee of a fallen ash trunk" → "sheltered behind a fallen ash trunk" (clarity). "Hand on your dagger" / "trade your dagger for a hot meal" → "hand on your walking staff" / "trade your boots for a hot meal" (Umbra carries no real weapons — sells the stripped-on-capture, bare-fisted-tournament setup).

---

## v0.6.02 — Player Name Prompt & Re-prompt Gating
*April 30, 2026*

**New — player names their character at the very start of the prologue.** `get_name_input()` is now called at the top of `ashenveil_prologue()`, gated by `if GAME_WARRIOR.name == "warrior"` (the Warrior() default). Hitting ENTER on an empty prompt defaults to "Umbra" — preserving the canonical name for players who don't want to choose. The hardcoded "You are Umbra" line in the Ash Hall paragraph is now `f"You are {warrior.name}"`.

**Re-prompt gating — name only asked once.** Five legacy `get_name_input()` call sites later in the story (cave/beastman intro, magical darkness, Bo introduction, frigid river rescue, River Warrior path) are now wrapped in the same `if name == "warrior"` gate. NPC dialogue lines that rhetorically ask "What is your name?" still play, but the input prompt itself is skipped when the player already named themselves at the start.

**Cleanup — dead loop removed.** `get_name_input()`'s outer `while True:` loop was unreachable past the first iteration (every branch inside returned). Removed along with an unused `global` declaration.

---

## v0.6.01 — Ashenveil Prologue & Frostpine Tonic
*April 2026*

**New — full pre-arena backstory scene.** `ashenveil_prologue()` introduces Umbra at 19, a greenhorn member of the Ashen Vanguard, sent on his first quest: travel to Winter Haven, confirm the dungeon exists, clear the first floor. His father Aldric (A-rank senior Vanguard) quietly arranged the mission thinking it was a safe first win for his son.

**Aldric sendoff scene.** Gruff, proud handoff at the city gate. Hands over the quest parchment, claps Umbra on the shoulder harder than necessary, and teases him about a girl in the market district before walking away mid-conversation with a "Don't dawdle."

**Elwin sendoff scene.** Quiet, warm. Umbra's mother presses a small flask into his hand. *"I made it myself. Your father never took one when he left for his first quest. You're smarter than he was."* She doesn't say goodbye — she just turns and walks back toward the house.

**New item — Frostpine Tonic.** Unique starting item gifted by Elwin. Restores 40% max HP, clears all status effects, and restores 2 AP. Cannot be bought, crafted, or found in Game 1. One use only. Reflects both parents — the heal and status clear is Elwin's herbalist craft, the AP restore is Aldric's warrior energy. Added to potions dict and fully implemented in `use_potion` handler. Locked from shops and loot tables.

**Ashen Frost Forest travel narrative.** Atmospheric passage from Ashenveil toward Winter Haven. Hints at danger without combat encounters — narrative flavor only. Named for ash-pale trees and frost creeping in from Forstback Mountain. The frost in the name is the first subtle hint of Winter Haven before the player ever arrives.

**Updated — `intro_story_inner()` forest opening.** Text now flows naturally from the new prologue. Umbra is now arriving rather than wandering lost.

---

## v5.13 — Flayed One Bug Fix & Boss Balance
*April 2026*

**Bug fix — Flayed One double-debuff.** `psychic_shred()` was applying a separate 25–50% ATK/DEF reduction on top of the charge system, reducing the player to ATK 1–1 and DEF 0. `psychic_shred()` is now damage-only when called by the Flayed One; all stat drain is handled exclusively by `_flayed_charge_tick()`. The Chimera retains its percentage debuff version.

**Chimera — `psychic_shred` debuff rebalanced.** Reduced from 60% to a flat 30% ATK/DEF for 4 turns. Prevents a death-spiral interaction with the DEF-below-zero 10% damage bonus mechanic.

**Chimera — Oppressive Presence added.** If the Chimera rolls `psychic_shred` as her Tier 3 move, the player starts the fight at –2 ATK / –2 DEF. Stats restored after fight ends.

**Patronus — passive damage reduction confirmed working.** The 30% passive damage reduction tied to the `shield_equipped` flag was already active and verified — no changes needed. Documented for clarity.

---

## v5.12 — Chimera Carapace Passive, Bug Fixes & Word Wrap Pass
*April 2026*

**Young Chimera — Chimera Carapace passive added.** The Chimera now has a permanent 20% reduction on all incoming player physical ATK rolls, applied before defence is calculated. If the Chimera's tier 3 draw is `psychic_shred` (Flayed One's move), the reduction increases to 35%. The higher tier is announced in the spawn flavour text. `chimera_atk_reduction` stored as a float on the enemy and read in `monster_deal_damage` via `getattr` default 0.0 — zero overhead on all non-Chimera enemies.

**Bug fix — Charismatic Speaker ATK drift.** `reset_between_rounds` was stripping a hardcoded flat 2 from player ATK after each fight, but the title applies `ceil(max_atk * 0.15)` which is 3 at ATK ≥ 14. Over a full run this caused permanent silent ATK inflation. Fixed by storing the exact bonus as `warrior.charismatic_speaker_bonus` at apply time and reading it back at strip time.

**Bug fix — Patronus Defence Break restore hardened.** `_restore_patronus_def()` is now called inside a `finally` block wrapping `battle(warrior, patronus)` — guarantees the DEF restore fires even if an unhandled exception escapes the fight.

**Word wrap pass — arena quarters NPC dialogue.** Five bare `print()` calls in the arena quarters interlude menu were missing `wrap()`: goblin bookie repeat line, orc guard both lines, crafter both lines. All wrapped. These were rendering without line breaks on narrow viewports (tablet/mobile).

---

## v5.11 — Chimera Move Overhaul & Title System Expansion
*April 2026*

**Chimera borrowed move system fully rebuilt.** Every move in the three tier pools now scales correctly when the Young Chimera uses it. The core fix was replacing the broken `chimera_double`/`chimera_extra_turns` pattern (which never fired for tier 1 or 2 moves) with consistent `hasattr(enemy, "chimera_tier1")` identity checks and dedicated helpers.

`chimera_triple()` added as a new helper — triples flat damage values on tier 1 moves. Used by Brittle Skeleton Thrust (base damage tripled, defence now applies when Chimera uses it) and Imp Sneak Attack (max ATK + 3 flat through defence, replaces the broken 54-damage chimera_triple bug).

**Per-move changes:**
- *Poison Spit* — physical hit uses Chimera ATK (14–18); poison DOT is 3–6/turn for 3 turns
- *Fire Spit* — fire DOT doubled to 4–6; burn stack extended to 3 turns
- *Goblin Cheap Shot* — 2 full missed turns; max ATK through defence
- *Wolf Pup Bite* — base roll replaced by Chimera ATK; bite bonus tripled via `chimera_triple`
- *Impact Bite* — Chimera ATK through defence + 4–8 true damage from doubled impact roll
- *Devouring Bite* — Chimera ATK through defence; heals half the pre-defence roll regardless of how much damage defence reduced
- *Ghost Life Leech* — 14–18 through defence + half the roll as true drain; Chimera can overheal to 1.5x
- *Paralyzing Shot* — uses Chimera ATK roll (was never scaling); 2 lost turns via dispatcher unchanged
- *Blinding Charge* — Chimera max ATK through defence; 2 full missed turns; dead `chimera_double` call removed from hobgoblin branch
- *Savage Slash* — is_chimera check fixed; bonus damage is half of 14–18 roll (7–9 true damage); bleed 6–10 for 3 turns now correctly fires
- *Hydra Acid Spit* — Chimera ATK through defence; acid stacks carry a `multiplier: 2` key; tick handler reads it for 6–10 per tick; defence erosion is -2 per hit (was -1)
- *Psychic Shred* — is_chimera check fixed; debuff % now correctly doubles; duration correctly extends +1
- *Psychic Drown* — is_chimera check fixed; AP inflation duration correctly extends +1

**Combo follow-through tiered.** `chimera_combo_bonus` now accepts a `tier` parameter. Tier 1 follow-through is 2–5, tier 2 is 5–10, tier 3 is 8–14. Dispatcher resolves tier from which pool the chosen move belongs to and passes it in. Pure damage tier 1 moves (Thrust, Wolf Bite) do not trigger combo follow-up — their 3x multiplier is punishment enough.

**Blind — First Aid prompt added.** While blinded, players with First Aid rank 2+ now see the same choice prompt as paralysis — use First Aid to cure it or struggle and lose the turn. Rank 1 or no First Aid still loses the turn with no option.

**Psychic debuffs removed from First Aid rank 5 clear.** `clear_all_status_effects` no longer calls `_clear_psychic_debuff` or `_clear_psychic_drown`. Psychic status effects are now uncleansable mid-combat by any current skill — reserved for Triage (rank 6+, full game). They still clear correctly in `reset_between_rounds` between fights. Rank 5 description updated to reflect this.

**Skill costs rebalanced.** Defence Break: 1/2/3/4/4 SP per rank. Death Defier: 2/3/3/4/5 SP per rank (was 2/2/3/4/5).

**Five skill mastery titles added** (full game rewards — require rank 5, effectively out of reach in the demo):
- *Brawl Master* (Power Strike 5) — +2 min/max ATK permanently
- *Combat Medic* (First Aid 5) — passive 10% max HP regen at end of each player combat turn
- *Charismatic Speaker* (War Cry 5) — +2 ATK for the entire fight, applied at fight start, stripped in `reset_between_rounds`
- *Armor Piercer* (Defence Break 5) — basic attacks reduce enemy DEF by 1 each hit
- *Death Challenger* (Death Defier 5) — Death Defier costs 1 less AP (floored at 1)

**Two skill breadth titles added** (realistic demo rewards — require rank 1 in qualifying skills):
- *Chinker* — unlocks when 4th skill is Defence Break: +1 ATK. If 5th skill unlocks it instead, awards alongside Death Delver.
- *Death Delver* — unlocks when 4th skill is Death Defier: +5 Max HP. If 5th skill unlocks it instead, awards alongside Chinker.
Both titles always awarded eventually regardless of build order. `check_breadth_titles(hero, skill_key)` replaces the old separate `check_chinker` / `check_death_delver` functions.

`check_skill_mastery()` added to `titles.py` — fires after every skill upgrade, checks if the upgraded skill just hit rank 5, and awards the matching mastery title.

---

## v5.09 — Polish & Systems Pass
*April 2026 | ~12,365 lines*

`offer_loot()` helper centralised all three drop points (main kill, DoT kill, Fallen Warrior) so players always see a full stat card and an immediate equip prompt with their current slot shown for comparison. Charged Jagged Rock moved from accessory to trinket slot so it can coexist with Waterlogged Stone, and rebuilt with a pool-based charge system, per-rarity charge cap, and a live HUD charge bar using rarity colours. Death Defier dialogue is now path-aware — River Spirit prayer on the good path, Beast Gods chant on evil, neutral otherwise. `show_run_score()` added to the demo end screen with a grand total damage breakdown split by basic, special, and DoT. Debug title grant menu added. Level-up stat cap scales with points available so a double level-up correctly allows two points per category. Fixed `dd_name` scope bug (UnboundLocalError on Death Defier available state), Chimera tier 5 special never firing, and Fallen Warrior XP not being granted via `animate_xp_results`.

---

## v5.08 — Moral Hook & Final Bosses
*April 2026 | ~12,000 lines*

`fallen_warrior_moral_choice()` implemented — the Fallen Warrior death scene with Beast God intervention and a crush/return essence split that locks in the player's path. Good path routes to `chimera_fight()` rebuilt as a true final boss (80 HP / 8 DEF / ATK 14–18, charge-based AI, Primordial Surge as an active move). Evil path routes to `patronus_fight()` now properly gated behind the choice. Tainted Blade corrupts Weapon Core in place on the evil path (Duskbringer or Destiny Destroyer). Both boss fights have full cinematic entry scenes with a heal, +2 temp AP, and status clear. Divine intervention threshold raised to 4 cycles for both fights. Detailed round-by-round combat log breakdown added including attack names, damage dealt/blocked, and per-effect DoT sources.

---

## v5.07 — Patronus Build
*April 2026 | ~11,000 lines*

Patronus fully implemented as the evil path final boss — 85 HP (+6 shield = 91 effective), DEF 4 (+6 shield effective), ATK 5–9, AP 7. Moveset includes Double Strike R5, War Cry R5, Power Charge combo, First Aid (random rank), and Defence Break (random rank). Desperation scaling at 50/60/75/90% special chance by HP threshold. Death Defier revives at 30% HP with shield stripped. Cycle-based Beast Gods intervention after 3 full cycles. Chimera AI overhauled with strict special/rest alternation, 25% basic feint on special turns, and a combat_cycles tracker reused by Patronus.

---

## v5.06 — Chimera Overhaul & Defence Break
*April 2026 | ~10,000 lines*

Chimera stats updated (HP 75, ATK 7–12, DEF 6, AP 7). Weighted move selection with turn-count escalation, last-used penalty, and AP filtering. Primordial Surge added as a signature breath attack — 3 charges, no recharge, rest-turn only, with permanent stat degradation per charge. Defence Break skill fully built with SKILL_DEFS entry, combat function, tick, and `_award_defence_break()` wired into both Fallen Warrior kill paths. River Spirit renamed from Death Defier for the river path. Goblin Shortbow replaces Paralyzing Arrow as a weapon drop. Boss drops given fixed stats with no rarity variance.

---

## v5.05 — Bug Fixes & Skill System Upgrade
*April 2026*

Critical `import math` crash in `player_basic_attack` fixed (local import shadowed module-level import). Charged Jagged Rock stale stats on hardened enemies fixed. All four skills capped at rank 5. SKILL_DEFS upgraded with `rank_descs` dict and `tier2_name` field per skill. `get_skill_desc()` helper added with sliding two-rank lookahead window and tier 2 locked hint at rank 5.

---

## v5.04 — Goblin Warrior (Tier 3)
*April 2026 | ~9,400 lines*

Goblin Warrior added (30 HP, 5–9 ATK, DEF 4, AP 3) — completes the goblin ladder. Savage Slash special move: 33% independent proc after basic attack, bonus damage equal to half the basic roll bypassing defence, plus 2 bleed stacks. `warrior_bleed_dots` stack system added separately from Javelina tusk bleed. Goblin War Blade weapon drop added with per-rarity bleed scaling.

---

## v5.03 — Drowned One, Waterlogged Stone & Inventory Overhaul
*April 2026 | ~9,100 lines*

Drowned One added (Tier 3 — 27 HP, 5–8 ATK, DEF 3, AP 3). Psychic Drown special inflates all skill AP costs by +1 per stack (max 3 stacks); punishment fires flat true damage if player can't afford any skill. Waterlogged Stone trinket added — absorbs 1 charge per enemy special move from any enemy; player spends a turn to release charges and restore AP; persists between rounds. Trinket equipment slot added to Hero. `Equipment.full_detail()` loot card method added. `inventory_menu` inspect commands added (`i#`, `iweapon`, etc.). `_stone_usable()` helper wires the stone into both rest menus dynamically.

---

## v5.02 — Flayed One & Psychic Shred
*April 2026 | ~8,900 lines*

Flayed One added (Tier 3 — 23 HP, 4–6 ATK, DEF 2, AP 2). Psychic Shred special: 25% ATK+DEF reduction (30% hardened), 2-turn duration, stacks to 50%/60% on second hit, hard 90% ceiling, max 3 uses per fight. Charged Jagged Rock accessory added (Flayed One drop) with ATK+DEF debuff proc. `show_combat_stats()` debuff section fully rewritten — all active debuffs now shown with tactical detail including pending tags and before/after values.

---

## v5.01 — Title System & Fallen Warrior Desperation
*April 2026 | ~8,700 lines*

Title system extracted to `titles.py` module. `active_title` attribute added to Hero; titles carry display names via `TITLE_DISPLAY`. Jack of All Trades title added — unlocks when Power Strike, First Aid, and War Cry all reach rank 1, grants +1 to HP/ATK/DEF/AP. `_switch_title_menu()` added to rest menu when 2+ titles owned. Fallen Warrior desperation system added — Defence Warp trigger chance now scales with HP thresholds (10/25/50/75%) via `fallen_warp_should_trigger()`, replacing the flat 33% roll, with guaranteed 1-turn cooldown after each trigger.

---

## v4.27 — Loot System Complete, Balance Tuning
*April 2026 | ~8,700 lines*

The loot system is now fully functional across all 14 monsters. The Acid Sac was redesigned with a tiered DEF erosion mechanic that mirrors how the Hydra Hatchling's own acid spit works. Hydra tick damage bumped up. Fallen Warrior HP raised to 60 with 5 AP. Debug menu expanded with a unified Loot Manager, full Potion Menu, and Restore AP option.

---

## v4.22–v4.23 — Hidden Boss, Paralyze Overhaul, Major Bug Pass
*March 2026 | ~8,400 lines*

Young Chimera added as a hidden optional boss with a random elemental attack and a divine intervention mechanic for close fights. Paralyze rebuilt as a true multi-turn lockdown with chain guards and a mid-combat First Aid cure option. Weapon Core split into two player-chosen forms on drop (Defensive or Offensive) with narrative weight. Major bug pass fixed burn cream, level-up jackpot, double armour stacking, and several silent failures.

---

## v4.21 — Class Refactor, Combat Log, Module Split
*March 2026 | ~7,400 lines*

First time the project used multiple files. The Hero/Warrior/Creator class hierarchy was cleaned up so Warrior properly owns its own systems, laying groundwork for future Mage and Thief classes. A full combat log system was wired into every stage of battle — turn headers, player choices, enemy actions, DoT ticks, and death events all recorded and viewable in-game.

---

## v4.11–v4.20 — Loot System Built from Scratch
*2025–2026 | ~6,700–7,500 lines*

The entire loot and equipment system was built across this stretch. `Equipment` class introduced with weapons, armor, and accessories. `make_loot()` and `roll_rarity()` added. Sac accessories (Poison Sac, Fire Sac, Acid Sac) implemented first, then all Tier 1 weapon and armor drops. `equip_item()` / `unequip_item()` added for proper routing. Accessory attacks split from weapon attacks so elemental procs and weapon procs are handled cleanly. Round number wired into the loot system so drop quality scales with progression. Multi-dot rare+ sacs and 6-tier rarity ladder finalised.

---

## v3.18 — Last Stable GitHub Release
*Early 2026 | ~5,600 lines*

Last pushed version before the v4 development cycle. Complete game loop across 5 rounds with a full Tier 1 and Tier 2 monster lineup, working skill tree, berserk/rage system, rest phase, Death Defier, and basic potion system. Equipment framework in early stages.

---

## v3.12–v3.15 — Skills, War Cry, Heal & Debug Tools
*2025–2026 | ~4,800–5,400 lines*

Power Strike, War Cry, and Heal (later renamed First Aid) added as fully rankable skills with AP costs. Death Defier skill introduced. Skill editor added to debug menu. Blind damage multiplier and goblin bookie payout added. `battle()` / `battle_inner()` separation formalised.

---

## v3.2–v3.4 — Full Monster Roster Complete
*2025 | ~4,150 lines*

Full Tier 1 and Tier 2 monster lineup finalised: Green Slime, Young Goblin, Goblin Archer, Brittle Skeleton, Imp, Wolf Pup, Dire Wolf Pup, Red Slime, Fallen Warrior, Noob Ghost, Wolf Pup Rider, Javelina. All monsters have unique special moves. Berserk meter, Death Defier, and trainer stat point scene in place. `GameOverException` added.

---

## v0.144 — Tier 2 Monster Line Complete & Special Moves
*2025 | ~3,650 lines*

Goblin Archer, Wolf Pup Rider, Javelina, and Brittle Skeleton added. Turn stop / paralyze system introduced with `apply_turn_stop()` and `resolve_player_turn_stop()`. Full and partial block flavour text functions added. Individual monster special moves implemented across the full roster.

---

## v0.141–v0.143 — Warrior Class & Tier 2 Roster Begins
*2024–2025 | ~3,200–3,500 lines*

`Warrior` subclass split from `Hero` — first appearance of the dedicated player class. Ghost/Noob Ghost, Wolf Pup Rider added. Red Slime introduced. Tier 2 monster work begins. Build numbers at this stage tracked as sequential file versions (141, 142, 143).

---

## v0.136 — Berserk Meter, Poison & Debug Menu
*2024 | ~2,930 lines*

Berserk meter UI added. Poison status effect introduced. Debug menu expanded. Level-up menu, potion menu formalised. Monster names begin differentiating (Green_Slime, Young_Goblin etc. replacing generic Slime/Goblin).

---

## v0.12 — Rage System, Berserk & Rest Mechanic
*2024 | ~1,920 lines*

Rage system implemented — HP-based tiers at 75%, 50%, 25%, 10% with escalating damage bonuses. Berserk mode introduced as the rage peak state. Rest mechanic added between rounds. Universal developer shortcuts added (q to restart, c to jump to arena). `RestartException` and `QuickCombatException` introduced.

---

## v0.08–v0.09 — Arena Combat & Class Foundation
*Late 2024 | ~660–725 lines*

First structured arena combat loop. Creator → Monster / Hero class hierarchy established. Basic monster roster: Slime, Goblin, Skeleton, Wolf, Fallen Hero. Attack rolls, XP, gold, defence (informational), and essence tracking in place. Foundation that everything since has been built on.

---

## The Origin — Pre-Architecture Prototype
*August–October 2025*

Three dated files mark the true starting point of the project before the proper class hierarchy took shape.

**August 6** (`battle_simulater_pc_update_August62025.py`, 590 lines) — The earliest surviving build. A `Creator` base class exists but `Skeleton` is just `pass`. Combat is a series of standalone functions. Global variables track gold and HP. Comments show active learning in progress — notes about how `super()` works, questions about gold tracking. This is where it all started.

**September 17** (`arena_battler_sept_17_2025.py`, 763 lines) — `clear_screen()`, `continue_text()`, and `check()` introduced — utility functions that still exist in the game today. A `main()` function wraps the game loop. The tournament intro story appears for the first time. Gold and essence tracking via globals.

**October 2** (`arena_battler_October_2_2025.py`, 763 lines) — Near-identical to the September build, a stable checkpoint before the architecture push that followed.

## v0.8.04 — Seasonal Collectibles System
*August 11, 2026 | Session 28 | 4 seasonal events, 8 monsters, Collection Book, permanent score multipliers*

Built `collectibles.py` (1,963 lines) — a full seasonal event system with real-world month detection, persistent collection tracking (seasonal_data.json), and a Collection Book with permanent score multiplier rewards. August: Birthday Cake replaces Frostpine Tonic (+50 if saved, +0.10 collection mult). March: Tome of Knowledge found in explorable bookshelf room (skill rank-up, +0.10 mult). October: 4-tier Halloween roster (Jack O'Lantern/Trickster/Werewolf/Horseman) with unique gear drops forming a 4-piece Halloween Warrior set — Dread Aura set bonus (guaranteed first-turn fear, 25% per turn after, +0.25 mult). December: Winter Solstice 4-tier roster (Elf/Gingerbread/Frosty/Krampus, +0.25 mult). Max permanent bonus: +0.70 across all collections. Integration hooks documented but not yet wired.

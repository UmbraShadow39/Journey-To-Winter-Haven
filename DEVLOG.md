# Journey to Winter Haven — Developer Log

Full version-by-version development history. For a quick overview see [CHANGELOG.md](CHANGELOG.md).

Entries are ordered newest to oldest. Era headers mark major version milestones.

---

# ── v0.8 ERA — Terminal Polish & Quest Foundations ──────────────────────

## v0.8.18 — Orc Private (T3 Champion), Blood Frenzy Charm & Cooldown Trinket System
*December 2026 | Session 45*

### Context
The Champion difficulty's T3 roster needed a true heavy-hitter — an orcish soldier
that fights with discipline but can erupt into a blood-fuelled frenzy. The Orc Private
also introduces the game's third trinket archetype: cooldown-based activatables,
sitting alongside charge-based (Waterlogged Stone) and consumable (Trinket of Berserk).

### Orc Private Monster (monsters.py — already existed)
- Class: `Orc_Private` — T3 Champion-exclusive alpha_regular
- Stats: HP 42, ATK 6-11, DEF 3, AP 4, XP 40
- Special: `blood_frenzy()` — converts own DEF to ATK bonus for one massive strike,
  DEF restores on its next turn via `_tick_blood_frenzy()`
- AI: `alpha_regular` — guaranteed special on turn 1, 50% chance after
- Registered in `MONSTER_TYPES` as `(Orc_Private, 3, "champion")`

### Blood Frenzy Charm — Cooldown Trinket (equipment.py, shared.py)
New trinket type with per-rarity scaling:

| Rarity    | DEF→ATK % | Cooldown |
|-----------|-----------|----------|
| Poor      | 20%       | 3 turns  |
| Normal    | 30%       | 3 turns  |
| Uncommon  | 40%       | 3 turns  |
| Rare      | 50%       | 2 turns  |
| Epic      | 60%       | 2 turns  |
| Legendary | 70%       | 1 turn   |
| Mythril   | 80%       | 1 turn   |

Design: activation sacrifices DEF for a powerful immediate attack. DEF drops for 1
turn then auto-restores. Minimum 1 ATK bonus guaranteed (floor prevents zero-DEF
waste). Equipment class gained 5 new attributes: `def_convert_pct`, `charm_cooldown`,
`charm_cd_left`, `charm_def_lost`, `charm_active`.

### Combat Integration (combat_core.py, combat_boss.py, combat_attacks.py)
- `use_blood_frenzy_charm(warrior, enemy)` — calculates DEF conversion, applies
  penalty, fires `player_basic_attack()` with boosted ATK, removes ATK bonus after,
  starts cooldown
- `tick_blood_frenzy_charm(warrior)` — restores DEF if `charm_active`, ticks cooldown
- `trinket_is_charm` flag — third detection type alongside `trinket_is_charge_based`
  and `trinket_is_consumable`
- Menu label shows "Blood Frenzy (Ready)" or "Blood Frenzy (CD:X)"
- Cleanup in `reset_between_rounds()` — restores any lingering DEF loss, resets cooldown
- 4 custom attack flavour lines for Orc Private basic attacks

### Debug & Bestiary (debug.py, bestiary.py)
- Orc Private: monster spawner #27, tier 3 (Champion-exclusive)
- Blood Frenzy Charm: loot manager #51 (uses existing `make_loot` path)
- Bestiary entry added by Nathan (Session 45)

### Files Changed (7)
`shared.py`, `equipment.py`, `combat_core.py`, `combat_boss.py`,
`combat_attacks.py`, `debug.py`, `bestiary.py`

---

## v0.8.17 — Frost Bolt Rework, Berserk Nerf, Magic Damage Tracking
*December 2026 | Session 44*

### Context
Frost Bolt's learning flow was clunky — trading the Frost Ring to the Lady of
Winter meant losing Ice Bolt access and felt punishing. The rework separates
learning (skill tree, 1 SP) from ranking up (shards at the Lady's shop) and
preserves the ring. Berserk had become overpowered — once triggered at ≤10% HP,
kill extensions meant it rarely wore off, making late-game fights trivial.
Magic damage (Frost Bolt, Blizzard Bolt, Ice Bolt) wasn't feeding into the
score's damage tracker at all, so champion runs showed misleadingly low damage.

### Frost Bolt Learning Rework (hero.py, collectibles.py)
Complete overhaul of how players acquire and rank up Frost Bolt:

| Step | Action | Cost |
|------|--------|------|
| 1 | Equip Frost Ring | — |
| 2 | Frost Bolt appears in skill tree | — |
| 3 | Spend 1 skill point → R1 learned permanently | 1 SP |
| 4 | Visit Lady of Winter → R2 | 2 shards |
| 5 | Visit Lady of Winter → R3 | 3 shards |
| 6 | Visit Lady of Winter → R4 | 4 shards |
| 7 | Visit Lady of Winter → R5 | 5 shards |

Key design decisions:
- **Ring NOT consumed** — kept for Ice Bolt charges
- **Spell is permanent** once R1 purchased — persists even if ring is sold
- **Arcane Proficiency** unlocks once `frost_bolt_learned = True`
- `skill_visible()` rewritten: `requires_ring_or_learned` flag checks ring equipped OR learned
- `next_skill_cost()` returns `None` for R2+ (`shard_only_after_r1` flag)
- Skill tree shows `❄️ Shards (visit the Lady of Winter)` for R2+ cost
- Clear decline message when attempting skill-point upgrade after R1
- AP costs removed from rank descriptions (casting cost, not unlock cost)
- `_lady_learn_frost_bolt()` → `_lady_rank_up_frost_bolt()` — shards only for R2-R5

### Frost DoT (combat_skills.py)
Frost Bolt now applies lingering frost damage after the initial hit:
- Full damage dealt immediately
- Half of dealt damage (min 1) applied as a 1-turn frost DoT
- Uses existing `arcane_dots` system with `skip: True` to prevent same-turn tick
- Only applies if enemy survives the initial hit

### Auto-Rank Casting (combat_skills.py)
Removed the rank picker menu from Frost Bolt. Now defaults to highest affordable
rank — if AP is tight, automatically downcasts to what the player can afford.
Matches the fast-paced feel of combat without menu friction.

### Magic Damage Tracking (combat_log.py, combat_skills.py)
New `log_magic()` function tracks magic damage separately from physical:
- `player_magic_dmg` per battle, `total_magic_dmg` per run
- Battle summary shows magic damage line when > 0
- Frost Bolt, Blizzard Bolt, Ice Bolt all converted from `log()` to `log_magic()`
- Feeds into score's `total_dmg_dealt` for proper champion run scoring

### Berserk Nerf (combat_attacks.py, combat_skills.py, combat_core.py)
Natural berserk (triggered at ≤10% HP) rebalanced:
- **Before:** Turn-counted with kill extensions → rarely wore off
- **After:** Lasts rest of current fight only — no turn countdown, no kill extension
- `berserk_natural` flag distinguishes natural from trinket berserk
- Trinket berserk (Potion of Berserk) unchanged — still turn-counted
- Fixed power strike's own berserk tick-down to skip natural berserk
- Between-fights cleanup: `full_rest=True` clears everything; `full_rest=False` checks `berserk_natural`

### Minor Changes
- Renamed "Ye Olde Nog" → "Ye Ole Nog" across collectibles.py, combat_core.py, debug.py
- Debug menu reorganized to 18 items, removed proven status effect tools (poison, acid, berserk)
- Tom dialogue reference removed from collectibles.py (player might not know who Tom is)

### Files Changed (8)
`hero.py`, `collectibles.py`, `combat_skills.py`, `combat_log.py`, `combat_core.py`, `combat_attacks.py`, `debug.py`, `Journey_To_Winter_Haven_v_08_10.py`

---

## v0.8.16 — Frost Duergar (T3 Dark Folklore), Frost Shield, Winter Cloak & Winter Gear Set
*December 2026 | Session 43*

### Context
With Frost Sprite (T1, v0.8.11) and Frost Goblin (T2, v0.8.14) in place, the
Winter Solstice roster needed its anchor — a Tier 3 alpha that could close out
the Dark Folklore arc for Year 1. The Frost Duergar fills that role as a tanky
bruiser with the highest DEF in the tier and a devastating two-part special
(physical + ice). Its drop, the Frost Shield, is the game's first shield item,
adding a new defensive slot to gear progression. The Winter Cloak — bought from
the Lady of Winter for Blackfrost Shards — completes the 4-piece Winter Gear
set (Frost Ring, Frost Sword, Frost Shield, Winter Cloak) and gives the shard
economy a meaningful sink.

### New: Frost Duergar — T3 Alpha Winter Solstice Monster (collectibles.py)
An ancient duergar warrior wielding a rune-etched frost shield. Tanky bruiser
with the highest base DEF in Tier 3.

| Stat | Value |
|------|-------|
| HP   | 35    |
| ATK  | 4-6   |
| DEF  | 6     |
| AP   | 3     |
| XP   | 35    |

- **Alpha_special AI**: guaranteed Frost Shield Bash on turn 1, 50% chance after
- **Drops**: Frost Shield (100% drop rate, rarity via `roll_rarity()`)
- Injected into `SEASONAL_MONSTERS` at weight 3 (December only)

### New: Frost Shield Bash — Monster Special (collectibles.py)
Two-part attack plus stun chance. Costs 1 AP.

1. **Physical shield bash**: 8-12 damage (DEF applies normally), scaled by level bonus
2. **Ice burst**: 4-6 frost damage (ignores DEF, only `magic_resistance` reduces, min 1)
3. **50% stun chance** — player loses next turn
   - Anti-chain guard: can't be stunned on consecutive turns
   - Uses same `apply_turn_stop()` / `post_paralyze_guard` pattern as other stuns

Math breakdown uses `monster_math_breakdown()` with Ice Burst as extra part.
Resist message fires on 50% roll even when stun roll failed (flavour — the
impact is always staggering).

### New: Frost Shield — First Shield in the Game (collectibles.py)
T3 alpha drop from Frost Duergar. Pure DEF piece with magic resistance scaling.
Part of the Winter Gear set.

| Rarity    | DEF | M.RES |
|-----------|-----|-------|
| Poor      | 3   | 0     |
| Normal    | 3   | 1     |
| Uncommon  | 4   | 1     |
| Rare      | 4   | 2     |
| Epic      | 5   | 2     |
| Legendary | 5   | 3     |
| Mythril   | 6   | 3     |

- Shield slot — no HP bonus (consistent with merchant shield line)
- Frost runes add magic resistance as the seasonal twist
- No ATK — purely defensive, identity distinct from Frost Sword

### New: Winter Cloak — Vendor Purchase (collectibles.py)
Bought from the Lady of Winter for 15 Blackfrost Shards. Cape slot item with
DEF + magic resistance + max HP (the vendor premium — it's the buyable piece).
Completes the 4-piece Winter Gear set.

| Rarity    | DEF | M.RES | HP  |
|-----------|-----|-------|-----|
| Poor      | 2   | 0     | 3   |
| Normal    | 2   | 1     | 4   |
| Uncommon  | 3   | 1     | 5   |
| Rare      | 3   | 2     | 6   |
| Epic      | 4   | 2     | 8   |
| Legendary | 4   | 3     | 10  |
| Mythril   | 5   | 3     | 12  |

- `WINTER_CLOAK_SHARD_COST = 15` — meaningful shard investment
- Tier 2 item despite being the set completer (balanced against vendor pricing)

### New: Winter Gear Set — 4-Piece Detection + Bonus (collectibles.py)
Set pieces: Frost Ring, Frost Sword, Frost Shield, Winter Cloak.

- `WINTER_GEAR_PIECE_NAMES` — set of 4 canonical item names
- `winter_gear_active_pieces(warrior)` — counts equipped set pieces
- `winter_gear_full_set(warrior)` — True iff all 4 equipped
- `winters_embrace_tick(warrior, enemy)` — set bonus proc (Winter's Embrace)

### Winter Gear Upgrade System (collectibles.py)
`UPGRADEABLE_WINTER_NAMES` (line 3661) — all four Winter Gear pieces support
rarity upgrades through the Lady of Winter, same scaling curve as Tom's
Halloween gear upgrades. Blackfrost Shards as currency.

### Seasonal Monster Roster — Year 1 Complete
The `SEASONAL_MONSTERS` list now has a full T1-T3 Dark Folklore roster:

| Tier | Monster       | Weight | Special            | Drop         |
|------|---------------|--------|--------------------|--------------|
| T1   | Frost Sprite  | 1      | Ice Bolt           | Frost Ring   |
| T2   | Frost Goblin  | 2      | Frost Slash        | Frost Sword  |
| T3   | Frost Duergar | 3      | Frost Shield Bash  | Frost Shield |

Modern set monsters (Mutated Gingerbread Man, Killer Frosty) and T4 boss
(Krampus) remain commented out — built but not fine-tuned for Year 1.

### Files Changed
`collectibles.py`

---

## v0.8.15 — Balance Sim, Psychic True Damage, Fallen Warrior Buff & Wolf Pup Rider Rework
*December 2026 | Session 42*

### Context
With the Winter Solstice roster taking shape, we needed automated balance
testing to catch win-rate outliers before the seasonal push. BalanceBot is
the answer — a headless AI that plays thousands of fights against every
monster in the pool. The first sim run surfaced two problems: the Fallen
Warrior was too soft for a T4 mini-boss, and the Wolf Pup Rider was a
guaranteed free win (100% sim win rate). Both got meaningful reworks. Two
other long-standing issues got fixed: psychic attacks were being reduced by
physical armour (wrong), and the Flayed One charge system could double-tick
when defence was stripped.

### New: BalanceBot — Automated Fight Simulation (jtwh_test.py)
Headless AI simulation suite accessed via `jtwh_test.py --only balance`.
Built on the existing `AutoPlayer` framework but significantly smarter.

**Architecture:**
- `_PrintCapture` class (line 729) — intercepts all `print()` calls so the
  bot can read what menu is currently displayed. The game prints options via
  `print()` then asks via `input()` with a bare prompt, so the bot reads the
  captured print output to know what menu it's looking at.
- `BalanceBot(AutoPlayer)` class (line 753) — tactical combat AI that:
  - Heals at <40% HP if potions available
  - Uses offensive skills when AP ≥ 1 (Power Strike, War Cry, Defence Break)
  - Falls back to basic attack
  - Handles all non-combat prompts (name, y/n, equip, press-enter)

**5 Warrior Profiles** (line 685):

| Profile              | HP  | ATK | DEF | Skill Focus                           |
|----------------------|-----|-----|-----|---------------------------------------|
| new_player           | 3   | 1   | 1   | Power Strike R2, Heal R1              |
| healer_tank          | 3   | 1   | 2   | Heal R4, Iron Guard R3, Power Strike R1 |
| glass_cannon         | 1   | 3   | 1   | Power Strike R5, War Cry R3           |
| balanced_fighter     | 2   | 2   | 2   | Power Strike R3, Heal R2, War Cry R2  |
| def_break_specialist | 1   | 2   | 2   | Defence Break R5, Power Strike R2, Heal R1 |

**Escalating trial runs**: 1/5/10/25/50 fights per monster to surface
statistical outliers rather than relying on single-fight anecdotes.

**Seasonal roster handling**: only finalized Halloween monsters
(Giant_Animated_Jack_O_Lantern, The_Trickster, Female_Werewolf) included;
Winter Solstice concepts excluded from sim until finalized.

### Changed: Psychic True Damage — bypass_defence Flag (shared.py, combat.py)
Psychic attacks (Psychic Shred, Psychic Drown) now bypass defence entirely.

- Added `bypass_defence` parameter to `monster_deal_damage()` in both
  `shared.py` (line 267) and `combat.py`
- When `bypass_defence=True`, the raw damage roll applies directly — no
  DEF calculation, no Iron Guard reduction
- Psychic attacks are mental, not physical — armour logically can't block them
- Both still feed into the Flayed One charge system normally (charge gain is
  about psychological terror, not physical impact)

### Fixed: Flayed One Charge Cap (ui.py)
Added 1-charge-per-attack cap in `_flayed_charge_tick()` to prevent
double-charging when player defence is stripped to 0.

- Previous behaviour: when DEF = 0, every hit counted as "full damage" which
  could award more than 1 charge per attack
- New formula: `max(0.25, actual_damage * fill_rate)` capped at
  `_CJR_POOL_PER_CHARGE = 1.0`
- Prevents the Flayed One from charging to full in 2-3 hits against a
  defence-broken player

### Changed: Fallen Warrior Buff — T4 Mini-Boss Stats (monsters.py)
The Fallen Warrior was too easy for a scripted story encounter. Buffed to
proper T4 mini-boss stats:

| Stat | Old | New | Notes |
|------|-----|-----|-------|
| HP   | 65  | 70  | Staying power for a named boss |
| ATK  | 7-11 | 8-13 | Defence Warp swing hits harder |
| DEF  | 6   | 7   | Boss-tier armour |

**Defence Warp changes:**
- Now guaranteed on turn 1 (was 10% chance) — the scripted boss always
  opens with its signature move
- HP-threshold trigger rates buffed: 25%/33%/50%/75% scaling (was lower)
- Warp swing now deals 13-16 true damage — genuinely threatening

### Changed: Wolf Pup Rider Combo Rework (monsters.py)
The old Wolf Pup Rider had a 100% sim win rate — a guaranteed free fight.
Reworked `blinding_charge` from a single blinding hit into a two-hit combo:

**Hit 1 — Wolf Bite:**
- Normal ATK roll (min_atk to max_atk), defence applies
- Heals monster for half the RAW roll (before defence) — creates a sustain
  threat that makes the fight longer
- Chimera version uses max_atk + level bonus

**Hit 2 — Goblin Strike:**
- Half the bite's raw roll as damage, defence applies (min 1)
- Blinds player for 1 turn (lose their turn)
- Chimera version: blind lasts 1 turn + 1 weakened turn

**Result**: sim win rate dropped from 100% to 76% — now a legitimate T3
threat that can punish careless play. Arena intervention system prevents
consecutive blind-locks.

### Fixed: Sim HP Inflation (jtwh_test.py)
Sim warriors were getting ~75 HP instead of the ~50-60 that real gameplay
produces. Three fixes:

- Level 5 bonus stat points reduced from 5 to 2
- Leftover HP dumps capped at 2 points
- Random buff HP weighting lowered from 38% to 25%

### Fixed: Frost DoT Crash in December (combat.py)
`collect_dot_ticks(warrior)` on line 7188 was missing `is_player=True`,
causing `AttributeError: 'Warrior' object has no attribute 'display_name'`
when frost dots expired during December combat. Added `getattr` safety net
on line 691. The bug only manifested during the Winter Solstice season.

### Files Changed
`combat.py`, `monsters.py`, `shared.py`, `ui.py`, `jtwh_test.py`

---

## v0.8.14 — Frost Goblin (T2 Dark Folklore), Frost Sword & Elemental DoT System
*December 2026 | Session 41*

### Context
The Winter Solstice roster needed a Tier 2 anchor — the Frost Sprite (T1) is a
glass-cannon ambush predator, so T2 needed to be a more conventional fighter
that introduces the frost DoT mechanic players will face in greater intensity
from the T3 Frost Duergar. The Frost Goblin fills that role: a corrupted goblin
channelling blackfrost energy, hitting harder than a regular goblin with a
frost-enchanted blade that leaves a lingering cold. Its drop — the Frost Sword
— is the game's first melee weapon with an elemental DoT, and building it
required a deliberate design decision: weapon DoT damage should scale with
weapon stats only, NOT total hero damage, to prevent stat inflation from
snowballing damage-over-time output.

### New: Frost Goblin — T2 Alpha Winter Solstice Monster (collectibles.py)

| Stat | Value |
|------|-------|
| HP   | 24    |
| ATK  | 4-7   |
| DEF  | 3     |
| AP   | 3     |
| XP   | 23    |

- **Alpha_regular AI**: guaranteed Frost Slash on turn 1, then chance scales
  by variant level (50%/55%/60%/70%)
- **Drops**: Frost Sword (100% drop rate, rarity via `roll_rarity()`)
- Injected into `SEASONAL_MONSTERS` at weight 2 (December only)

### New: Frost Slash — Monster Special (collectibles.py)
Two-part attack with freeze chance. Costs 1 AP per use.

**Part 1 — Physical slash** (DEF applies normally):
Normal ATK roll with level bonus.

**Part 2 — Frost DoT** (applied alongside physical damage):
- Base damage: `ceil(physical_dealt / 2)` — half the physical hit
- Duration and max stacks scale by variant:

| Variant  | Level | Dot Turns | Max Dots | Freeze % | Special % (after T1) |
|----------|-------|-----------|----------|----------|----------------------|
| Regular  | 1     | 2         | 2        | 40%      | 50%                  |
| Hardened | 2     | 2         | 2        | 45%      | 55%                  |
| Veteran  | 3     | 3         | 2        | 55%      | 60%                  |
| Elite    | 4     | 3         | 3        | 70%      | 70%                  |

- **Max dot behaviour**: when at max dots, a new application resets the
  shortest remaining dot rather than being wasted
- **Anti-chain freeze guard**: can't freeze consecutive turns (checks
  `turn_stop`, `turn_stop_chain_guard`, `post_paralyze_guard`)

**Tick handler** — `_tick_frost_dot(warrior)`:
- Called each warrior turn in combat.py alongside `_tick_arcane_dot`
- Flat damage per tick (unlike Arcane Shot's decaying DoT)
- Each tick reduced by `magic_resistance`
- Dots removed when `turns_left` hits 0

### New: Frost Sword — First Melee Weapon with Elemental DoT (collectibles.py)
T2 weapon dropped by Frost Goblin. Part of the Winter Gear set.

| Rarity    | ATK Min | ATK Max | Freeze % | Dot Turns | Max Dots |
|-----------|---------|---------|----------|-----------|----------|
| Poor      | 3       | 4       | 25%      | 1         | 1        |
| Normal    | 4       | 5       | 30%      | 1         | 1        |
| Uncommon  | 5       | 6       | 35%      | 2         | 2        |
| Rare      | 6       | 7       | 40%      | 2         | 2        |
| Epic      | 7       | 8       | 45%      | 3         | 2        |
| Legendary | 8       | 9       | 50%      | 3         | 3        |
| Mythril   | 9       | 10      | 60%      | 4         | 3        |

**Key design decision — weapon-ATK-only DoT formula:**
Player-side frost DoT uses `max(1, weapon_avg // 2)` where
`weapon_avg = (atk_min + atk_max) // 2` — based on weapon ATK only, not total
damage dealt. This prevents hero stat inflation (ATK buffs, War Cry, Power
Strike bonuses) from snowballing DoT damage. Monster-side frost slash uses
`ceil(physical_dealt / 2)` because monsters don't have stat inflation.

### Changed: Arcane Proficiency — Elemental Weapon DoT Expansion (combat.py)
Expanded Arcane Proficiency from spell-only to cover ALL elemental weapon DoTs:
frost, fire, acid, arcane. Same `1.0 + (rank * 0.10)` formula: R0 = 1.0× to
R5 = 1.5× damage multiplier.

**Physical DoTs deliberately excluded** — bleed and rot/disease are physical
combat effects, not magical. Arcane Proficiency represents magical training.

The multiplier works seamlessly whether or not the player has met the Lady of
Winter (`skill_ranks.get()` returns 0 → 1.0× multiplier — no special-casing).

### Integration: Blackfrost Shard Currency (collectibles.py)
Frost Goblin victory triggers `award_blackfrost_shards()` — same hook as
Frost Sprite. Shards feed into Lady of Winter's economy (Frost Bolt training,
Winter Gear upgrades, Winter Cloak purchase).

### Debug Menu Updates (debug.py)
- Frost Goblin: monster spawn #25
- Frost Sword: equipment #47 with both Mode A and Mode B handlers
- Winter Solstice loot category filter updated

### Files Changed
`collectibles.py`, `combat.py`, `debug.py`, `shared.py`

---

## v0.8.13 — Iron Guard (Defend Rework) & Tank Mastery Title
*December 2026 | Session 40*

### Context
The old Defend action (double DEF for 1 turn) was essentially useless —
boss specials like Chaos Breath and Patronus Smite ignore DEF entirely,
so doubling a stat that gets zeroed or bypassed doesn't help. Iron Guard
replaces it with percentage-based physical damage reduction that actually
matters against regular hits while preserving the threat of DEF-ignoring
specials. This is the 8th rankable skill in the game.

### New: Iron Guard — Ranked Defensive Skill (combat.py, hero.py, shared.py)
Fully ranked skill (R1–R5) providing multi-turn physical damage reduction.

| Rank | AP Cost | Reduction | Duration | Special |
|------|---------|-----------|----------|---------|
| R1   | 1       | 25%       | 2 turns  | —       |
| R2   | 2       | 30%       | 2 turns  | —       |
| R3   | 3       | 35%       | 3 turns  | —       |
| R4   | 4       | 40%       | 3 turns  | —       |
| R5   | 5       | 50%       | 4 turns  | Impenetrable (1st turn = 0 physical dmg) |

- **Unlocks at Level 3** (same as Defence Break) — hidden via `min_level: 3`
- **Supports downcasting** — use a lower rank when low on AP
- **AP costs scale with Drown inflation** (like all other skills)
- **Upgrade costs**: 1, 1, 2, 3, 4 SP (same curve as Power Strike / First Aid)
- **Tier 2 teaser**: "Adamantine Wall" (locked in demo)

### How It Works — Damage Pipeline (shared.py)
Iron Guard reduction happens inside `apply_defence()` BEFORE normal DEF
calculation. Three code paths:

1. **Impenetrable active** → returns 0 damage, prints absorb message
2. **Percentage active** → `damage * (1.0 - pct)`, minimum 1, prints blocked amount
3. **No Iron Guard** → normal DEF calculation unchanged

What Iron Guard does NOT reduce (by design):
- Chaos Breath (true damage — never calls apply_defence)
- Patronus Smite (uses `defence_break=True`, returns before IG check)
- Psychic Shred (true damage)
- Poison/Burn/Rot DoTs (applied separately)

### Tick System (combat.py)
- `tick_iron_guard()` runs at end of player turn alongside `tick_war_cry()`
- Uses `skip_first_tick` flag — cast turn doesn't count as a buff turn
- R5 Impenetrable clears after first tick, transitions to 50% reduction
- Prints fade message when buff expires
- All Iron Guard state cleared in `reset_between_rounds()`

### Combat Menu Changes (combat.py)
- Old "Defend" option removed from all 6 combat menu branches
  (weapon+acc, acc-only, neither — each ±trinket)
- Menu slots renumbered (Potion, Stats, Run all shift down by 1)
- Iron Guard accessed through Special/skill_menu alongside other skills

### New: Tank Mastery Title (titles.py, score.py)
- Earned at Iron Guard rank 5
- 350 score points (same as all single-skill masteries)
- Passive effect: TBD (placeholder)
- Added to `TITLE_DISPLAY`, `MASTERY_MAP`, `MASTERY_NAMES`, `MASTERY_DESC`

### HUD Integration (hero.py)
- `show_combat_stats()`: compact line — `🛡️ Iron Guard -XX% (XT)` or `Impenetrable`
- `show_game_stats()`: full section with Status, Mode, Reduction%, Turns Remaining
- `skill_menu()`: shows rank, AP cost, reduction%, duration, Impenetrable tag for R5

### Backwards Compatibility
- `self.defending = False` kept in Hero init for old save files (marked legacy)
- All Iron Guard attributes use `getattr()` with defaults in shared.py

### Files Changed
- `combat.py` — Iron Guard constants, functions, tick, old Defend removed, menus renumbered
- `hero.py` — SKILL_DEFS entry, lazy imports, init attributes, skill menu, HUD
- `shared.py` — Iron Guard reduction in apply_defence()
- `titles.py` — Tank mastery title (display, map, name, desc)
- `score.py` — Tank title score value (350)

---

## v0.8.12 — Lady of Winter, Frost Bolt, Arcane Proficiency & R5 Capstones
*December 2026 | Sessions 38-39*

### Context
Major systems session spanning the full magic skill pipeline and a
comprehensive combat skill rework. The Lady of Winter vendor, Frost Bolt
skill, and Arcane Proficiency passive were built first, then AP costs were
reworked across all combat skills to scale with rank, Power Strike was
converted to percentage-based damage, and every skill received a Rank 5
capstone bonus. This is the biggest combat-system overhaul since the
modular refactor — every skill in the game was touched.

### New: Lady of Winter — Winter Solstice Vendor (story.py)
The game's second seasonal vendor (after Tom). An ancient entity who IS
winter personified — not a witch who controls winter, but the season
itself given form. Power level on par with or beyond God/Satan-tier beings.
Beyond good and evil — predates or operates outside the Beast Gods /
Solarian conflict entirely. Views Teraans as humans view ants.

- **Underhelen encounter** — neutral ground where neither city's label applies
- **Sky Harbor name:** "The Lady of Winter" (reverent, magic-based city)
- **Winter Haven name:** "The Witch of Everwinter" (fearful, anti-magic city)
- Sensory signature: player feels biting cold AND hearth warmth simultaneously
  — winter is both destroyer and hearthkeeper; the paradox is intentional
- Comments on hero's "unique blood" — a rarity among Teraans
- Collects Blackfrost Shards as research into the nature of corruption itself
  (are creatures corrupted by design or choice? why were they made this way?)
- **Trade:** teaches Frost Bolt as innate skill in exchange for Frost Ring +
  Blackfrost Shards (total cost 10; ring counts as 1 per rarity tier —
  Poor=1, Normal=2, …, Mythril=7 — remainder paid in shards)

Design note: Inspired tonally by Jadis (White Witch) — regal, calm, genuinely
dangerous. Dark contrast to Tom's comedy. Tom is a pudgy balding man who
pretends to be darkness incarnate; the Lady of Winter actually is what she
claims to be, and barely notices you.

### New: Frost Bolt — Innate Magic Skill (combat.py, hero.py)
5-rank active skill. Learned from the Lady of Winter (not from leveling).
Gated behind `frost_bolt_learned` flag — invisible in skill-up menu until
the player acquires the right gear or trades with the Lady.

| Rank | Damage   | AP Cost | Capstone |
|------|----------|---------|----------|
| 1    | 6-10     | 1       | —        |
| 2    | 7-11     | 2       | —        |
| 3    | 8-12     | 3       | —        |
| 4    | 9-13     | 4       | —        |
| 5    | 10-14    | 5       | 25% chance double bolt (second projectile) |

- Pure magic damage — ignores DEF, reduced only by `magic_resistance`
- 1 AP flat cost (pre-rework), then cost = rank after AP rework
- Arcane Proficiency multiplier applied: `damage *= (1.0 + rank * 0.10)`
- R5 double bolt: fires a completely separate second bolt with its own
  damage roll, MR reduction, and Arcane Proficiency scaling
- Distinct from Frost Ring Ice Bolt — this is an innate skill, not charge-based

### New: Arcane Proficiency — Passive Magic Scaling (combat.py, hero.py)
5-rank passive skill. The magic-side counterpart to Power Strike.
Also gated behind `frost_bolt_learned` — hidden until the player has
access to magic attacks worth boosting.

| Rank | Bonus | Capstone |
|------|-------|----------|
| 1    | +10%  | —        |
| 2    | +20%  | —        |
| 3    | +30%  | —        |
| 4    | +40%  | —        |
| 5    | +50% + 25% chance double magic damage | passive |

- `_arcane_proficiency_multiplier(hero)` returns `1.0 + (rank * 0.10)`
- Applied to: Frost Bolt, Ice Bolt (Frost Ring), Imbue Arrow DoT
- R5 capstone — `_arcane_proficiency_double_bolt(hero)`:
  25% chance to deal the same damage again as bonus damage.
  `bonus = max(1, actual)` applied as extra HP reduction.
  For Imbue Arrow, doubles the DoT's `current_dmg` instead of physical hit.
- Both Frost Bolt's own R5 (double bolt) and AP R5 (double damage) can
  proc independently on the same cast — they are separate `random.random()`
  checks

### Rework: AP Cost = Rank Scaling (combat.py)
All combat skills reworked from fixed/irregular AP costs to rank-based scaling.

| Skill | Old Cost | New Cost | Formula |
|-------|----------|----------|---------|
| Power Strike | 2 (all ranks) | 1/2/3/4/5 | cost = rank |
| First Aid | 2 (all ranks) | 1/2/3/4/5 | cost = rank |
| War Cry | 2 (all ranks) | 1/2/3/4/5 | cost = rank |
| Defence Break | 2 (all ranks) | 1/2/3/4/5 | cost = rank |
| Frost Bolt | 1 (all ranks) | 1/2/3/4/5 | cost = rank |
| Death Defier | 1/1/2/3/4 | 2/3/4/5/6 | cost = rank + 1 |

- Death Defier's +1 offset reflects its unique power (cheat death)
- Power Strike, First Aid, War Cry preserve drown mechanic AP inflation
  via `get_ap_inflation()` / `inflated_ap_cost()`
- Defence Break intentionally does NOT use inflation (by design)
- Low ranks are now cheap entry points; high ranks cost real AP commitment
- Creates meaningful rank-up decisions: more damage/healing per cast but
  higher AP cost per use

### Rework: Power Strike Percentage-Based Damage (combat.py)
Converted from flat bonus damage to percentage of attack roll per rank.

| Rank | Old | New | Formula |
|------|-----|-----|---------|
| 1 | +2 flat | 50% of roll | `bonus = max(1, int(roll * 0.50))` |
| 2 | +3 flat | 60% of roll | `bonus = max(1, int(roll * 0.60))` |
| 3 | +4 flat | 70% of roll | `bonus = max(1, int(roll * 0.70))` |
| 4 | +5 flat | 80% of roll | `bonus = max(1, int(roll * 0.80))` |
| 5 | +6 flat | 90% of roll | `bonus = max(1, int(roll * 0.90))` |

- Scales naturally with gear upgrades — a Mythril weapon's Power Strike
  hits proportionally harder than a Poor weapon's
- `max(1, ...)` floor ensures minimum +1 bonus even on lowest rolls
- Brawl Master title's 20% ATK multiplier stacks multiplicatively with
  the percentage scaling

### New: Rank 5 Capstone Bonuses (combat.py, hero.py)
Every combat skill now has a unique R5 capstone — a 25% proc chance
bonus that fires via `random.random() < 0.25`.

| Skill | R5 Capstone | Mechanic |
|-------|-------------|----------|
| Power Strike | Double Strike | 25% chance to strike twice (second hit at same bonus%) |
| First Aid | Efficient Heal | 25% chance the heal costs only 50% AP (rounded up) |
| War Cry | Rally | 25% chance to gain an extra turn immediately after |
| Defence Break | Shatter | 25% chance to reduce enemy DEF to 0 for 2 turns |
| Death Defier | Surge | +3 bonus AP on revival (always, not 25% — unique capstone) |
| Frost Bolt | Twin Bolt | 25% chance to fire a second bolt (separate projectile) |
| Arcane Proficiency | Arcane Surge | 25% chance to double magic damage on the hit |

Implementation details:
- **Power Strike double strike:** second hit uses same `_ps_pct(rank)`
  multiplier, applied after DEF. `bonus2 = max(1, int(roll * pct))`
- **First Aid efficient heal:** `halved = max(1, math.ceil(cost / 2))`,
  refunds the difference back to AP
- **War Cry extra turn:** sets `warrior.war_cry_extra_turn = True`, checked
  at turn alternation in the battle loop — player gets another full turn
  before enemy acts
- **Defence Break shatter:** sets `enemy.shattered = True` and
  `enemy.shatter_turns = 2`. While shattered, enemy DEF treated as 0.
  Counter decrements each enemy turn. Distinct from normal DEF reduction
- **Death Defier surge:** flat +3 AP added during revival, not a proc —
  guaranteed on every R5 Death Defier trigger. Stacks with existing revival
  mechanics
- **Frost Bolt twin bolt:** fires a completely independent second bolt with
  its own damage roll, MR check, and AP R5 double-damage check
- **Arcane Proficiency double damage:** `bonus = max(1, actual)` dealt as
  extra damage on Frost Bolt/Ice Bolt; doubles `current_dmg` on Imbue Arrow DoT

### SKILL_DEFS Updates (hero.py)
All `rank_descs` updated to reflect new AP costs, percentage scaling, and
R5 capstone descriptions. Each R5 description follows the pattern:
`"<percentage/bonus> + 25% chance <capstone>.  <cost>AP"`

### Debug Menu Fix (debug.py)
Added `frost_bolt_learned = True` in 4 locations where Arcane Bow or
Frost Ring are created:
- After Arcane Bow creation in equip path (~line 1031)
- After Frost Ring creation in equip path (~line 1052)
- After Arcane Bow creation in inventory path (~line 1350)
- After Frost Ring creation in inventory path (~line 1371)

Each tagged with comment: `# v0.8.06: unlock Frost Bolt / Arcane Proficiency skills`

Previously, granting these items via debug menu did NOT set the flag,
meaning Frost Bolt and Arcane Proficiency wouldn't appear in the skill-up
menu even with the gear equipped. The skill editor already iterates all
SKILL_DEFS keys, so the skills appear automatically once the flag is set.

### Design Notes
- **Blackfrost Shard lore evolution:** Blackfrost Shards are the coagulated,
  crystallized corrupted blood of winter monsters. When these creatures die,
  their dark-energy-infused blood hardens into shards of black ice. Bigger,
  more corrupted creatures produce more shards — naturally tying shard
  acquisition to monster tier
- **AP R5 "double damage" vs "double bolt" decision:** Originally implemented
  as a second projectile (double bolt). Changed to "double damage" (same hit
  deals damage twice) to avoid magic resistance being applied twice — which
  would penalize the player against high-MR enemies. One rule for AP R5:
  "25% chance your magic attack hits twice as hard"
- **Frost Bolt R5 vs AP R5 coexistence:** Frost Bolt's own R5 remains as a
  second bolt (separate mechanic). Both can proc independently since they
  are separate `random.random() < 0.25` checks. A lucky cast can fire
  2 bolts, each dealing double damage
- **frost_bolt_learned gating:** Frost Bolt and Arcane Proficiency are hidden
  in the skill-up menu until the player acquires gear that makes them relevant.
  Currently gated by: Arcane Bow, Frost Ring, or Lady of Winter trade

### Files Changed
| File | Changes |
|------|---------|
| `combat.py` | Frost Bolt skill (5 ranks), AP cost = rank for all skills, percentage Power Strike, all 7 R5 capstone implementations, `_arcane_proficiency_multiplier()`, `_arcane_proficiency_double_bolt()`, War Cry extra turn check, Defence Break shatter system |
| `hero.py` | SKILL_DEFS rank_descs updated for all skills (AP costs, percentages, R5 descriptions), frost_bolt and arcane_proficiency skill definitions |
| `debug.py` | `frost_bolt_learned = True` in 4 Arcane Bow / Frost Ring creation paths |
| `story.py` | Lady of Winter vendor NPC, Blackfrost Shard trade, Frost Bolt teaching scene |

### Still TODO
- T2 Dark Folklore winter monster (Perchten, Yule Cat, Mara/Mare, or Draugr)
- T3 Dark Folklore winter monster
- Lady of Winter shop inventory (Blackfrost Shard gear purchases beyond Frost Bolt)
- Blackfrost Shard drop hooks for winter monsters (tiered by monster level)
- Dual-ring Arcane Proficiency unlock (equip two magic rings simultaneously)

---

## v0.8.11 — Frost Sprite, Frost Ring & Ice Bolt (Year 1 Dark Folklore — Winter Solstice)
*November 2026 | Sessions 36-37*

### Context
First "Dark Folklore" seasonal monster — replacing the generic placeholder
holiday creatures (Elf_On_A_Shelf, Mutated_Gingerbread_Man, Killer_Frosty)
with monsters drawn from real-world winter folklore. The Frost Sprite is
the T1 entry. T2 and T3 Dark Folklore monsters (candidates: Perchten,
Yule Cat, Mara/Mare, Draugr) are still in design. This is also the game's
first ring item and first charge-based magic attack available to the player.

### New: Frost Sprite (collectibles.py)
`Frost_Sprite(Monster)` — T1 Winter Solstice alpha. Glass-cannon ambush predator.

| Stat | Value |
|------|-------|
| HP   | 5     |
| ATK  | 1-3   |
| DEF  | 0     |
| AP   | 2     |
| XP   | 10    |

- `always_first = True` — guaranteed first strike every fight (checked at
  turn-order decision in combat.py, distinct from `alpha_special`'s 66%
  post-turn-1 chance)
- `special_always = True` — uses `ice_bolt` 100% of the time while AP > 0
  (2 bolts per fight, then falls back to basic ATK 1-3 melee)
- `loot_drop = "frost_ring"` — drops Frost Ring on kill
- Replaces `Elf_On_A_Shelf` as T1 in `SEASONAL_MONSTERS` list
- Added to `is_seasonal_monster()` name set

### New: `ice_bolt` Monster Special (collectibles.py)
`ice_bolt(enemy, warrior)` — pure magic damage attack.

Flow:
1. Roll damage: `random.randint(enemy.min_atk, enemy.max_atk)`
2. Apply `magic_resistance` reduction: `max(0, damage - warrior.magic_resistance)`
3. Deal damage directly to HP (ignores DEF entirely)
4. Consumes 1 AP per use

Design note: Because it bypasses DEF entirely, even the Frost Sprite's
low 1-3 ATK range is meaningful. A player with 0 magic resistance takes
full damage. The `always_first` + `special_always` combo means the Frost
Sprite always opens with 2 guaranteed ice bolts before the player can act.

### New: Frost Ring — First Ring Item (collectibles.py, shared.py)
`FROST_RING` — Equipment template for finger_1/finger_2 slot.

`FROST_RING_STATS` — rarity-scaled stats across 7 tiers:

| Rarity   | Charges | Min Dmg | Max Dmg | Refill AP |
|----------|---------|---------|---------|-----------|
| Poor     | 2       | 2       | 3       | 2         |
| Common   | 3       | 2       | 4       | 2         |
| Uncommon | 4       | 3       | 5       | 2         |
| Rare     | 5       | 3       | 6       | 1         |
| Epic     | 6       | 4       | 7       | 1         |
| Legendary| 7       | 4       | 8       | 1         |
| Mythril  | 8       | 5       | 8       | 1         |

Equipment fields added to `shared.py Equipment.__init__`:
- `ring_charges` / `ring_max_charges` — current and max charge count
- `ring_min_dmg` / `ring_max_dmg` — damage range per bolt
- `refill_ap` — AP cost to refill charges to max

### New: Player-Side Ice Bolt System (combat.py, hero.py)

Four functions in combat.py:
- `player_ice_bolt_available(hero)` — checks finger_1/finger_2 for Frost Ring
- `_get_frost_ring(hero)` — returns the equipped Frost Ring or None
- `player_ice_bolt(warrior, enemy)` — fire one bolt (1 charge, pure magic
  damage ignoring DEF, reduced by enemy magic_resistance)
- `player_frost_ring_refill(warrior)` — spend refill_ap to restore charges

Combat skills menu additions (hero.py):
- **Ice Bolt** — shows charge count and damage range, grayed when 0 charges
- **Refill Ring** — shows AP cost, grayed when not enough AP or already full

Lazy import wrappers added to hero.py top-level (avoids circular imports):
- `player_ice_bolt_available`, `player_ice_bolt`, `player_frost_ring_refill`

### New: `always_first` Flag (combat.py)
Line ~6439: Simple `getattr(enemy, "always_first", False)` check before
the random coin flip for turn order. If true, `warrior_turn = False`
(monster always goes first). Backward-compatible — all existing monsters
default to False.

### New: `special_always` Flag (combat.py)
Line ~4276: Checked before any tier-based special logic. If true,
`should_special = True` unconditionally while AP > 0. Bypasses the
tier 1 "guaranteed turn 1, then 50%" pattern. Lets weak monsters like
Frost Sprite dump their full AP pool into specials every fight.

### New: Winter Solstice Drop Hooks (combat.py)
Added to both victory paths (normal kill ~line 7242, DoT kill ~line 7405):
```python
from collectibles import roll_winter_solstice_drop, is_december, WINTER_SOLSTICE_DROPS
if is_december() or enemy.name in WINTER_SOLSTICE_DROPS:
    ws_loot = roll_winter_solstice_drop(warrior, enemy.name)
    if ws_loot:
        offer_loot(warrior, ws_loot)
```
Protected by `try/except ImportError` for graceful degradation.

### Debug Menu (debug.py)
- Monster menu: `24) Frost Sprite (Winter Solstice — Dark Folklore)`
- Loot menu: `46) Frost Ring (ring) — Frost Sprite` under `❄️  WINTER SOLSTICE` category
- Both Mode A (inventory) and Mode B (equip) handle `DEBUG_FROST_RING`
  with rarity picker and proper Equipment construction

### Files Changed
| File | Changes |
|------|---------|
| `collectibles.py` | Year 1 Dark Folklore block: FROST_RING_STATS, FROST_RING template, WINTER_SOLSTICE_DROPS, `roll_winter_solstice_drop()`, `ice_bolt()`, `Frost_Sprite` class, SEASONAL_MONSTERS update |
| `combat.py` | Player Ice Bolt system (4 functions), `always_first` turn order check, `special_always` AI flag, Winter Solstice drop hooks (both victory paths) |
| `hero.py` | 3 lazy import wrappers, Ice Bolt + Refill options in combat skills menu |
| `debug.py` | Frost Sprite in monster menu (#24), Frost Ring in loot menu (#46), Mode A + Mode B handlers |
| `shared.py` | 5 new Equipment fields: ring_charges, ring_max_charges, ring_min_dmg, ring_max_dmg, refill_ap |

### Still TODO (Dark Folklore / Winter Solstice)
- T2 Dark Folklore monster (Perchten, Yule Cat, Mara/Mare, or Draugr)
- T3 Dark Folklore monster
- Free refill vs free potion either/or mechanic (in-combat resource choice)
- Out-of-combat ring refill menu option (story.py, 1 AP per 2 charges)

---

## v0.8.10 — Hobgoblin Arcane Archer Apprentice, Arcane Bow & Imbue Arrow
*October 2026 | Sessions 34-35*

### Context
Fast-tracking the first Warrior-difficulty-exclusive alpha monster before
November when development pivots to Christmas/holiday content. The
`alpha_regular` AI flag and `difficulty_exclusive` framework were already
built in v0.8.08 and v0.8.06 respectively — this is their first use
together on a non-Halloween monster. Goal: give Warrior players a unique
encounter with a new damage archetype (decaying DoT) and a weapon that
unlocks a player ability (first weapon-gated skill in the game).

### New: Hobgoblin Arcane Archer Apprentice (monsters.py)
`Hobgoblin_Arcane_Archer_Apprentice(Monster)` — T2 Warrior-exclusive alpha.

| Stat | Value |
|------|-------|
| HP   | 23    |
| ATK  | 6-8   |
| DEF  | 2     |
| AP   | 3     |
| XP   | 23    |

- `alpha_regular = True` — guaranteed `arcane_shot` on turn 1, 50% after
- `MONSTER_TYPES` entry: `(Hobgoblin_Arcane_Archer_Apprentice, 2, "warrior")`
  — tier weight 2, only spawns on Warrior difficulty

### New: `arcane_shot` Special Move (monsters.py)
`arcane_shot(enemy, warrior)` — elemental arrow attack with decaying DoT.

Flow:
1. Pick random element from `ELEMENTAL_TYPES = ["fire", "poison", "acid", "ice"]`
2. Roll physical arrow damage (monster ATK vs player DEF)
3. Calculate DoT: `initial_dot = ceil(physical_damage / 2)`
4. Create dot entry with `skip=True` (no damage on application turn)
5. Append to `warrior.arcane_dots` list
6. Ice element also applies `turn_stop` (freeze) via `apply_turn_stop()`

Decaying DoT pattern — damage halves each tick, minimum 1:
```
Physical hit: 8 → initial_dot = ceil(8/2) = 4
Tick 1: skip (applied same turn)
Tick 2: 4 damage
Tick 3: 2 damage  (4 // 2)
Tick 4: 1 damage  (2 // 2)
```
Duration is 3 turns for the Hobgoblin. Magic resistance provides flat
reduction per tick (tick reduced to 0 still counts down but deals no damage).

Helper functions:
- `_tick_arcane_dot(warrior)` — standalone tick handler (kept for reference,
  no longer called directly in combat loop — see bug fix below)
- `_clear_arcane_dot(warrior)` — resets `warrior.arcane_dots = []`

### New: Arcane DoT Processing (combat.py)
Added arcane dots section inside `collect_dot_ticks()` — unified handler
for BOTH directions:
- **Monster → Player:** `warrior.arcane_dots` (from `arcane_shot`)
- **Player → Enemy:** `enemy.arcane_dots` (from `imbue_arrow`)

Both use the same data structure:
```python
hero.arcane_dots = [
    {
        "element": "fire",
        "current_dmg": 4,      # halves each tick
        "turns_left": 3,
        "skip": False           # True on application turn
    }
]
```

Per-tick logic: if `skip`, flip to False and move on; else calculate
`max(0, current_dmg - magic_resistance)`, decay via
`current_dmg = max(1, current_dmg // 2)`, decrement `turns_left`, remove
when expired with fade message.

### New: Arcane Bow Loot (equipment.py)
`ARCANE_BOW_STATS` — 7-rarity stat table for the two-handed weapon drop:

| Rarity   | ATK   | DoT Turns | Freeze Turns |
|----------|-------|-----------|--------------|
| Poor     | 3-4   | 1         | 1            |
| Normal   | 4-5   | 1         | 1            |
| Uncommon | 5-6   | 2         | 1            |
| Rare     | 6-7   | 2         | 1            |
| Epic     | 7-8   | 3         | 2            |
| Legendary| 8-9   | 3         | 2            |
| Mythril  | 9-10  | 4         | 2            |

Loot table entry for "Hobgoblin Arcane Archer Apprentice" creates Equipment
with `two_handed=True`, `dot_turns`, `freeze_turns`, and flavour text.

### New: Equipment.__init__ Fields (shared.py)
Added `dot_turns=0` and `freeze_turns=0` as parameters to
`Equipment.__init__()` (after `vine_charges`). Without this, any Arcane Bow
creation crashed with `TypeError: unexpected keyword argument`. Both default
to 0 so existing equipment is unaffected.

### New: Imbue Arrow Player Ability (combat.py)
A "learned warrior trick" (not magic) — avoids wizard class scope creep
while giving warriors a unique ranged DoT option. Only appears when Arcane
Bow is equipped in `main_hand`.

Functions:
- `IMBUE_ARROW_AP_COST = 1` — constant
- `imbue_arrow_available(hero)` — True when main_hand is "Arcane Bow" with
  `dot_turns > 0`
- `imbue_arrow_ap_cost(hero)` — returns AP cost
- `imbue_arrow(warrior, enemy)` — main ability:
  1. Deduct AP
  2. Roll weapon ATK + damage bonuses vs enemy DEF
  3. Pick random element from `ELEMENTAL_TYPES`
  4. DoT: `ceil(physical / 2)`, applied to `enemy.arcane_dots` with `skip=True`
  5. Ice: freeze via `apply_turn_stop()` with chain-guard protection
- `_tick_enemy_arcane_dot(enemy)` — standalone enemy tick (reference only)
- `_clear_enemy_arcane_dot(enemy)` — resets `enemy.arcane_dots = []`

Chain-paralyze guard for ice freeze:
```python
if not getattr(enemy, "turn_stop_chain_guard", False):
    apply_turn_stop(enemy, freeze_turns)
    enemy.turn_stop_chain_guard = True
```

### New: Skill Menu Integration (hero.py)
Lazy wrappers using `_lazy_combat()` pattern (avoids circular imports):
```python
def imbue_arrow_ap_cost(*a, **kw):   return _lazy_combat().imbue_arrow_ap_cost(*a, **kw)
def imbue_arrow_available(*a, **kw): return _lazy_combat().imbue_arrow_available(*a, **kw)
def imbue_arrow(*a, **kw):           return _lazy_combat().imbue_arrow(*a, **kw)
```

`skill_menu()` — Imbue Arrow option appears only when `imbue_arrow_available(hero)`
returns True. Displays DoT turns and freeze turns from equipped bow stats.
Shows `[Not enough AP]` when `hero.ap < cost`. Menu key: `"imbue_arrow"`.

### New: Debug Menu Entries (debug.py)
- `ALL_LOOT` entry #45: Arcane Bow
- `DEBUG_ARCANE_BOW` handlers in BOTH give and equip paths — imports
  `ARCANE_BOW_STATS`, calls `_pick_rarity()`, creates Equipment with all
  stats, includes ATK/DoT/Freeze in flavour text
- Monster select entry #23: Hobgoblin Arcane Archer Apprentice
- `tier_map` entry pointing to monster class

### New: Bestiary Entry (bestiary.py)
Hobgoblin Arcane Archer Apprentice entry with `"difficulty": "warrior"` flag
and matching stats for bestiary display.

### Bug Fixes

**Equipment.__init__ crash — missing dot_turns/freeze_turns (shared.py):**
`Equipment` class had no `dot_turns` or `freeze_turns` parameters. Any
attempt to create an Arcane Bow via the loot table raised `TypeError:
__init__() got an unexpected keyword argument 'dot_turns'`. Fix: added both
params with default 0 to `__init__` signature and self assignments.
Severity: **Critical** — runtime crash on any Arcane Bow drop.

**Player arcane dots double-ticking (combat.py):**
A standalone `_tick_arcane_dot(warrior)` call at line ~6584 directly
subtracted HP from the warrior. Since `collect_dot_ticks(warrior)` now also
processes `warrior.arcane_dots` and returns the damage to the caller for
subtraction, the standalone call caused player arcane dots to deal **2×
damage per turn**. Fix: removed the standalone block. All arcane DoT
processing now goes through `collect_dot_ticks()` exclusively.
Severity: **High** — player takes double arcane damage.

**Loot table Arcane Bow missing fields (equipment.py):**
Initial loot table lambda for Arcane Bow was missing `dot_turns`,
`freeze_turns`, and `flavour` parameters. Fix: added all fields from
`ARCANE_BOW_STATS[rarity]`. Severity: **High** — bow would drop without
its core stats.

### Files Changed
`monsters.py`, `equipment.py`, `combat.py`, `hero.py`, `debug.py`,
`shared.py`, `bestiary.py`

## v0.8.09 — Tom's Emporium of Darkness (Halloween Vendor NPC)
*September 28, 2026 | Session 33*

### Context
Three days before October — needed the candy shop and upgrade system built
so Halloween content is playable when the month starts. The candy economy
was fully functional (earn, track, exchange) but had no spending path. Tom
was designed earlier in the session with a full character concept: a
corrupted Teraan with trace divine blood who turned to dark magic and went
partially mad, convinced he is "Darkness Incarnate." His real name is just
Tom (a Voldemort/Tom Riddle joke — grandiose title, mundane name).

### New: Tom's Intro Scene (collectibles.py)
`halloween_vendor_scene(warrior, first_visit=True)` — two visit modes:

**First visit:** A towering demonic figure materializes behind the player
with a massive swirling portal. Announces "Welcome to Tom's Emporium of
Darkness" and begins declaring himself Darkness Incarnate — then the
disguise potion spell fails with a pop. The demon collapses into a pudgy
balding man, the portal shrinks to a broom closet (a mop falls over), and
a missing arena torch explains where his "darkness" came from. Tom screams
at the merchant for more disguise potions. Merchant: "You still owe me for
the last batch, Tom." Tom composes himself and opens shop.

**Return visit:** Dark energy starts gathering, demonic outline forms —
player says "Tom, stop." Illusion fizzles instantly. Tom sputters "I'M
DARKNESS INCARNATE!" then huffs and opens shop.

Controlled by `talked_tom` flag in story.py interlude loop (same pattern as
`talked_goblin`, `talked_orc`). Menu option "H" appears only during October
or when player has candy.

### New: Candy Shop (collectibles.py)
`_tom_browse_wares()` / `_buy_shop_item()` — catalog stored in
`CANDY_SHOP_ITEMS` list of tuples (display_name, candy_cost, description,
builder_key). Current items:

| Item               | Cost | Builder             | Effect                         |
|--------------------|------|---------------------|--------------------------------|
| Silver Tonic       | 3    | potion increment    | +1 silver_tonic to potions     |
| Pumpkin Vine Totem | 12   | `_build_vine_totem` | Normal-rarity totem → inventory|
| Pumpkin Head       | 20   | `_build_pumpkin_head`| Normal-rarity helm → inventory |

Adding new items: add tuple to `CANDY_SHOP_ITEMS`, add elif in
`_buy_shop_item`. Still to add: Monster Candy (5), Full Heal (7),
Enchanted Candy Corn (8).

### New: Builder Functions (collectibles.py)
`_build_pumpkin_head(rarity)` — reads from `PUMPKIN_HEAD_STATS[rarity]` in
equipment.py, creates Equipment with slot="helm", defence, max_hp,
magic_res, dread_aura_chance, flavour text.

`_build_vine_totem(rarity)` — reads from `PUMPKIN_VINE_TOTEM_STATS[rarity]`,
creates Equipment with slot="accessory", vine_dc, vine_dmg, vine_max_turns,
vine_max_charges, vine_charges (starts fully charged), flavour text.

### New: Halloween Gear Upgrade System (collectibles.py)
`_upgrade_menu()` — scans inventory + equipped gear for items in
`UPGRADEABLE_HALLOWEEN_NAMES` (the 4 set pieces + Pumpkin Head + Vine Totem).
Excludes Mythril items. Player picks an item, pays candy from
`CANDY_UPGRADE_COSTS`:

| Current Rarity | Cost | Next Rarity |
|----------------|------|-------------|
| Poor           | 5    | Normal      |
| Normal         | 8    | Uncommon    |
| Uncommon       | 12   | Rare        |
| Rare           | 18   | Epic        |
| Epic           | 25   | Legendary   |
| Legendary      | 35   | Mythril     |

Updates all stat attributes in-place by reading from the stat table at the
new rarity. Vine Totem charges refill on upgrade. Works on both inventory
and equipped items.

### New: Candy Exchange at Tom (collectibles.py)
`_tom_candy_exchange()` — same 10g ↔ 1 candy mechanic, now with Tom's
dialogue ("Gold is merely mortal currency. Candy holds TRUE power.").
Removed from merchant.py: the `C) Candy Exchange` print line and
`if raw == "c"` dispatch block were stripped. The `_candy_exchange` function
definition left as dead code to avoid shifting line numbers.

### New: Premium Buyback (collectibles.py)
`_tom_premium_buyback()` — Tom buys Soul Pendant, Charged Jagged Rock, and
Waterlogged Stone at `PREMIUM_BUYBACK_RATE` (1.5×) the merchant's sell-back
price. Uses `merchant._sell_price()` for base calculation. Items removed
from inventory on sale. Gives Tom a gameplay purpose beyond consumables —
he's hungry for magical artifacts to fuel his dark arts.

### New: Equipment Class Fields (shared.py)
Seven new fields added to `Equipment.__init__`, all defaulting to 0:

| Field              | Type  | Item            | Purpose                        |
|--------------------|-------|-----------------|--------------------------------|
| magic_res          | int   | Pumpkin Head    | Flat elemental damage reduction|
| dread_aura_chance  | float | Pumpkin Head    | Solo fear proc per enemy turn  |
| vine_dc            | int   | Vine Totem      | d20 DC to break free           |
| vine_dmg           | int   | Vine Totem      | Damage per entangle tick       |
| vine_max_turns     | int   | Vine Totem      | Entangle duration              |
| vine_max_charges   | int   | Vine Totem      | Maximum charges                |
| vine_charges       | int   | Vine Totem      | Current charges                |

### Integration (story.py)
- `talked_tom = False` added alongside other NPC flags
- Print line for "H) 🎃 Visit Tom's Emporium of Darkness" conditional on
  `is_october() or warrior.halloween_candy > 0`
- Dispatch: `choice.lower() == "h"` → `halloween_vendor_scene(warrior,
  first_visit=not talked_tom)`, sets `talked_tom = True`
- Placed between option 14 (Waterlogged Stone) and option 15 (Rest)

### Still To Build
- Vine Totem combat trigger: player turn check for `vine_charges > 0`,
  offer entangle action, spend charge, call `apply_entangle` with totem stats
- Pumpkin Head dread_aura_chance: combat integration for solo fear proc
  (separate from the 4-piece set bonus)
- Remaining candy shop items: Monster Candy (fear throwable), Full Heal,
  Enchanted Candy Corn (trick-or-treat buff/debuff)

### Files Changed
`collectibles.py`, `shared.py`, `story.py`, `merchant.py`

## v0.8.08 — Sharpened Sucker Bug Fixes, Trickster Heal, Alpha Monster AI
*September 15, 2026 | Session 32*

### Context
Playtesting the Halloween Trickster encounter revealed three bugs in the
Sharpened Sucker weapon, a broken Trickster heal, and missing bleed dialogue.
Also designed and built the alpha monster AI system for seasonal and
difficulty-exclusive monsters, and completed a Champion run (S+ rank, 3.1x
multiplier).

### Bug Fixes

**DEBUG_SHARPENED_SUCKER — debug menu key not found (debug.py):**
Entry 40 in ALL_LOOT mapped to `DEBUG_SHARPENED_SUCKER` but the if/elif chain
handling DEBUG_ keys had no branch for it. Added elif block in both Equip
Directly and Give to Inventory paths using `_pick_rarity()` +
`SHARPENED_SUCKER_STATS`.

**Sharpened Sucker vampiric heal — dead attribute (combat.py):**
`sucker_heal_pct` set on dropped item but never read in combat. Added
heal-on-enemy-bleed-tick block: checks both hands for `sucker_heal_pct`,
heals player for that percentage of bleed damage, capped at max_hp.
`sucker_multi_min/max` (multi-strike) remains unimplemented.

**Trickster Lollipop Lick heal never firing (combat.py):**
`collect_dot_ticks(warrior)` called without `is_player=True` (defaults to
False). The `_trickster_heal_pending` attribute was never set. Fix: added
`is_player=True`. Also fixes player-side DOT fade messages.

**Weapon bleed dialogue — hardcoded tusk text (combat.py):**
`_fire_weapon_native_procs` used Javelina Tusk text for ALL bleed weapons.
Added weapon name branching: Sharpened Sucker gets lollipop emoji, Tusk keeps
tusk message, else gets generic "Your weapon opens a wound!"

### New: Alpha Monster AI (monsters.py, collectibles.py)
Two flags in `monster_ai_check` above the tier logic:
- `alpha_special` — Seasonal (Halloween): guaranteed first special, 66% after
- `alpha_regular` — Difficulty-exclusive (future): guaranteed first, 50% after

Set on Jack O'Lantern, Trickster, Female Werewolf. Giant Diseased Rat stays
on regular T1 logic.

### Design Notes
- Candy economy + arena credits as persistent roguelike currencies
- Sharpening cost scaling noted: tiered gold per rarity (5g increments)
- Berserk carry-over observed on Champion — working as designed

### Files Changed
`combat.py`, `debug.py`, `monsters.py`, `collectibles.py`

## v0.8.07 — The Trickster (T2 Halloween Alpha), Sharpened Sucker Weapon
*September 2-14, 2026 | Session 31 (ashenvale gate conversation continued)*

### The Trickster — T2 Halloween Alpha (collectibles.py)
- Stats: HP 25, ATK 3-5, DEF 2, AP 3, XP 22
- Inspired by Sam from Trick 'r Treat (distinct character, not a copy)
- Special: `lollipop_flurry()` — basic ATK swing + cascading jabs (100%/66%/33%)
  each doing 1-3 damage with 1-turn bleed stacks tagged "trickster"
- Lollipop Lick passive: Trickster heals 50% of trickster-sourced bleed damage.
  Can overheal to 150% max HP
- Trickster bleed stacks use separate `bleed_stacks` list processed in
  `collect_dot_ticks`

### Sharpened Sucker — Rarity-Scaled T2 Weapon (collectibles.py)
Three-tier unlock across 7 rarities:
- Poor/Normal: damage only (ATK 2-3)
- Uncommon/Rare: + bleed (1 turn)
- Epic/Legendary: + vampiric heal (25%/50%)
- Mythril: + multi-strike (1-3 attacks)

### Bug Fixes
- Enchanted Seed Launcher changed from accessory to weapon slot
- Dual wield: Seed Launcher fires seeds, other hand swings with Dual Wielder
- `roll_halloween_drop`: uses `roll_rarity()`, 100% drop, no duplicate check
- `COMBAT_LOG.log_special_move()` replaced with `log()` (method never existed)
- Debug: Trickster (#21), Sharpened Sucker (#40), Seed Launcher (#39) added

### Files Changed
`collectibles.py`, `combat.py`, `debug.py`, `monsters.py`

## v0.8.06 — Jack O'Lantern, Diseased Rat, Bestiary Rewrite, Difficulty Exclusives
*September 2-14, 2026 | Session 30 (ashenvale gate conversation)*

### Giant Animated Jack O'Lantern — T1 Halloween Alpha (collectibles.py)
- Stats: HP 18, ATK 2-4, DEF 2, AP 2, XP 15, October-only
- Special: `exploding_pumpkin_seeds()` — basic ATK + cascading seeds
  (100%/66%/33%, 1-2 true damage each)
- Drops: Enchanted Seed Launcher (weapon), rarity-scaled, 100% guaranteed

### Giant Diseased Rat — Noob-Exclusive T1 Alpha
- Stats: HP 16, ATK 4-6, DEF 3, AP 2, Noob-only
- Plague Bite with escalating disease stacks (ATK/DEF/AP/HP/adrenaline/berserk)
- Delta-based stat tracking, level-up safe
- Placeholder loot: random normal-rarity T1/T2 stolen item

### Difficulty-Exclusive Monster System (monsters.py, bestiary.py)
- `MONSTER_TYPES` changed to 3-tuples (Class, tier_weight, difficulty_exclusive)
- `get_monsters_by_tier()` filters by current difficulty
- Bestiary respects exclusives throughout

### Bestiary Rewrite (bestiary.py)
- Per-difficulty bestiaries, FULL_ROSTER master list, auto-scaled stats
- Paged tier viewer with D to switch difficulty tab
- Completion titles: Noob/Warrior/Champion Bestiary Master

### Magic Resistance (hero.py, combat.py)
- Flat -1 per point to elemental damage (poison/fire/acid/divine/chaos)
- Earned via level-up spec pool or Arcane Ward potion (40g)

### Bug Fixes
- Ashenvale gate tuple unpacking: `scene, sex = run_ashenvale_gate(...)`
- Double stat/skill point on broke_bo_hold path removed
- `!monster` debug shortcut fixed globally (builtins.input override)
- T1 first-turn special: `rounds_in_combat <= 1` instead of `turn_number == 1`
- Leaderboard difficulty icon legend added
- Debug: Diseased Rat (#19), Jack O'Lantern (#20), loot entries #31-39

### Files Changed
`collectibles.py`, `combat.py`, `debug.py`, `monsters.py`, `bestiary.py`,
`hero.py`, `equipment.py`, `game.py`, `story.py`

## v0.8.05 — Stay with Bo Path, Gender Select Fix, Chaos Breath Rename, T1 Weight Shift
*August 31, 2026 | Session 29*

### Context
Final "few hours rest" story flag session — the Stay with Bo path was the last
incomplete branch. Also caught and fixed the Ashenvale Gate mouse bug (wife's
playtesting — couldn't select Female), renamed Primordial Surge to better fit
the Young Chimera's power level, and shifted Round 1 tier weights after wife's
playtest showed the first four fights were too easy on Normal (Green Slime →
Red Slime → Goblin Archer → Flayed One — only Flayed One was a real threat,
Patronus required the Birthday Cake to survive).

### Stay with Bo — Complete Path (story.py)
Built the full `fading_darkness == "2"` branch:

**Willing participant (yes):**
- Bo says "easier this way," hands player a Might Draught (+1 permanent bonus
  damage via `current_bonus_damage`)
- Loose binds, escort to Under-Haven
- Nob reacts surprised: "That's a first."
- +3 XP
- Nob greets player at arena entrance: "You have potential. Try not to die."
- Flag: `bo_stayed_willing`

**Unwilling participant (no):**
- Bo: "That's unfortunate. But it really isn't an option."
- Bound and dragged to Under-Haven, thrown in cell
- Hours later Nob wakes player, drags to training ground
- Nob: "Bo says you don't want to participate. You know that's not an option.
  Show me what you've got."

  **Fight Nob (yes):**
  - Nob blocks easily: "So there is some fire in you."
  - Combat training scene
  - +1 max ATK, +4 XP
  - Flag: `bo_stayed_fought_nob`

  **Refuse Nob (no):**
  - "Suit yourself. You're as good as dead."
  - +3 XP, +0.10 score multiplier (hardship bonus)
  - No stat/skill points awarded
  - Nob doesn't acknowledge player in arena interlude or trainer reaction
  - Flag: `bo_stayed_refused_nob`

Also added `bo_stayed_still` flag at `struggle_choice == "2"` to track the
initial choice of not fighting Bo's hold.

### Trainer Dialogue Updates (story.py)
Both `simple_trainer_reaction()` and the few-hours interlude now check:
- `bo_stayed_fought_nob` — Nob: "You didn't want to be here, but you swung
  when it mattered. Hold onto that."
- `bo_stayed_refused_nob` — Nob says nothing / doesn't look at you
- Priority order preserved: these check after `broke_bo_hold` but before
  generic `nob_forest_brave`

### Score Multiplier (score.py)
- Added `score_multiplier_penalty` attribute support — `path_hardship` float
  feeds into the final multiplier stack alongside nob_hardship, quick_kill,
  collection, and seasonal bonuses
- `bo_stayed_refused_nob` path grants +0.10 via this attribute

### Ashenvale Gate Mouse Fix (ashenvale_gate.py)
- **Bug:** `show_sex_menu()` mouse click handler returned `choices[selected]`
  without checking click position — `selected` defaults to 0 (Male), so
  clicking Female always returned Male
- **Fix:** Added hit detection — checks `event.pos` y-coordinate against each
  label's rendered position, returns the correct choice
- **Addition:** Mouse hover now updates `selected` highlight on `MOUSEMOTION`,
  so the visual highlight follows the cursor

### Primordial Surge → Chaos Breath (monsters.py, combat.py)
Young Chimera is the first boss — "Primordial Surge" sounded like an endgame
final boss move. Renamed to "Chaos Breath" across all references:
- Function: `primordial_surge()` → `chaos_breath()`
- All attribute names: `primordial_triggered`, `primordial_charges`,
  `primordial_atk_loss`, `primordial_max_atk_loss`, `primordial_def_loss`,
  `primordial_hp_loss` → `chaos_breath_*` equivalents
- `_restore_primordial_stats()` → `_restore_chaos_breath_stats()`
- Display text: "PRIMORDIAL SURGE" → "CHAOS BREATH"
- Flavor text: "primordial energy/power" → "chaotic energy"
- Bo's forest entrance description kept "primordial" — atmospheric, not the
  move name, and Bo outranks the Young Chimera

### Round 1 Tier Weight Shift (monsters.py)
- `get_round_tier()` Round 1: `{1: 0.8, 2: 0.2}` → `{1: 0.6, 2: 0.4}`
- Nearly half of opening fights now draw T2 (Red Slime, Goblin Archer,
  Javelina, Dire Wolf Pup) instead of a guaranteed freebie
- No stat or XP changes to T1 monsters — just encounter frequency

### Files Changed
- `story.py` — Stay with Bo path, trainer dialogue, interlude dialogue
- `score.py` — `score_multiplier_penalty` / `path_hardship` support
- `ashenvale_gate.py` — mouse click + hover fix for gender selection
- `monsters.py` — Chaos Breath rename, Round 1 tier weight shift
- `combat.py` — Chaos Breath rename (import + display references)

---

## v0.8.03 — Pygame Scene Manager, Ashenvale Gate Cutscene, XP Bar & Crafter QoL
*August 2, 2026 | Session 27*

### Context
First session building the pygame visual layer as a real scene system instead
of a subprocess bridge. Also fixed two XP bar display bugs caught during live
play, and added a crafter QoL feature (recipe cost estimates). Nathan typed
all pygame code himself with guided walkthroughs — learning-by-doing approach.

### Pygame Scene Manager (game.py — new file)
Replaced the old approach (title screen quits pygame, launches terminal game
via `subprocess.run()`) with a persistent scene loop:

```
game.py creates window + clock ONCE
  └── while scene != "quit":
        "title_screen" → run_title_screen(screen, clock) → returns choice
        "new_game"     → run_ashenvale_gate(screen, clock) → returns "day_one"
        else           → scene = "quit" (safety net)
```

Key design decisions:
- `pygame.init()` called exactly once in `game.py`, never in scene files
- Scene functions receive `(screen, clock)` — no window creation inside scenes
- Each scene returns a string; `game.py` routes on it — clean handoff
- Unknown scene strings fall to `else: scene = "quit"` instead of crashing
- `pygame.quit()` / `sys.exit()` only in `game.py` after the loop ends

### Title Screen Refactor (title_screen.py)
Minimal changes to fit the scene system:
- Function signature: `run_title_screen()` → `run_title_screen(screen, clock)`
- Removed: `pygame.init()`, `pygame.display.set_mode()`, `set_caption()`, local `clock`
- Quit: `pygame.quit(); sys.exit()` → `return "quit"`
- Menu choice: `pygame.quit(); return choice` → `return choice`
- `if __name__` block updated to create its own window for standalone testing

### Ashenvale Gate Cutscene (ashenvale_gate.py — new file)
First visual-novel-style scene. Structure:
- `load_background()` loads Ashenvale Gates art at ×3 scale (1152×648)
- Semi-transparent text box: `pygame.Surface` at 1/4 screen height, `set_alpha(180)`,
  filled black, blitted at bottom of screen — art shows through
- `font.render()` draws current story page centered in the text box
- Smaller `prompt_font` renders "Press Enter to continue..." in cyan at bottom
- `page` counter increments on Enter; `page >= len(STORY_PAGES)` → `return "day_one"`
- 9 story pages covering waking in Ashenvale, gate opening, Frost Veil Peak,
  and Day One beginning

Planned future phases for this scene (next session):
- Phase 2: Sex selection (pygame menu, same pattern as title screen)
- Phase 3: Name input (text input in pygame)
- Phase 4: Aldric dialogue (branching based on sex)
- Phase 5: Elwyn dialogue + Frostpine Tonic
- Phase 6: Mysterious visitor (1 of 3 starting texts)

Planned future scenes (each = own file + own backdrop + same pattern):
- Ashen Forest (travel days 1-4)
- River scene (river path branch)
- Waterfall scene (waterfall path branch)
- Bo campfire (night before Winter Haven)
- Winter Haven arrival (arriving with Bo)

### XP Bar — Empty Bar Fix (ui.py, line 60-62)
**Bug:** At very low XP (e.g. 1/45), `int(round((1/45) * 22))` = 0 filled blocks.
Bar appeared invisible — all `░` characters in dim gray.

**Fix:** After computing `filled`, check `if current > 0 and filled == 0: filled = 1`.
Guarantees at least one visible block when the player has any XP at all.

### XP Bar — Double Bar Fix (ui.py, animate_xp_results)
**Bug:** After a level-up with leftover XP (e.g. level up with 1 XP remaining),
two identical `XP: [    ] 1/45` lines printed.

**Root cause trace:**
1. Level-up fires inside the `while remaining > 0` loop, prints "Level 3 acquired!"
2. Loop continues for leftover XP — animation writes `\rXP: [...] 1/45`
3. `else: if remaining <= 0: sys.stdout.write("\n")` — commits the `\r` line (bar #1)
4. After loop: `print(f"XP: [{final_bar}] ...")` — prints bar #2

**Fix:** Removed the `else` block (lines 355-357). Added `\r` + space-clear +
`\r` before the single final bar print. Animation's last frame is overwritten,
not committed. One bar total.

### Crafter — Recipe Cost Estimate (crafter.py)
**Problem:** Player gathers components for Wolf-Hide gear but doesn't know total
gold needed until they try to craft. Multiple runs wasted discovering they're
short on gold after buying components.

**New function `_estimate_recipe_cost(warrior, recipe)`:**
- For each component: counts how many the player already has vs needs
- Missing count × `COMPONENT_PRICES["normal"]` (18g) = component buy cost
- Adds recipe's base `gold_cost` (craft fee)
- Returns `(buy_cost, craft_fee, total)`

**Display in `_render_recipe_set_menu`:**
- Only shown when components are missing OR gold is short (not when craftable)
- Missing components: `💰 Est. total: 51g  (36g components + 15g craft fee)`
- Have components, short gold: `💰 Craft fee: 15g  (components ready)`
- Estimate uses Normal prices — actual cost may differ with rarity

### Concepts Covered (Learning)
- Scene/state management pattern (game loop dispatching to scene functions)
- Double buffering (`pygame.display.flip()` — back buffer vs front buffer)
- RGB color system (0-255 per channel, how mixing works)
- `set_alpha()` for semi-transparent surfaces
- `font.render()` text-to-surface pipeline
- `get_rect()` positioning with `centerx`, `centery`, `bottom`
- `\r` (carriage return) vs `\n` (newline) in terminal animation
- Python string concatenation bug (missing comma between adjacent strings in a list)
- `if __name__ == "__main__"` pattern for importable-but-runnable files

## v0.8.02 — Submit Path Branching, Universal Dev Shortcuts, Latent Bug Sweep
*July 26, 2026 | Session 26*

### Context
First session of v0.8. No pygame art yet — continuing terminal development with story branching, path flags, and quality-of-life fixes. Started with code challenges (level-up jackpot, adrenaline tiers, writing a `nob_greeting` function from scratch) before building.

### Sex-Based Stat Profiles (v0.8.01)
Expanded sex selection from ATK-range-only (both averaging 3.5) to full asymmetric stat profiles:
- **Male:** 30 HP, ATK 1-6, 0 DEF, 3 AP
- **Female:** 27 HP, ATK 2-4, 1 DEF, 4 AP
- Uses `=` assignment (not `+=`) so stats are safe across `!q` restarts
- Design rationale: extra AP compensates lower ATK average — one extra Power Strike or War Cry per round

### Submit Path — Full Nob Interaction (v0.8.02)
Previously the submit path was two lines: "placed in a cell → led to arena." Now a full branching scene:

1. Bo ties your wrists, leads you to Under-Haven
2. Meets Nob (grizzled bear folk arena trainer)
3. Locked in a damp cell → Nob wakes you hours later
4. Nob roars in your face — **Choice 1: Cower or Stand Firm**
   - **Cower** → "Hopeless." → back to cell → `nob_submit_cower` flag
   - **Stand Firm** → "Maybe you're not a coward." → Nob says "Hit me." — **Choice 2: Hit or Refrain**
     - **Hit Nob** → Nob blocks, "Maybe you are worth something" → combat drills → `nob_submit_hit` flag, +1 min ATK, +1 stat/skill point
     - **Refrain** → "That's unfortunate. You'll probably die." → back to cell → `nob_submit_refrain` flag

All three paths award 2 XP and `warrior_trained_by_nob`.

### Score Multiplier — "Nob's Bet"
Cower and refrain paths sacrifice the +1 min ATK and training points but receive a +0.10 outcome multiplier ("🐻 Nob's bet"). Functions as a handicap multiplier — on a 9000+ subtotal that's 900+ bonus points. Deliberate cowardice is now a legitimate score strategy.

### Nob Dialogue Flags
`nob_interlude_scene` and `simple_trainer_reaction` both check flags in priority order:
1. `warrior_arena_escape` — "Made Bo work for it"
2. `nob_submit_hit` — "Use my training"
3. `nob_submit_refrain` — "I'm placing a bet against you"
4. `nob_submit_cower` — "I'm placing a bet against you"
5. `warrior_arena_submit` — generic submit
6. Catch-all — for untagged Dark Forest paths (temporary)

Nob speaks in first person throughout — no third-person self-reference.

### Universal Dev Shortcuts (v0.8.02)
`!debug`, `!q`, `!c` now work from ANY input prompt via the universal `input()` override in the main file. Previously only worked inside `check()` (story prompts). Removed the old bare `"debug"` (no `!` prefix) check from the rest menu.

### Champion Jackpot Chances
- Part 1 (bonus random buff): 20% → 30% on Champion difficulty
- Part 2 (double specialization): 10% → 15% on Champion difficulty

### Bugs Fixed

**`warrior_arena_submit` flag never set (pre-existing):**
`warrior.arena_origin = "submitted"` was set but `warrior.story_flags.add("warrior_arena_submit")` was missing. Both `simple_trainer_reaction` and `nob_interlude_scene` checked for it — dead code.

**NoneType crash on `!q` restart (pre-existing):**
Line 752: `child_word = "Daughter" if warrior.sex == "female"` used the bare `warrior` parameter instead of `_get_gw()`. During `!q` restart, the global warrior is replaced but the old parameter reference goes stale (None). Fixed to `_get_gw().sex` and `_get_gw().name`.

**RestartException in combat.py called intro_story with stale state (pre-existing):**
`combat.py`'s `except RestartException` block called `intro_story(GAME_WARRIOR)` directly instead of re-raising. `GAME_WARRIOR` still had old state, causing chained exceptions. Fixed: now `raise` to re-throw. Added `except RestartException: continue` safety net in the main loop.

**trainer_stat_point_scene skipping path dialogue (session bug):**
`trainer_intro_arena` was added to `trainer_seen` during the prologue, then `trainer_stat_point_scene` checked "if NOT in trainer_seen → show dialogue" — always False. Removed the gate; function already has its own run-once guard via `warrior_arena_trainer`.

**Double continue_text before arena (session bug):**
Two consecutive `continue_text()` calls in the `already_trained` path of `trainer_stat_point_scene`. Removed the redundant one.

### Code Challenges (Python Learning)
Three challenges using JTWH's own code as the textbook — draft material for python_lessons.py Lesson 2:
1. Level-up jackpot: `random.random()` vs `random.choices()`, fill-in-the-blank
2. Adrenaline tiers: HP percentage calculation, `getattr` default values, tier numbering
3. Write `nob_greeting()` from scratch: `if/elif/else` chains, `in` keyword, `return` vs `print`

### Files Changed
| File | What |
|------|------|
| `Journey_To_Winter_Haven_v_08_02.py` | Universal input override (!debug/!q/!c), RestartException safety net, version bump, v0.8 changelog |
| `story.py` | Sex stat profiles, full submit Nob scene, 5 path flags, trainer dialogue, NoneType fix, double-prompt fix |
| `hero.py` | Sex stat defaults documented, Champion jackpot chances |
| `combat.py` | RestartException re-raise, removed old debug check |
| `score.py` | +0.10 Nob's bet multiplier, score breakdown display |

---

# ── v0.7 ERA — Modular Refactor & pygame Port Prep ──────────────────────

## v0.7.18 — Champion Difficulty Fix, Mastery Rework, Armor Socket Expansion, End-Game Polish
*July 23, 2026 | Session 25*

Playtest-driven session sparked by a Champion Patronus run that exposed a stale-multiplier bug affecting every Champion run since v0.7.11. Snowballed into a mastery rework, six new armor-socketable item types, intervention timing fix, balance pass, and end-game narrative additions. Files changed: `Journey_To_Winter_Haven_v_07_17.py`, `combat.py`, `crafter.py`, `equipment.py`, `monsters.py`, `titles.py`, `score.py`, `combat_log.py`, `leaderboard.py`, `gold.py`.

### Critical: Champion difficulty multipliers were stale
- The main file held its own literal copies of `DIFFICULTY_BOSS_MULT`, `DIFFICULTY_SCORE_MULT`, `DIFFICULTY_GOLD_MULT`, `DIFFICULTY_XP_MULT`, and `DIFFICULTY_MONSTER_MULT` — defined before `combat.py` was imported, then injected INTO combat at startup. combat.py's own definitions (updated in v0.7.11) were silently overwritten every launch
- On Champion: boss stats ran at 1.30x (intended 1.50x), score at 1.35x (intended 1.50x), gold at 1.25x (intended 1.50x)
- Fix: main now imports all five from `combat.py` instead of defining its own. The injection lines become harmless self-assignments of the same dict objects
- Consequence: every Champion run before this fix — including the first Champion Chimera victory — was against ~13% weaker bosses and earned less score/gold than designed

### Boss intervention timing fix
- The lose-with-dignity path (Beast Gods banish the boss after a long fight) gated on `combat_cycles >= 4`, but `combat_cycles` only increments at the END of the enemy's turn
- Dying DURING the boss's turn (e.g. Patronus Double Strike) silently lost that cycle's increment — and on charge-based bosses the cycle count drifted behind the on-screen round number
- A round-6 death on the Patronus fight registered as fewer than 4 cycles and triggered the hard "Overwhelmed" defeat instead of the earned intervention
- Fix: both Chimera and Patronus interventions now gate on `rounds_survived >= 5` using `max(turns_survived, combat_cycles)`, so neither counter can rob the player of credit
- Docstrings updated to match

### Brawl Master mastery rework
- Old: flat +2 min/max ATK (via TITLE_BUFFS). By mid-game this was rounding error — "+2 ATK is a joke"
- New: permanent 20% ATK multiplier stored as `hero.brawl_master_atk_mult = 1.20`, applied to:
  - `warrior_skill_base_roll()` — both single-weapon and dual-wield paths
  - `player_basic_attack()` — after `warrior_dual_wield_attack_roll()` returns
- Scales with gear, stats, and dual-wield investment instead of being a fixed add
- Power Strike Rank 5 impact scaling bumped from 100% (`base_roll`) to 120% (`(base_roll * 6) // 5`). Total PS R5 output is now hit (100%) + impact (120%) = 220% of base
- TITLE_BUFFS entry for `brawl_master` cleared to `{}` (multiplier applied in combat, not as a one-time stat buff)
- Mastery description updated: "+20% ATK permanently. Power Strike now deals 220% damage at Rank 5."

### Armor socket expansion — six new item types
All use the existing SOCKET_POWER_RATIO (0.75) and the insert/remove/equip/unequip delta system.

**Reinforcement Crystals** (AP Crystal, HP Crystal, Defence Crystal, ATK Crystal):
- Added to `SOCKETABLE_INTO_ARMOR` set in crafter.py
- `armor_socket_stat_bonus()` expanded from returning `(def_bonus, hp_bonus)` to `(def_bonus, hp_bonus, ap_bonus, atk_bonus)` — crystal values come from `CRYSTAL_RARITY_VALUE` at socket power
- All callers in equipment.py (`equip_item`, `unequip_item`, DEF recalculation) updated to handle the 4-tuple
- Insert/remove functions in crafter.py handle per-crystal-type live deltas
- Resolves the earlier "Defence Crystal and ATK Crystal have no consumption path" flag

**Javelina Tusk / Sharpened Tusk** — Spiked Armor:
- Added to `SOCKETABLE_INTO_ARMOR`
- New `_tusk_retaliation()` helper in combat.py: when enemy basic attack deals damage (`actual > 0`), checks player's equipped armor sockets for a tusk, applies retaliation bleed using the tusk's own rarity stats at 75% socket power
- Uses existing `bleed_turns` system (already ticked by `collect_dot_ticks()` on the enemy's turn)
- Does NOT proc on DoT damage to the player — prevents infinite cascade
- Only first tusk in sockets procs — no double-stacking from two tusks
- Was already fully spec'd in the PLANNED section of crafter.py; this implements it

**Soul Pendant** — Soul Ward:
- Added to `SOCKETABLE_INTO_ARMOR`
- New `_soul_pendant_armor_heal()` helper in combat.py: when enemy basic attack deals damage, heals the player using the pendant's `drain_heal_min/max` stats at 75% socket power
- Defensive mirror of weapon-socket drain (weapon = you hit them, you heal; armor = they hit you, you heal)
- Only first pendant in sockets procs

### Balance
- **Wolf Pup Rider** base DEF 5 → 4. At Hardened + Champion difficulty (1.20x monster mult), was hitting 7 DEF — only 2 points below the Fallen Warrior boss (9 DEF at Champion). Now lands at 6 Hardened+Champion
- **SS rank threshold** 9,000 → 9,500. First real 1.50x Champion score was 9,237 (Dark Champion, female run, River Warrior + Charismatic Speaker + double berserk + Death Defier save + 200+ gold). Landed SS too comfortably for "God Champion." S+ at 6,500 unchanged

### Big Spender title latch
- Previously checked only at run-end (`ending gold == 0`), so the Patronus path's +100 gold reward voided it
- Now latches in `spend_gold()` the instant gold first touches exactly 0, stored as `warrior._big_spender_earned = True`
- Run-end scoring in score.py honors the latch OR ending-at-0, whichever is true

### End-game narrative
- **Weapon-weakening foreshadowing** added to both victory endings in combat.py
  - Good/flee path (after escape): "the fury it carried was the arena's and never truly yours"
  - Evil/Beast Gods path (under the brand): "the Gods will decide how much of it you earn back"
  - Flavour only, no mechanics stated — diegetic justification for the Game 1→2 weapon reset

### UX
- **End-of-run prompt de-duplication**: score screen → "Press Enter to close the score screen...", combat log → "Press Enter to close the combat log...", leaderboard → "Press Enter to finish your run..."
- **Difficulty select screen** text corrected: Champion now shows "1.5x score, 1.5x gold" (was displaying old stale 1.35x/1.25x)

### Title
- Game renamed to **Journey to Winter Haven: A New Champion Rises**

---

## v0.7.17 — Bug Fix Sweep, Pelt Curing & Armor Sockets, Reinforcement Crystals
*July 7, 2026 | Session 24*

Started as a run of real bugs traced back from actual play — a lost Champion run, a stat point that kept vanishing, a weapon that priced like junk, an off-hand equip that quietly halved damage, a Death Defier save that got undone one hit later — then turned into finishing off the armor socket system that's been a "Coming Soon" stub since v0.6.20, plus a full pelt-curing economy built around it. Files changed: `combat.py`, `ui.py`, `equipment.py`, `merchant.py`, `shared.py`, `crafter.py`, `Journey_To_Winter_Haven_v_07_17.py`.

### Bug fix: Flayed One debuff — snapshot-recompute replaced with incremental deltas
- Old system (`ui.py`'s `_flayed_apply_player_debuff`) snapshotted the warrior's ATK/DEF once on first charge, then recomputed `base - charges` from that snapshot on every subsequent tick — if the player's REAL stats changed mid-fight (a level-up Defence point), the next tick silently overwrote the gain with the stale snapshot's math
- Rewritten to track `flayed_charges_applied` / cumulative `flayed_atk_penalty` / `flayed_def_penalty` and only ever apply the DELTA between the new charge count and what's already been applied — a stat gained mid-fight is never touched by this system, it just rides underneath the penalty and reappears in full when `combat.py`'s cleanup adds the penalty back
- Spawn-time debuff (`combat.py`, Flayed One's opening "aura already pulsing" hit) now routes through the same shared function instead of duplicating the old penalty math, so there's one system of record
- Verified via simulation: defence 5 → debuffed to 4 → mid-fight +1 stat point → charge rises to 2 → cleanup correctly restores to 6 (not the stale 5)

### Bug fix: Skill Rank-Up Potion wiped banked partial SP
- `combat.py`'s potion rank-up flow force-advanced the rank correctly but then hard-reset `hero.skill_progress[chosen_key] = 0` — any SP already banked toward that rank vanished instead of carrying forward
- Fix: leave `skill_progress` untouched; since recipe/skill costs are non-decreasing per rank, a banked amount that was valid toward the old rank's cost is still valid (never overflows) toward the new rank's cost. Added a confirmation print showing what carried over

### Bug fix: base_defence desync — the actual root cause of "my stat point vanished after a fight"
- `recalculate_defence()` (built in v0.7.12 for the Defence Warp fix) fully recomputes `hero.defence = base_defence + gear + set bonuses` and runs unconditionally after essentially every fight via `clear_all_status_effects()`
- Two paths granted a permanent Defence point by only doing `hero.defence += 1`, never touching `base_defence`: the main Level-Up Menu's "+1 Defense" choice (`Journey_To_Winter_Haven_v_07_17.py`) and the Stat Point Potion's inline "+1 Defense" choice (`combat.py`). Every other Defence-granting path (random level-up buff, title buffs, Jack of All Trades) already updated both correctly
- Result: a stat point spent through either broken path displayed correctly immediately, then silently reverted to its pre-point value the moment the next fight's cleanup ran — no error, no message, just gone
- Both paths now update `base_defence` alongside `defence`. Confirmed via simulation matching the exact reported symptom (3 → 2 across a fight) with the old code, and 3 → 3 with the fix

### Bug fix: merchant weapon tier-pricing — Goblin Shortbow/War Blade priced as tier-1
- Equipment pricing is `rarity_base × tier_multiplier` (documented in `merchant.py` since v0.6.19), but the merchant's own weapon-stock factory closures never set `tier=` on Goblin Shortbow or Goblin War Blade — only the drop-table version in `equipment.py` had it right (Shortbow tier 2, War Blade tier 3)
- `_equipment_price()`'s fallback silently defaulted both to tier 1, so a Normal War Blade rang up at 10g — identical to a basic Rusted Sword
- Fixed by tagging both merchant factories with the same tier values already used in the drop table. Normal-rarity result: Shortbow 10g → 20g, War Blade 10g → 30g

### Bug fix: equip routing silently parks weapons in the untrained off-hand penalty slot
- `equip_item()`'s 1H-weapon routing auto-fills whichever hand is empty with zero regard for Dual Wielder training — main-hand occupied + off-hand empty always routed the new weapon to off-hand, even though an untrained (Rank 0) off-hand weapon rolls at a flat 50% damage penalty (`warrior_dual_wield_attack_roll()`, Session 19 rework)
- Confirmed as the actual cause of a real loss: a boss-reward Weapon Core (resolves to "Lightrender", a 1H weapon) landed in the penalty slot with no warning, while the player's existing weapon sat untouched in main-hand
- Fix: when filling the off-hand would create an untrained dual-wield setup, stop and ask — "Equip anyway (half damage)" vs "Replace main-hand instead" (old main-hand piece goes to the bag) vs cancel. Only triggers for the genuine penalty case (weapon+shield combos and trained Rank 1+ players are unaffected)

### Bug fix: Chimera's Fury Overload could undo a fresh Death Defier save in the same turn
- Fury Overload lands two hits per enemy turn: a basic attack, then (if the player's still alive) Primordial Surge as a true-damage follow-up, no turn in between
- If the basic attack was the lethal hit, Death Defier correctly fired and saved the player — but the code then unconditionally fired the Surge anyway since the player was "still alive," finishing them off with no charge left to catch it and no visible sign the save had done anything
- Fix: snapshot `death_defier_used` before the basic attack; if it just flipped True as a result of that specific hit, skip the Surge for this turn entirely (with a flavor line) instead of firing it. Doesn't affect the case where the player was already alive without needing the save — Surge still fires normally then

### Armor sockets — real system, replacing the v0.6.20 preview stub
- `_SOCKET_COUNTS_ARMOR` (`shared.py`) rebalanced: Poor/Normal 0, Uncommon 1, Rare/Epic 2, Legendary 3, Mythril 4 (previous table: Normal/Uncommon 1, Rare+ flat 2, no Poor entry)
- `crafter.py`'s `_armor_socket_preview` (pure "coming soon" text, no mutation) replaced with `_armor_socket_loop` / `_show_socket_menu_for_armor` / `_socket_item_into_armor` / `_unsocket_item_from_armor` — a working mirror of the existing weapon-socket UI, same `SOCKET_OPERATION_COST` (5g per operation) and `SOCKET_POWER_RATIO` (75% power)
- New `armor_socket_stat_bonus(item)` helper sums (defence, hp) contributed by an armor piece's filled sockets. Hooked into three places for consistency: `equip_item`/`unequip_item` (so equipping a pre-socketed piece from the bag applies/reverses correctly) and `recalculate_defence()`'s gear sum (so a post-fight recompute never loses socket-derived defence — same authoritative-recompute pattern that fixed Flayed One above)
- HP side tracked via direct delta application (`_apply_equipped_armor_socket_delta`), gated on whether the socketed piece is the one currently equipped — matches how gear HP bonuses already work elsewhere, no recompute-from-scratch equivalent exists for HP anywhere in the codebase

### Pelt curing — the material economy behind armor sockets
- Raw Wolf Pelt / Dire Wolf Pelt stay directly wearable (`slot="armor"`) — no change to that baseline behavior after some back-and-forth on whether to lock them behind curing entirely
- New crafter action **Cure Pelts**: flat 5g (`CURE_COST`, matches `SOCKET_OPERATION_COST` — curing is prep work for socketing, not a rarity-scaled service), consumes one raw pelt (bag or equipped — unequips cleanly first via the existing `unequip_item` reversal), produces a "Cured Wolf Pelt"/"Cured Dire Wolf Pelt" at the same rarity, `slot="material"` (not wearable — `equip_item` now rejects any unknown/non-equipment slot with a clear message instead of crashing)
- Cured Pelts are the only items in `SOCKETABLE_INTO_ARMOR` for now — feed either the socket system above, or the reworked recipes below

### Wolf-Hide / Dire Wolf recipes — full rarity-scaling rework
- Recipes now require the CURED name specifically (`"Cured Wolf Pelt"` not `"Wolf Pelt"`) — a raw pelt can no longer feed a recipe directly, it has to be cured first
- Old model: fixed output stats regardless of input rarity, rarity only bought a gold discount (documented reasoning: "different rarities of crafted gear is kinda silly"). New model (Nathan's call after realizing the old model wasted high-rarity pelts on recipes): recipe stat fields are now the Normal-rarity BASELINE, scaled by `CRAFT_RARITY_STAT_MULTIPLIER` (Poor ×0.6 up to Mythril ×3.2) using whichever rarity tier the player has enough of every required (non-crystal) component at — same `_highest_input_rarity` function as before, repurposed
- Gold cost inverted to match: `CRAFT_RARITY_COST_MULTIPLIER` climbs faster than the stat curve (×0.5 Poor up to ×9.0 Mythril) — better output costs meaningfully more, instead of the old discount-for-rarity model
- Crafted output's own `rarity` field now matches the tier it was crafted at (was hardcoded `"normal"` always) — a Legendary-cured Hood displays and plays as Legendary gear
- `RARITY_ORDER` (crafter.py's local copy, used only for this discount/scaling logic) expanded from 4 tiers (poor/normal/uncommon/rare) to the full 7 — previously had no concept of epic+ at all
- Recipe browsing menu (`_render_recipe_set_menu`) now shows a live stat preview scaled to whatever rarity the player can currently afford, instead of a fixed number

### Reinforcement Crystals — new component category
- Four new crafter-only components: AP/HP/Defence/ATK Crystal — deliberately NOT reusing the merchant's equivalent rings (Spirit Crystal, Stoneheart Pendant, Stoneskin Band, Tiger Fang), since consuming a wearable ring as a crafting ingredient creates an awkward "wear it or feed it to a recipe" choice with an item bought at a different shop
- Full rarity tiers with a LINEAR per-tier value (`CRYSTAL_RARITY_VALUE`) — Nathan's exact call for AP Crystal (Poor +1 ... Mythril +7), same shape applied to the other three (HP: 5/10/15/20/25/30/35; Defence/ATK: same 1-7 as AP). Deliberately separate from `CRAFT_RARITY_STAT_MULTIPLIER`'s steeper curve — crystals are meant to be simple and predictable
- Folded straight into `COMPONENT_TYPES` (not a bespoke stock path) so they inherit the standard guaranteed-Normal + wildcard rarity roll, including the difficulty-gated ceiling, for free
- Wolf-Hide/Dire Wolf Hood now requires an AP Crystal, Cloak an HP Crystal — Jerkin (plain 2-pelt DEF/HP core) and Charm/Talisman (already had Javelina Tusk/Soul Pendant as their own secondary ingredient, kept as-is) unchanged
- **Important fix caught during implementation:** since crystals have their own real rarity tiers now, they had to be explicitly EXEMPTED from `_highest_input_rarity`'s "highest tier you have enough of everything at" calculation — otherwise a Poor crystal would silently cap the whole piece's pelt-driven scaling at Poor, or a high pelt would be wasted pairing with a low crystal. The crystal's bonus is computed completely independently (`_recipe_crystal_bonus`, based on whichever specific copy would be consumed — lowest rarity first, same rule as every other component) and layered on top of the pelt-scaled baseline in `make_crafted_item`, not re-scaled itself. Verified: Poor pelt + Mythril crystal → weak DEF/HP but full +7 AP; Legendary pelt + Mythril crystal → both maxed

### Champion difficulty epic-chance — pelts and crystals
- `_roll_wildcard_rarity()` (crafter's component shop stock) previously had no Champion-specific ceiling bump at all — Normal and Champion both topped out at Rare, only Noob had a (downward) adjustment
- First pass made Champion's "rare" roll upgrade to "epic" unconditionally 20% of the time it landed on rare — but that's NESTED inside the ~20%-weight rare branch, netting only ~4% overall, not the flat 20% Nathan asked for
- Corrected to an independent roll layered on top of whatever tier was picked (matches `merchant.py`'s actual existing mechanic — `if _diff == "champion" and random() < 0.20: variants.append("epic")` is unconditional, not nested inside its own rare check). Simulated 30k rolls: lands right at ~20% epic on Champion, cleanly separate from the poor/uncommon/rare weighting underneath

### Crafter stock scarcity — nothing guaranteed
- Every one of the (now 11) component types independently rolls `CRAFTER_ITEM_APPEAR_CHANCE` (75%) to appear AT ALL per crafter visit — previously every type was guaranteed to show up (only its specific rarity varied)
- When a type does appear, the existing guaranteed-minimum-2-stock rule is unchanged
- Deliberately less aggressive than the merchant's "3 random picks from a big pool" scarcity — with only ~11 component types total, a low per-item chance would too easily lock a player out of every recipe path at once. 75% independent per item means most visits still have most things, but true absence is real and noticeable
- `_show_component_category_menu` updated to show "(none in stock today)" for an absent type and a whole-category "Slim pickings" message if every type in a tab whiffed, instead of silently showing nothing
- Simulated 2000 visits: every component type landed at 74-77% appearance rate, minimum stock always ≥2 when present

---

## v0.7.16 (pending) — Bar Recoloring, Bleed-Cleanse Fix, War Cry/Defence Break Damage Rework, Assassin's Strike
*July 6, 2026 | Session 23*

Started as a one-line request to recolor the new HP bars, then turned into a real bug hunt after a Champion run was lost to Hardened Goblin Warrior — the death traced back to Frostpine Tonic silently not clearing bleed mid-fight. That opened up a broader look at War Cry and Defence Break, which had never dealt damage at all since they were written, and ended with a new hidden capstone move plus a Dual Wielder integration pass across three skills. Files changed: `ui_bars.py`, `combat.py`, `hero.py`.

### `ui_bars.py` — Identity-first bar coloring
- `_pct_color()` now takes a `side` param (`"hero"` / `"enemy"`) instead of just a percentage
- Enemies: always a red family — `red1` (>50%), `red3` (25–50%), `dark_red` (≤25%) — since they're "the threat" and don't need a health-state read
- Heroes: blue family — `dodger_blue1` / `steel_blue1` — but flips to `red1` under 25% HP as a hard override, preserving the classic low-HP warning cue
- `stat_bar()`, `_render()`, `hp_line()` all take the new `side` param (defaults to `"hero"`, so existing hero calls are unaffected)
- `combat.py`'s one enemy HP print (`hp_line(enemy.display_name.title(), ...)`) updated to pass `side="enemy"`
- Verified with `force_terminal=True` + raw ANSI inspection: hero-healthy renders `38;5;33` (blue), enemy renders `38;5;196` (red), hero-critical correctly overrides to the same red

### Bug fix: Frostpine Tonic / Cure-All Tonic never cleared bleed
- Both potions' status-clear blocks cleared poison, fire/burn stacks, acid stacks, paralysis, and blindness — but `bleed_turns`, `bleed_dmg_min/max`, and `warrior_bleed_dots` (Goblin War Blade / Pack Hunter-style stacking bleed) were never touched. Frostpine's own inline comment says it clears "all status effects" — bleed was just missed when that block was written
- Confirmed as the root cause of a real lost run: Champion-difficulty Hardened Goblin Warrior (60 HP scaled) stacked up to 2 bleed stacks (3–5 dmg/tick, 4 turns each) via Savage Slash, with zero way to cleanse mid-fight
- Both potions now reset `bleed_turns = 0`, `bleed_dmg_min = 0`, `bleed_dmg_max = 0`, `warrior_bleed_dots = []`
- Cure-All's docstring/comment updated to list bleed among what it clears

### War Cry — now lands a strike, not just a buff
- Previously: pure ATK buff (+10/15/20/25/35% for 3–4 turns), zero damage on cast
- Now: rolls a base attack and adds the same rank% as bonus damage, dealt immediately, in addition to the existing buff being applied for future turns
- Long-standing `# TODO: trigger_pressure_feedback(hero, enemy) — enemy not in scope here yet` finally resolved — `war_cry()` signature changed to `war_cry(hero, enemy, chosen_rank=None)`, one call site updated (`hero.py`'s combat menu lambda)
- Rank descriptions in `SKILL_DEFS["war_cry"]` updated to read "Strike + buff: ..." instead of just "+X% ATK..."

### Defence Break — now strikes through the gap it opens
- Previously: only dealt damage in the corner case where DEF hit exactly 0 (+1 true damage); every other cast was pure debuff, no damage
- Now: always lands a main-hand strike, calculated against the enemy's FRESH (already-reduced) DEF — the corner case of fully breaking DEF to 0 still adds its old +1 true damage bonus on top
- Rank descriptions in `SKILL_DEFS["defence_break"]` updated similarly

### New: Assassin's Strike — hidden capstone combo
- Unlocks automatically at Power Strike Rank 5 + Dual Wielder Rank 5 + two weapons equipped. Not a separate learned skill — no skill point cost, just a fusion of two already-maxed skills, gated by `assassins_strike_available()`
- Main-hand and off-hand roll independently and sum (no passive Dual Wielder rank% baked in, same "don't compound" rule Power Strike follows), then the combined total gets a flat +75% fusion bonus (`ASSASSIN_STRIKE_BONUS_PCT`)
- Each weapon independently rolls its own 75% chance (`ASSASSIN_STRIKE_PROC_CHANCE`) to fire its on-hit procs via `_fire_weapon_native_procs()` — replaces main-hand's normal guaranteed proc and off-hand's normal 50%-at-rank-5 chance for this move only
- New `hero.py` menu entry, only shown when `assassins_strike_available(hero)` is true
- AP cost started at 4, dropped to **3** after a balance check (see below)

### Dual Wielder integration — Power Strike, War Cry, Defence Break
- **The gap:** all three skills previously called `warrior_main_hand_attack_roll()`, meaning a dual-wielder's off-hand weapon contributed literally nothing when using them — only Assassin's Strike (brand new this session) and normal basic attacks benefited from a second weapon
- New shared helper `warrior_skill_base_roll(warrior)`: if two weapons are equipped AND Dual Wielder is Rank 1+, rolls both weapons independently and sums them (no passive DW rank% baked in, reserved for normal attacks so it doesn't compound with the skill's own rank bonus). If untrained (Dual Wielder Rank 0) or not dual-wielding, falls back to the exact old main-hand-only behavior
- **Important gate, added after initial pass:** the off-hand only contributes with Dual Wielder Rank 1+. Two weapons equipped with 0 ranks invested still only hits with the main hand — simply owning a second weapon doesn't make the player proficient with it
- `power_strike()`, `war_cry()`, `defence_break()` all swapped from `warrior_main_hand_attack_roll()` to `warrior_skill_base_roll()`

### Bonus-stacking gap closed
- War Cry, Defence Break, and Assassin's Strike's own strikes previously didn't call `get_damage_bonuses()` at all — meaning adrenaline, Berserk, equipment bonus damage, and even an already-active War Cry buff didn't apply to these moves' own damage, even though every normal basic attack and Power Strike already picked all of that up
- All three now call `get_damage_bonuses(warrior, "basic attack")` for a flat `hit_bonus`, added on top of (not multiplied by) each skill's own rank%/fusion bonus — same hit/scale split Power Strike already used
- War Cry specifically: `hit_bonus` is computed *before* the cast overwrites `hero.war_cry_bonus`/`war_cry_turns`, so a recast still benefits from the old buff one last time. Print line disambiguates the two — "War Cry N" (old buff, from `hit_parts`) vs. "War Cry Strike N" (this cast's own bonus) — to avoid looking like a duplicate

### Balance check — Assassin's Strike vs. dual-wielding Power Strike
- Simulated 20,000 casts each after the Dual Wielder integration above: dual-wielding Power Strike Rank 5 averaged 18.95 dmg for 3 AP (6.32 dmg/AP) vs. Assassin's Strike's 16.37 dmg for 4 AP (4.09 dmg/AP) — the "capstone" was strictly worse than a component skill on both total damage and efficiency
- Root cause: Power Strike's rank% bonus applies to the *combined* main+off roll, and at Rank 5 that bonus is already 100% — compounding with a second weapon's full roll with nothing else in the kit to check it
- Fix applied: Assassin's Strike AP cost 4 → 3, bringing dmg/AP to 5.45 vs. Power Strike's 6.33. The remaining gap is accepted as fine — Power Strike out-damaging a combo move 1:1 is expected, and Assassin's Strike's real differentiator is the double-proc chance (bleed/poison/acid/blind landing together), not raw numbers
- Flagged but not acted on: rank 5 abilities across the board (3 AP) may be undercosted relative to what they now do post-rework — candidate for its own balance pass once this batch is playtested



Session started from a chat-side mockup exploring whether the `rich` library could improve on plain "Current HP: X/Y" text prints. Landed on color-coded bars (green >50%, yellow 25–50%, red <25%) and decided to wire it into the real codebase rather than leave it as a demo.

### New: `ui_bars.py`
- New standalone module: `hp_line(label, current, max, icon=..., width=20, color=None)`, `ap_line(current, max, ...)`, `sp_line(current, max, ...)`
- `stat_bar()` handles the percentage-to-color logic once, so call sites don't need to reimplement threshold checks
- Wraps `rich.console.Console` output via `.capture()` so it can still be used with plain `print()` at call sites — no need to route every print through a `rich` Console object directly
- Falls back to the old plain-text format automatically if `rich` isn't importable, so this module is safe to add to `requirements.txt` without risking a hard crash on an unconfigured machine

### `combat.py` — HP/AP prints swapped to bars
- All four heal potion tiers (heal/super/mega/full) — `print(f"Current HP: ...")` → `print(hp_line(hero.name, ...))`
- All four AP potion tiers (ap/super_ap/mega_ap/full_ap) — same swap for `ap_line()`
- Elixir (combo 50% HP + 50% AP potion) — now prints both bars instead of one combined numeric line
- Post-attack enemy HP display (previously `print(f"❤️ {enemy.display_name.title()} HP: ...")`) now renders as a bar
- **Note:** used `hero.name` rather than hardcoding a character name, so this works correctly for any save file, not just the current dev playtest character
- Left the `log()`-routed HP/AP mentions (combat log entries, battle summaries) as plain text for now — those get replayed through `view_combat_log()`'s own `print()`, and raw `rich` markup would show as literal bracket text if piped through unrendered. Converting those would need `log()` itself to route through a `rich` Console, which is a bigger change than this session scoped for.

### `requirements.txt`
- Added `rich` (bars) and `ruff` (dev-only linter, not required to run the game)

### Deliberately scoped out this session
- Combat log entries and battle summary text (`combat_log.py`) — still plain text, flagged above
- SP bars — `sp_line()` exists in `ui_bars.py` but nothing in the current codebase tracks an SP stat yet, so it's unused for now, ready whenever that system exists

---

## v0.7.14 (pending) — Champion Balance Pass, Combat Detail Toggle, Tusk Sharpening Rework, Chimera Turn-Skip Fix
*July 1, 2026 | Session 21 | Played live against Champion difficulty throughout the session — several fixes came directly from that run*

Session ran alongside an actual Champion playthrough (Saeculum, dual-wielding two Imp Tridents + a Javelina Tusk). Balance questions came up organically as fights happened, so most of these numbers got sanity-checked against real combat math on the spot rather than theorized in the abstract. Files changed: `Journey_To_Winter_Haven_v_07_13.py`, `combat.py`, `equipment.py`, `crafter.py`, `monsters.py`.

### Champion Difficulty — Score Multiplier
- `DIFFICULTY_SCORE_MULT["champion"]` in the main file: 1.50 → 1.35. Reasoning: boss stat multiplier (`DIFFICULTY_BOSS_MULT["champion"]`) is 1.30 — the score multiplier overshooting it by 20 points made Champion's score reward feel disproportionate to the actual difficulty spike
- `difficulty_select()`'s screen text had a hardcoded "1.5x score, 1.25x gold" string that didn't reference the actual constant — now reads "1.35x score" to match
- **Side discovery, not a bug but flagged for cleanup:** `combat.py` keeps its own local placeholder copies of every `DIFFICULTY_*` dict (e.g. a stray `DIFFICULTY_BOSS_MULT` with champion at 1.50, not 1.30). These get overwritten by the main file's injection block (`_combat_module.DIFFICULTY_BOSS_MULT = DIFFICULTY_BOSS_MULT`) at import time, so there's no live bug — but it's a fragile two-source-of-truth pattern worth cleaning up eventually

### New: Combat Detail Toggle
- New `COMBAT_DETAIL` global (`"summary"` or `"full"`) in the main file, defaulting to `"summary"`, synced into `combat.py` via the same injection pattern already used for `DIFFICULTY`
- New `combat_detail_select()` function, called right after `difficulty_select()` in `main_menu()` — one-time choice, locked for the run
- `combat.py`'s dual-wield swing print (previously gated only on `debug_mode`) now also fires when `COMBAT_DETAIL == "full"`: `if getattr(warrior, "debug_mode", False) or COMBAT_DETAIL == "full":`
- Modeled after the Replit sister project's own start-of-run "summary vs full breakdown" prompt

### Imp Trident — Rarity Ladder Rebalanced
- **Bug found:** `IMP_TRIDENT_STATS["rare"]` was `{"atk_min": 2, "atk_max": 2, "proc_chance": 0.50, "proc_bonus": 2}` — identical ATK and proc chance to Uncommon, only proc_bonus differed by 1. A full rarity tier was providing almost nothing.
- New table, Rare through Mythril rebuilt as a clean +1 ATK / +1 proc bonus / +10% proc chance staircase per tier:
  - Rare: 3/3 ATK, 60% chance, +2 bonus
  - Epic: 4/4 ATK, 70% chance, +3 bonus
  - Legendary: 5/5 ATK, 80% chance, +4 bonus
  - Mythril: 6/6 ATK, 90% chance, +5 bonus (proc chance lands back at the original 90% mythril had before the change — coincidental but convenient)
- Poor/Normal/Uncommon left untouched
- Comment block above `IMP_TRIDENT_STATS` updated to match

### Javelina Tusk Sharpening — Full Rework
Previously: flat 15g cost regardless of rarity, output rarity == input rarity (a same-tier stat remix, not progression).

New behavior in `crafter.py`'s `_upgrade_tusk()`:
- **Gold cost** now `TUSK_UPGRADE_GOLD_BY_RARITY` — Poor 5g, Normal 10g, Uncommon 15g, Rare 20g, Epic 25g, Legendary 30g, Mythril 35g (+5g per tier)
- **Output rarity** bumps ONE tier above input (Poor→Normal, Normal→Uncommon, ... Legendary→Mythril)
- **Mythril input is a special case:** produces a new **"Mythril+"** tier instead of capping out at Mythril again. Registered via a new `EXTRA_RARITY_TIERS` dict in `equipment.py`, scoped per-item on purpose:
  ```python
  EXTRA_RARITY_TIERS = {
      "Javelina Tusk": {
          "trigger_rarity": "mythril",
          "key": "mythril_plus",
          "label": "Mythril+",
      },
  }
  ```
  This does NOT touch the global `RARITY_ORDER` list, so merchant pricing (`EQUIPMENT_RARITY_BASE_PRICES`), drop tables, and every other recipe's discount-tier logic are completely unaffected — only `_upgrade_tusk()` and the tusk-upgrade shop listing know this tier exists. Adding a "+" tier for a different item later: add an entry here, give it an `atk_bonus` (or relevant stat) in that item's stats table under the same key, pass an `overrides` dict computed however that item's formula works.
- **Bleed turns / bleed damage computed live**, not read from a fixed table: `scale_bleed_stat()` (new helper in `equipment.py`) takes the RAW Javelina Tusk's own stat at the INPUT rarity and scales it 50% up, rounded up, minimum 1. So a Poor tusk sharpened gets a 50% bump off Poor's own (mostly nonexistent) bleed numbers, a Mythril tusk sharpened gets a 50% bump off Mythril's already-strong numbers — output scales with what you fed in
- **ATK bonus** still comes from `SHARPENED_TUSK_STATS`, just keyed to the new OUTPUT rarity now instead of input; added a `"mythril_plus"` entry (`atk_bonus: 5`) for the new tier
- `_make_component()` gained an optional `overrides` parameter so formula-driven crafts (the Sharpened Tusk branch, currently) can supply computed stats without needing every possible rarity pre-populated in the static table — reusable for future formula-based crafting recipes
- Shop listing (`_tusk_upgrade_loop`) updated to preview both the per-tusk cost and the resulting output rarity/tier before confirming
- Full verified table (Input → Cost → Output | ATK | Bleed):
  ```
  Poor      ( 5g) -> Normal      | +1 ATK, 1t bleed, 1-1 dmg
  Normal    (10g) -> Uncommon    | +1 ATK, 2t bleed, 2-2 dmg
  Uncommon  (15g) -> Rare        | +2 ATK, 3t bleed, 2-3 dmg
  Rare      (20g) -> Epic        | +2 ATK, 3t bleed, 3-5 dmg
  Epic      (25g) -> Legendary   | +3 ATK, 5t bleed, 3-6 dmg
  Legendary (30g) -> Mythril     | +4 ATK, 5t bleed, 5-8 dmg
  Mythril   (35g) -> Mythril+    | +5 ATK, 6t bleed, 6-9 dmg
  ```

### Chimera — Turn-Skip Fairness Fix
**Root cause investigation, triggered by an actual Session 21 death:** poisoned, then paralyzed, died with no further input. Traced through `resolve_player_turn_stop()` in `combat.py` and found the "Arena intervenes" consecutive-skip guard — which breaks turn-skip chains for every other monster in the game — has an explicit exception carved out for Young Chimera:
```python
if getattr(warrior, "last_turn_skipped", False) and getattr(enemy, "name", "") != "Young Chimera":
```
Combined with both `paralyzing_shot` (called with `paralyze_turns=2` from the dispatcher) and `blinding_charge`'s `is_chimera` branch (`apply_turn_stop(hero, turns=2)`) hard-locking 2 full turns each, a poison-then-paralyze (or paralyze-then-blind) sequence could chain 2+ turns of complete player helplessness against the one boss in the game where the safety valve is off — with poison ticking and Chimera's passive heal (`chimera_passive_heal`, 15% on Champion) landing for free on every one of those lost turns. Confirmed this as the actual mechanical cause of the death, not variance.

**Fix — scoped entirely to Chimera's own move branches, not the shared turn-stop system used by every other monster:**
- `chimera_special_dispatcher()`: `paralyzing_shot(enemy, warrior, paralyze_turns=2)` → `paralyze_turns=1`
- `blinding_charge()`'s `is_chimera` branch: `blind_turns`/`apply_turn_stop` both `2` → `1`
- Both branches now also set `warrior.chimera_weakened_turns = 1` immediately after applying the (now single) hard skip
- New `chimera_weakened_multiplier(hero)` in `combat.py` — consume-on-read, returns `0.5` once if `chimera_weakened_turns > 0` (decrementing it), else `1.0`. Wired into both `player_basic_attack` and Power Strike's damage calc, mirroring the existing `blind_damage_multiplier()` pattern exactly
- Net effect: the second hard-locked turn (zero agency) is replaced by one turn where the player can still act, just at half power — real cost, but never a second turn of pure helplessness
- Regular (non-Chimera) paralyze/blind sources — Goblin Archer's `paralyzing_shot` default `paralyze_turns=1`, standard `blinding_charge` non-chimera branch — were already 1 turn and are completely untouched by this change
- **Deliberately left unchanged:** poison damage numbers, Chimera's passive heal percentage. Confirmed with playtesting that these are fine as-is — the death was a turn-skip stacking problem, not a raw numbers problem

---

## v0.7.13 (pending) — Dual Wielder Full Build-Out, Power Strike/War Cry Decoupling
*June 27, 2026 | Session 19 | Built remotely on tablet, no dev environment — not yet smoke-tested*

Session built entirely via dictation/chat while away from the dev computer — domain/SSL troubleshooting for umbrashadowgaming.com (GitHub Pages cert was stuck behind a DNS check that had actually already passed; resolved via remove/re-add of the custom domain field), lore design discussion (Replit sister-project scoping, arena/genetic-markers/roguelike system), then a full build pass on Dual Wielder. Files changed: `LORE.md`, `hero.py`, `equipment.py`, `combat.py`, `titles.py`, `score.py`.

### Dual Wielder Rank 2-5 — From Description to Real Code
- `SKILL_DEFS["dual_wielder"]` rank text in `hero.py` updated: ranks 2-5 now read +10/+15/+20/+25% ATK (was +5/+10/+15/+20%); rank 5 wording updated to describe the new 50% off-hand proc chance
- `upgrade_costs` changed from `[1, 2, 3, 4, 4]` to `[1, 2, 3, 4, 5]`
- Before tonight, only rank 1 (off-hand full damage) and the title's flat +1/+1 actually had code behind them — ranks 2-5's percentages were display text only

### Rank 5 Off-Hand Proc — `combat.py`
- Extracted the genuinely weapon-native proc effects (Imp Trident bonus damage, Goblin Dagger blind, Rusted Sword rot, Javelina Tusk / Goblin War Blade bleed) out of `player_basic_attack`'s inline code into a new shared helper, `_fire_weapon_native_procs(warrior, weapon, enemy, actual)`
- Main-hand call site behavior is unchanged — still fires every time, same as before
- New block after it: if `dual_wielder` rank ≥ 5 and the off-hand slot holds an actual weapon, roll 50% — on success, fire the same helper against the off-hand weapon's own stats
- **Deliberately excluded from duplication:** Pack Hunter and Apex Predator (Wolf-Hide/Dire Wolf set passives) and socketed accessory procs. Those aren't weapon-native effects — they're per-attack passives that already fire once in the main-hand pass. Duplicating them for off-hand would have been a real balance bug, not the feature that was asked for.

### Power Strike / War Cry Compounding Bug — Found and Fixed
- **Root cause:** Dual Wielder's bonuses were baked directly into `hero.min_atk`/`max_atk`. Power Strike's `base_roll = warrior_attack_roll(warrior)` and War Cry's `bonus = math.ceil(hero.max_atk * pct)` both read those same totals — so a fully-ranked dual wielder's already-inflated base roll got a *second* multiplicative pass from Power Strike/War Cry on top, producing roughly 4-5x damage instead of the intended ~2x
- War Cry has the identical root cause — same fix applies
- **Fix:** new `get_main_hand_only_atk(hero)` in `equipment.py`, new `warrior_main_hand_attack_roll(warrior)` in `combat.py` — Power Strike's `base_roll` and War Cry's `bonus` calculation both swapped to use these instead

### Dual Wield Damage Model — Full Rework (two independent rolls, not one pooled stat)
Nathan's preferred final design, replacing the original v0.6.18-era model where both weapons' ATK were pooled into one shared `hero.min_atk`/`max_atk` range:
- `apply_dual_wield_modifier` (`equipment.py`) simplified — its only remaining job is pulling off-hand's raw `atk_min`/`atk_max` back OUT of `hero.min_atk`/`max_atk` while dual-wielding (equip_item adds it in generically for any slot, same as armor), plus the title's flat +1/+1. Rank 0 halving and rank 2-5 ATK% both moved out of this function entirely.
- `get_main_hand_only_atk` simplified to a trivial passthrough — since off-hand is no longer pooled in, `hero.min_atk`/`max_atk` already *is* the main-hand-only value at all times. (This also means the Power Strike/War Cry fix above needed zero further changes once this rework landed.)
- New `get_off_hand_only_atk(hero)` (`equipment.py`) — returns the off-hand weapon's own independent roll range
- New `warrior_dual_wield_attack_roll(warrior)` (`combat.py`) — rolls main-hand and off-hand independently via `random.randint()`, halves the off-hand roll at rank 0, sums both, then applies the rank 2-5 ATK% to the *summed total* (not to either weapon individually)
- Basic attack's roll call site (`player_basic_attack`) swapped to this function — falls back to the old single-roll `warrior_attack_roll()` automatically for any non-dual-wield build, zero behavior change there
- `_format_dual_wield_lines` (`hero.py`) rewritten twice tonight to track the model changes — final version describes two independent rolls summed, shows each weapon's own range, and explains where the rank 2-5 % bonus actually applies

### Assassin Title — Scaffolded, Not Fully Built
- `dual_wielder` → `assassin` added to `MASTERY_MAP` in `titles.py`, following the exact same pattern as `power_strike` → `brawl_master`, etc.
- `TITLE_DISPLAY["assassin"] = "Assassin"`, `MASTERY_NAMES`/`MASTERY_DESC` entries added
- `score.py`: `"assassin": 250` added to `TITLE_SCORE_VALUES`, same tier as the other rank-5 mastery titles
- **Not yet implemented:** the actual 10%-chance bleed passive. Bleed dmg/turns numbers were never confirmed — left as an explicit TODO comment in `titles.py` rather than guessing

### Lore — Arena Inheritance & Genetic Markers (`LORE.md`)
- New section: difficulty selection confirmed as arena-only — main story (son's plot, Umbra's 20-years interludes) stays single-canonical, fixed difficulty
- Umbra's original Prologue Arena clear established as the first instance of the same "one perfect run, then roguelike forever" system used on every arena the son later discovers — not a special case, the template
- Reconciled an April 2026 design decision that had been discussed but never written down: title stat buffs persist whether equipped or not, and the son inherits the buffs silently with no title shown, surfaced via a path-dependent flavor line (good path: *"You feel unusually strong for your age"*; evil path: something colder — exact lines still TBD)
- Clarified resets are to **Arena Level** only — the character's actual main-game level is never touched
- Added the Mario Kart cup framing: each newly discovered arena pays gold exactly once on first clear, then folds permanently into one shared roguelike pool (its own "cup" with its own score system) rather than remaining a standalone gold source
- Open design questions flagged explicitly rather than guessed at: title stacking across multiple "best runs," whether there's a cap on inheritance, and what baseline a player who skips arena content entirely gets

### Site/Infra (not code, but happened this session)
- umbrashadowgaming.com's GitHub Pages "Not Secure" warning diagnosed — DNS records (Squarespace, migrated from Google Domains) were already correct, "Enforce HTTPS" was greyed out due to a stalled SSL cert request. Fixed via remove/re-add of the custom domain field in Pages settings to force a fresh Let's Encrypt request. Pending propagation confirmation.

---

## v0.7.12 — Global Leaderboard, Defence Fix, Solforged Scaling, Debug Overhaul
*June 12, 2026 | Session 17 | ~8 hours*

Largest single-session update of the v0.7 era. Started the day intending to build a global leaderboard and ended up redesigning the defence architecture, canonising the weapon core material lore, overhauling the debug loot system, and planning the full Solforged/Voidforged armor grade progression. Classic JTWH session.

### Global Leaderboard
- Supabase project created: "UmbraShadow39 leader board" / JTWH Leader Board org, West US (Oregon)
- `scores` table created via SQL editor with RLS policies — public read, anon insert
- `.env` file for credentials — `SUPABASE_URL` and `SUPABASE_ANON_KEY`
- `leaderboard.py` rebuilt from scratch with Supabase submission via `urllib` (no external deps)
- Four tiers: Noob, Warrior, Champion, Debug
- Debug tier conceived as "How Badly Can You Break My Game?" — separate board, no penalty, routes automatically when `warrior.debug_mode = True`
- `warn_debug_mode_score_impact()` — fires once per run on first debug menu entry
- `debug.py` patched: sets `warrior.debug_mode = True` and fires warning on first `debug_menu()` entry
- Main menu updated with `[3] View Global Leaderboard`
- First ever global entry: Debug King, S rank, Coward outcome, 5,667 pts 🐛

### Defence Warp Architecture Fix
- **Problem:** `defence_warp_original_defence` captured baseline before title/gear stacking. Delta restore math produced wrong values. Defence was 0 or 1 after Fallen fight even on next round.
- **Also:** `reset_between_rounds()` never called after `result == "win"` (Fallen path) in `arena_battle()` — the `break` skipped it entirely
- **Fix 1:** Added `self.base_defence = 0` to Warrior init — tracks stat-point defence only
- **Fix 2:** Every path that increments `hero.defence` via stat points or title buffs now also increments `hero.base_defence` — level_up_menu, random buff, `award_title_with_buff`, Jack of All Trades
- **Fix 3:** `recalculate_defence(hero)` added to `equipment.py` — `base_defence + sum(gear.defence) + wolf_set_bonus + dire_wolf_set_bonus`
- **Fix 4:** Both `clear_all_status_effects` and `reset_between_rounds` now call `recalculate_defence()` replacing delta restore
- **Fix 5:** `reset_between_rounds(warrior)` added before `break` in `arena_battle()` win block
- Files changed: `hero.py`, `equipment.py`, `combat.py`, `titles.py`, main file (1 line)

### Solforged Steel / Voidforged Weapon Core Scaling
- Material names canonised during lore discussion — "Solforged Steel" (sol = sun + Solari + forged), "Voidforged" (corruption strips the solar resonance)
- `equipment.py` refactored: old fixed stats replaced with `WEAPON_CORE_NOOB`, `WEAPON_CORE_WARRIOR`, `WEAPON_CORE_CHAMPION` tables
- `_get_weapon_core_stats(corrupted)` helper reads `DIFFICULTY` at runtime, Champion rolls random variant
- Champion variant rolled BEFORE 1H/2H choice — player sees real numbers
- DEF penalty formula for evil path: `floor(ATK / 2)` — natural scaling
- Material name shown in weapon selection screen
- Old stat dicts kept as aliases for backward compat

### Debug Overhaul
- **Rarity fix:** `make_loot(forced_rarity=chosen_rarity)` replaces `globals()["roll_rarity"]` hack. Root cause: `globals()` in `debug.py` only patches debug's namespace, `roll_rarity` in `equipment.py` was never reached
- **Weapon split:** Single "Lightrender / Destiny Definer" entry replaced with 4: Lightrender, Destiny Definer, Duskbringer, Destiny Destroyer
- **Weapon core handler:** `DEBUG_LIGHTRENDER`, `DEBUG_DESTINY_DEFINER`, `DEBUG_DUSKBRINGER`, `DEBUG_DESTINY_DESTROYER` added to DEBUG_ sentinel in both mode A and B — builds item directly from `_get_weapon_core_stats()` bypassing path logic
- **Dual Wielder:** title grant now auto-sets `skill_ranks["dual_wielder"] = 1` if missing

### Balance Pass
- `DIFFICULTY_BOSS_MULT` Noob: 0.80 → 0.90. Chimera was dying in 2 turns on Noob with full title stack
- Patronus base HP rebased: 129 → 156 (162 effective with shield). Was scaling from too-low base
- Regular monster mult unchanged at 0.80 for Noob — only bosses got the bump

### End of Run Stats Screen
- `show_end_summary()` expanded — stat snapshot before score: difficulty icon, level, HP, AP, ATK, DEF, gold, titles, skills at final rank
- Players can finally see how beefy they got before the score screen

### Lore Pass
- `LORE.md` updated with full Solforged Steel / Voidforged entries
- Boss loot system designed: Chimera drops Voidforged Scale → purified by divine blood → Solforged Breastplate. Patronus drops Solforged piece → corrupted on contact → Voidforged (1H = shield, 2H = breastplate)
- Grade system: Fractured/Brittle → Worn → Tempered → Refined → Pure/True
- Set bonus compounding: piece count triggers threshold regardless of grade
- Upgrade path tied to Dwarven city questline

### Also Discussed / Designed (Not Yet Built)
- War Cry rework: instant basic attack + damage modifier + lingering ATK buff
- Defence Break rework: instant basic attack + percentage DEF reduction (10/20/30/40/50% by rank, min floor)
- First Aid / potion as free action once per combatant
- Raw Wolf Pelt (drop, armor slot) vs Cured Wolf Pelt (crafter stock, component) naming split
- Crafter reads equipped slots for components + auto-unequip warning
- Bulk potion buying at merchant
- Interlude menu reorder (Bookie → Trainer → Merchant → Crafter) + new player checklist
- Deep menu M shortcut to jump back to main crafter/merchant menu
- Recipe stat display in crafter before purchase
- Armor socketing slots
- Spirit Meter mechanic — teased via Chimera, full implementation reserved for the son's playthrough
- Fallen Warrior Defence Warp future redesign: `new_defence = max(0, player.defence - fallen.atk)` for roguelike scaling

---

## v0.7.10 — Modular Refactor Complete: debug.py Extracted
*June 2026 | main: 2,543 lines*

Final extraction of the v0.7 modular refactor. `debug_menu`, `_debug_skill_editor`, `_debug_ensure_skill_dicts`, `_debug_title_menu`, `_debug_loot_menu`, `_debug_potion_menu`, `monster_select_menu`, and `apply_level_scaling_debug_any` moved to `debug.py`. Main now stands at 2,543 lines — down from 14,601 at v0.6.21. The refactor is complete.

- `debug.py` is explicitly designed to be stripped from production builds
- Debug module uses same stub injection pattern as combat/story/hero
- `apply_level_scaling_debug_any` moved here as it is debug-only functionality

---

## v0.7.09 — Difficulty System
*June 2026 | main: ~3,457 lines*

Full difficulty system: Noob (🛡️), Warrior (⚔️), Champion (👑). Selected at new game, locked for the run. Stored on `warrior.difficulty`.

- `difficulty_select()` added before game start
- `DIFFICULTY_MONSTER_MULT`, `DIFFICULTY_BOSS_MULT`, `DIFFICULTY_SCORE_MULT`, `DIFFICULTY_GOLD_MULT` dicts in main
- `apply_difficulty_scaling()` in monsters.py — applied after regular monster spawn AND after tier 4 boss spawn
- `_apply_boss_difficulty()` in combat.py — applied after Chimera and Patronus instantiation
- `score.py` applies difficulty multiplier to final score, shows in score display
- `leaderboard.py` adds difficulty icon column to entry and display
- Champion: rare loot drops possible (8% chance in `roll_rarity`), merchant can show epic variants (20% chance)
- Boss scaling: Warrior +20%, Champion +30% — normal player at level 5 with full build needed this

---

## v0.7.08 — Merchant Fix, Crafter Display, Javelina Tusk Redesign
*June 2026 | main: ~3,393 lines*

- **Merchant crash fixed** — weapon stat tables now imported directly from `equipment.py` instead of looked up on `main` module. Root cause: modular refactor moved stats to equipment.py but merchant still referenced `main.IMP_TRIDENT_STATS` etc.
- **Equipment.__init__ param fix** — 8 new params added in previous sessions (`flavour`, `atk_bonus`, `max_rage_bonus`, `consume_on_use`, `berserk_turns`, `rot_chance`, `rot_stacks`, `rot_hp_per_stack`) were in the signature but never assigned to `self`. All fixed.
- **Berserk trinket now visible in combat menu** — downstream fix from Equipment param fix; `consume_on_use` was always False so `has_trinket` never triggered
- **Javelina Tusk** — changed from `slot="weapon"` to `slot="accessory"`. No more socketing a tusk into itself. Crafter can sharpen it into Sharpened Tusk (accessory, better bleed + atk_bonus) for 15g
- **Crafter set bonus display** — recipes now show: pieces equipped, active bonus, next threshold with pieces needed
- **Debug title menu** — all 21 titles listed with buff notes, organized by section, duplicate protection (won't double-apply buffs)
- **Trinket of Berserk rework** — weighted rarity table (50% appear chance). Turns read from trinket object instead of hardcoded 2
- **Waterfall death paths** — replaced `sys.exit(0)` with `prompt_play_again()` on both flayed/drowned paths

---

## v0.7.07 — Javelina Tusk Accessory (initial)
*June 2026*

Initial Javelina Tusk slot change and Sharpened Tusk recipe. Equipment param additions (later fixed in v0.7.08 when self-assignments were found missing).

---

## v0.7.06 — story.py Extracted + GAME_WARRIOR Fix
*June 2026 | main: ~3,350 lines*

- `story.py` extracted: `get_name_input`, `intro_story`, `goblin_bookie_payout`, `nob_interlude_scene`, `arena_quarters_interlude`, `simple_trainer_reaction`, `trainer_stat_point_scene`, `ashenveil_prologue`, `intro_story_inner`
- `GAME_WARRIOR` circular reference solved via `_gw_ref = [None]` mutable container in story.py; `_get_gw()` / `_set_gw()` accessors
- `arena_battle` stub injection uses lambda for deferred lookup (was failing because `arena_battle` defined after injection point)
- Both waterfall death paths fixed to call `prompt_play_again()` instead of `sys.exit(0)`

---

## v0.7.05 — combat.py Extracted
*June 2026 | main: ~5,426 lines*

Largest single extraction. combat.py contains the full combat engine:
- Damage calc: `get_damage_bonuses`, `collect_dot_ticks`, DoT system, `fmt_part`, `dot_math_breakdown`
- Potion/rest/loot: `use_potion_menu`, `rest_phase`, `offer_loot`, `REST_EVENTS`  
- Status effects: `apply_turn_stop`, `tick_war_cry`, `deactivate_berserk`, `clear_rot`, fatigue, blindness, defensive blocks
- Death Defier, AP inflation, all special moves (`heal`, `war_cry`, `power_strike`, `defence_break`)
- Core combat: `warrior_attack_roll`, `enemy_attack`, `player_basic_attack`, `battle`, `battle_inner`
- Boss fights: `chimera_fight`, `patronus_fight`, `fallen_warrior_moral_choice`

Stub/callback pattern used for: `spend_points_menu`, `debug_menu`, `show_end_summary`, `prompt_play_again`, `intro_story`, `handle_monster_select_shortcut`, `_real_input`, `has_unspent_points`, `_stone_usable`, `confirm_continue_if_points_left`

---

## v0.7.04 — ui.py Extracted + Duplicate Cleanup
*June 2026 | main: ~11,106 lines*

- `ui.py` extracted: `berserk_meter`, `xp_bar`, CJR charge system, `cjr_bar`, `animate_xp_results`, `refresh_special_state`
- `animate_xp_results` refactored to accept `spend_points_fn=None` callback (avoids circular import to main's `spend_points_menu`)
- Duplicate functions removed from main: `clear_screen`, `continue_text`, `hp_bar`, `show_health`, `space`, `wrap` — all already canonical in `shared.py`

---

## v0.7.03 — equipment.py Extracted
*June 2026 | main: ~11,502 lines*

- `equipment.py` extracted: `apply_dual_wield_modifier`, `equip_item`, `unequip_item`, `inventory_menu`, `RARITY_ORDER`, `roll_rarity`, `_make_weapon_core`, `make_loot`
- `_real_input` stub added to equipment.py (used in weapon core choice menu)

---

## v0.7.02 — 2H → 1H Weapon Swap Bug Fix
*June 2026*

Walking Staff equipped → picking up 1H weapon previously hard-blocked with "Can't equip — unequip first." Now prompts: "Walking Staff is two-handed and occupies both hands. Unequip it and equip Iron Sword instead? (y/n)". Hits `unequip_item` then falls through to normal 1H slot logic.

---

## v0.7.01 — hero.py Extracted (First Extraction)
*June 2026 | main: ~12,568 lines*

- `hero.py` extracted: `Hero`, `Warrior`, `_format_set_bonus_lines`, `_format_dual_wield_lines`, `SKILL_DEFS`, `get_skill_desc`, `skill_visible`, `next_skill_cost`, `show_skill_tree`, `skill_menu`, `compute_adrenaline_bonus`, `check_berserk_trigger`
- Duplicate class definitions removed from main: `Equipment`, `Creator`, `Monster`, `RestartException`, `QuickCombatException`, `GameOverException`
- Version renamed from v0.6.21 → v0.7.01 marking pygame port prep era


---

# ── v0.6 ERA — Prologue, Architecture & Modularisation ──────────────────────

## v0.6.21 — Bug Fix Pass: Dev Shortcut Safety, Equipment Display, Score Flags, Primordial Surge Exploit
*May 2026 | main: ~14,560 lines | monsters.py: ~2,530 lines | crafter.py: ~1,400 lines*

Five HIGH-severity fixes from a pre-push code audit (3 rounds, covered every module). No new features — pure correctness/safety.

- AUDIT METHODOLOGY:
  - Round 1: main file structure, equip/unequip math, refusal/restart paths
  - Round 2: merchant flow, crafter, titles, shared.py class duplication, gold/score paths
  - Round 3: Death Defier / River Spirit conversion, save/load (leaderboard), DoT handling, Chimera/Patronus boss fights
  - Bugs ranked HIGH (fix before push) / MEDIUM (defer with note) / LOW (cosmetic)
  - All 5 HIGH-severity items addressed in v0.6.21; MEDIUMs documented for future passes

- FIX 1 — '!m'/'!monster' DEV SHORTCUT (input override safety):
  - BUG: line 84 global input() override triggered battle(GAME_WARRIOR, monster) on bare 'm' or 'monster' at any of the ~200 input() prompts in the game
  - REPRO: type 'm' at the merchant's "equip now? (y/n)" prompt → debug battle starts mid-purchase, equipment state mid-flux
  - WHY MISSED IN v0.6.19: v0.6.19 added '!' protection to all dev shortcuts in _try_dev_shortcut, but the monster-select path lived in input() itself — a different code path that the v0.6.19 pass didn't touch. Comment at _try_dev_shortcut line ~585-589 acknowledged this and justified leaving it bare ("non-destructive — opens a menu, no state nuke") — but the comment was wrong, it DID call battle() which is very state-affecting
  - FIX: input() now recognizes '!m'/'!monster' (case-insensitive via cleaned = raw.strip().lower()) and emits the existing __MONSTER_SELECT__ sentinel. handle_monster_select_shortcut() at the consumer side resolves it combat-aware
  - SENTINEL > DIRECT-CALL: emitting the sentinel was the architecturally correct choice all along — the override has no idea whether it's mid-combat, and the sentinel-handler path was already combat-aware (continue_text uses in_combat=False; battle_inner uses in_combat=True for enemy swap)
  - CONSUMERS UNCHANGED: handle_monster_select_shortcut at lines 670 (continue_text) and 10461 (battle_inner) already do the right thing with the sentinel — only the producer changed
  - DOCSTRING DRIFT: continue_text, check, and _try_dev_shortcut docstrings all updated to reflect the '!' convention (they still listed bare 'q'/'c'/'m'/'monster' as valid)

- FIX 2 — EQUIPMENT LIST STALE SLOT KEYS (visibility regression since v0.6.16):
  - BUG: 4 display loops iterated ("weapon", "armor", "accessory", "trinket", "finger_1", "finger_2") — the pre-v0.6.16 equipment dict keys. v0.6.16 renamed to (main_hand, off_hand, armor, helm, cape, accessory, trinket, finger_1, finger_2), so the loops silently matched ZERO weapon slots
  - PLAYER-VISIBLE: show_end_summary (win/loss screen — every player every run), show_game_stats (combat HUD gear line — every fight), show_combat_stats (detailed stats screen)
  - DEV-ONLY: debug menu unequip-slot tool (rare, but the same wrong-keys pattern)
  - FIX: all 4 loops now iterate the correct 9 slot keys ("main_hand", "off_hand", "armor", "helm", "cape", "accessory", "trinket", "finger_1", "finger_2"). Labels updated to "Main Hand"/"Off Hand"/"Helm"/"Cape"
  - DEBUG TOOL HARDENING: slot_map = {str(i): s for i, s in enumerate(slots, 1)} generated from the slots list, so future slot additions can't desync the choice→slot map
  - SYNERGY WITH v0.6.20: the v0.6.20 dual-wield breakdown and set-bonus blocks already exposed weapons (via dual-wield) and helm/cape (via set-bonus) from a different angle — fix 2 closes the last gap. Verified both v0.6.20 helpers still render alongside the corrected equipment list

- FIX 3 — BERSERK / DEATH DEFIER SCORE FLAGS RESET PER-FIGHT:
  - BUG: record_fight_score read warrior.berserk_used (+20) and warrior.death_defier_used (+50). Both flags are RUN-WIDE by design:
    * berserk_used: gates the natural <=20% HP re-trigger; only resets when HP recovers above 20%
    * death_defier_used: only resets at full-rest interlude
  - EFFECT: once either fires in fight 1, every subsequent fight that round silently collected the bonus. Berserk especially nasty — if the player stayed below 20% HP across multiple fights (plausible mid-arena), every fight got +20 free
  - DESIGN CONFLICT: the flags have two purposes (gating + scoring) that need different lifetimes. Can't reset berserk_used per-fight (would break the gate); can't track only per-fight (would break the gate). Solution: separate flags
  - FIX: added berserk_used_this_fight / death_defier_used_this_fight
    * Set True alongside the run-wide flags at every trigger site (natural berserk trigger, Trinket of Berserk consumable, Death Defier revival)
    * Reset False at battle_inner start (next to existing bonus_action_used = False)
    * Initialized False on Warrior.__init__ so the first fight and first score read never hit a missing attr
    * score.py reads the per-fight flags with getattr(..., fallback=run_wide_flag) — defensive in case any old save state lacks them
  - RUN-WIDE FLAGS UNCHANGED: berserk_used / death_defier_used keep their original gating semantics — only the score read changed
  - TRIGGER SITE COVERAGE: confirmed all 3 berserk sites (natural HP trigger at ~7918, Trinket of Berserk at ~4586) and the death_defier site in try_death_defier (~4347) set the new flag. The 4576 berserk site (also sets berserk_used = True) is one of the same two trigger paths

- FIX 4 — PRIMORDIAL SURGE STAT RESTORE OVER-CREDIT:
  - BUG: Primordial Surge degrades player stats by 10% with a floor (max(1,...)/max(0,...)) but records the INTENDED loss (pre-floor) for later restore. When a stat hits the floor, the restore over-credits by the difference → permanent stat GAIN from being attacked
  - REPRO (verified empirically): warrior at min_atk=2, hit by 3 Primordial Surges, ends at min_atk=1 (lost 1, floored). primordial_atk_loss records 3. Restore adds 3 → min_atk = 4. Net +2 gain from being damaged. Same pattern dragged max_atk up via the max(min_atk, ...) coupling
  - WHY USUALLY NOT NOTICED: a typical L5 warrior has min_atk ~14, atk_loss ~2 → no flooring. Only low-ATK builds or extreme repeated surges hit the bug
  - FIX: capture the ACTUAL floored delta:
        _old_min = warrior.min_atk
        warrior.min_atk = max(1, warrior.min_atk - atk_loss)
        actual_min_atk_loss = _old_min - warrior.min_atk
        warrior.primordial_atk_loss += actual_min_atk_loss
  - MIN/MAX TRACKED SEPARATELY: min and max ATK floor against different bounds (min floors at 1, max floors at the new min). A single shared tracker couldn't faithfully restore both. Added primordial_max_atk_loss alongside the existing primordial_atk_loss (which now means MIN atk loss specifically). Lazy-init guarded with hasattr to keep backward compat with mid-run saves
  - _restore_primordial_stats UPDATED: reads both trackers, applies them to the right stat, clears both. Docstring notes the asymmetry
  - DISPLAY: the player-facing message now shows the actual loss (`-{actual_max_atk_loss}` etc.) not the intended loss, so when flooring kicks in the message accurately reflects what happened
  - VERIFICATION: smoke test exercises 4 cases (low/typical/extreme-floor/mid) with 2-5 surges each, all net to (0,0,0,0)

- FIX 5 — DEBUG OPTION 11 TYPEERROR CRASH (dev-only):
  - BUG: debug menu "Trigger Death Defier (test)" called try_death_defier(warrior, source="debug"). Both versions of the function take `reason`, not `source`. Raised TypeError, made the debug hook untestable
  - FIX: source="debug" → reason="debug". One word
  - VERIFIED: smoke test calls the corrected path, confirms it revives correctly

- TEST COVERAGE (_smoke_v0_6_21.py, 7 assertion blocks):
  - Fix 1: '!m'/'!monster' emit sentinel; bare 'm'/'monster'/'Marcus' pass through as text (case-insensitive verified)
  - Fix 2a/2b: weapons appear in show_combat_stats and show_end_summary; v0.6.20 dual-wield block still renders alongside
  - Fix 3: per-fight flags reset correctly between fights (run-wide stays True, per-fight goes False, score reads per-fight)
  - Fix 3b: per-fight flags initialized on Warrior creation
  - Fix 4: Primordial degrade+restore nets to zero across low-stat / typical-L5 / extreme-floor cases
  - Fix 5: try_death_defier(reason='debug') works without TypeError

- DEFERRED ITEMS (documented in audit, not fixed in v0.6.21):
  - MEDIUM: off-hand weapon procs don't fire when dual-wielding — get_weapon() returns main-hand only. Needs design decision (one swing blended vs. two swings per turn) before code change
  - MEDIUM: triplicate dead-code class definitions (Equipment, Creator, Monster) in main file shadow the shared.py imports. No live bug (verified: all instances derive from shared versions) but refactor hazard — drift is already visible (turns_survived field present in shared, absent in main)
  - MEDIUM: two divergent try_death_defier definitions (shared 2-param vs. main 3-param). Main version wins; shared is effectively unused. Consolidate later
  - LOW: leaderboard save is non-atomic (write-in-place, no temp+rename). Corrupt-on-interrupt resets the board cleanly (load handles it), but the player loses their history
  - LOW: chinker / death_delver TITLE_BUFFS entries are dead code (buffs applied inline in check_breadth_titles); award_title_with_buff silently ignores min_atk-only buffs (latent gap); merchant variant comment math transposed; sell-back fallback single-slot iteration; player DoT fade messages are third-person ("fades from Umbra" instead of "from your body"); collect_dot_ticks stale docstring (says 2 return values, actual 3)
  - DESIGN FLAG: Chimera passive heal at 10% max HP per turn is unconditional (fires even when blinded/skipping). If player's net DPS is below this, the fight is mathematically unwinnable. Worth a balance check against a realistic L5 warrior's sustained DPS

- BACKWARD COMPATIBILITY:
  - No save-format changes
  - primordial_max_atk_loss is lazy-initialized via hasattr — old warriors mid-fight will not crash on first surge
  - berserk_used_this_fight / death_defier_used_this_fight initialized on Warrior.__init__ AND defended with getattr in score.py — safe against any stale state
  - Display fixes are purely cosmetic — no game logic depends on what the equipment list prints
  - The '!m' change is the most user-visible behaviour change: muscle memory for bare 'm'/'monster' breaks. Documented in patch notes for any returning testers

---

## v0.6.20 — Stats Visibility & Armor Socket UI Scaffolding
*May 2026 | main: ~14,500 lines | monsters.py: ~2,490 lines | crafter.py: ~1,365 lines*

- INTERLUDE STATS PAUSE BUG:
  - arena_quarters_interlude options 9 (Check your status) and 11 (View all game stats) printed and then looped
  - Loop top calls clear_screen() unconditionally — stats vanished before player could read them
  - show_combat_stats / show_all_game_stats themselves were correct; the bug was purely missing pause in the caller
  - Fix: added `_real_input("Press Enter to return to the menu...")` after each stats call
  - Used _real_input (not input) so dev shortcuts can't fire from the pause prompt and skip the clear_screen
  - Pattern matches existing option 14 (Waterlogged Stone) which already had the pause
  - Option 10 (Spend points) and option 12 (Inventory) not touched — spend_points_menu and inventory_menu both have their own internal loop control, so they handle pause natively

- SET BONUS TRACKER (_format_set_bonus_lines):
  - New module-level helper, placed just above the Hero class (line ~6538 in main file)
  - Returns list[str]; empty list when no set pieces equipped → section skipped entirely
  - Reads piece counts via crafter.wolf_set_active_pieces / dire_wolf_set_active_pieces
  - Reads "full set active" via crafter.pack_hunter_active / apex_predator_active
  - Bonus tables mirror apply_wolf_set_bonus and apply_dire_wolf_set_bonus exactly:
    - Wolf-Hide: 2pc +5 HP, 3pc +1 AP, 4pc +2 DEF/ATK + Pack Hunter (+10% basic atk, 50% bleed-on-hit)
    - Dire Wolf: 2pc +8 HP, 3pc +2 AP, 4pc +3 DEF/ATK + Apex Predator (+10% basic atk, 5% lifesteal)
  - Active bonuses shown as bullet list; next-threshold preview shown as parenthetical hint
  - Both sets rendered independently (mixed wolf + dire wolf shows both lines) because piece-shuffling can briefly have items from both equipped
  - Wrapped in try/except ImportError around the crafter import so the helper degrades gracefully if crafter.py is missing (returns [])

- DUAL-WIELD BREAKDOWN (_format_dual_wield_lines):
  - New module-level helper, also placed just above the Hero class
  - Returns list[str]; empty list when not dual-wielding (single weapon, weapon+shield, no weapons)
  - Detection: both main_hand AND off_hand must have slot=="weapon" (slot=="shield" correctly skipped)
  - Math: floor(off_atk / 2) for both atk_min and atk_max — mirrors apply_dual_wield_modifier
  - Display includes title-held vs title-not-held variants:
    - Title held: "Dual Wielder title: +1/+1 ATK passive"
    - Title not held: "(Dual Wielder title unlocks +1/+1 ATK passive)" — acts as discoverability hint
  - If future Dual Wielder skill grants full off-hand damage, this helper needs the same update as apply_dual_wield_modifier

- INTEGRATION POINTS:
  - show_combat_stats: helpers called after equipment-list block, before Death Defier block
  - show_all_game_stats: helpers called between gold line and War Cry block (gear-related, belongs near top stats)
  - Both helpers wrapped: `if lines: print(); for line in lines: print(line)` — silent skip when empty
  - Order: set bonuses before dual-wield (gear → weapon-specific)

- NOTED BUT NOT FIXED:
  - show_combat_stats equipment-list loop iterates ("weapon", "armor", "accessory", "trinket", "finger_1", "finger_2")
  - show_all_game_stats has no equipment list at all
  - Since v0.6.16 the equipment dict uses main_hand/off_hand/helm/cape — none of which are in the old loop
  - Result: weapons, shields, helms, and capes have been invisible in stats since v0.6.16
  - The new set-bonus and dual-wield blocks partly mitigate (you can SEE the wolf cape / sword now via the set/dual-wield blocks)
  - Equipment-list loop should be fixed in a separate pass — left alone here to keep the v0.6.20 patch surgical
  - Same bug pattern appears at lines ~3205 and ~3569 in debug-loot displays (just noted, untouched)

- SMOKE TEST:
  - _smoke_test_v0_6_20.py covers 8 cases: empty equipment, 1/3/4 wolf pieces, 4 dual-wield states, mixed wolf+dire wolf, no-mutation
  - _visual_smoke.py renders both show_combat_stats and show_all_game_stats with realistic equipment for visual review
  - Confirmed: ATK math reads correctly as base(1-5) + main(5-10) + off-half(1-3) + title(+1/+1) = 8-19

- NO MECHANICAL CHANGES:
  - apply_wolf_set_bonus, apply_dire_wolf_set_bonus, apply_dual_wield_modifier untouched
  - Set bonuses still applied at equip time (no live recalc per turn)
  - Dual-wield halving math unchanged (floor(off_atk / 2))
  - Dual Wielder title bonus unchanged (+1/+1 ATK passive, awarded on first dual-wield observed)
  - Pack Hunter / Apex Predator basic-atk multiplier still read live from crafter helpers in warrior_attack_roll
  - This is a pure UI surface — all three fixes just expose existing state that was already correct

- ARMOR SOCKET UI SCAFFOLDING (Phase 2 preview, no mechanics):
  - User asked about armor sockets discussed back in v0.6.16; confirmed they were deferred to "Phase 2" with the foundation already in place but combat hooks never wired up
  - Equipment class already has _SOCKETABLE_SLOTS = {"weapon", "armor"} and _SOCKET_COUNTS_ARMOR table — armor items have been spawning with empty socket lists since v0.6.16, inert because no combat code reads them
  - v0.6.20 decision: add UI surface that says "this is a planned thing" without committing to mechanics
  - FRONT-MENU: Old _socket_loop (weapon picker) renamed to _weapon_socket_loop. New _socket_loop is a "What to socket?" front-menu with 1) Weapon, 2) Armor (💤 coming soon), 0) Back
  - PREVIEW: New _armor_socket_preview shows the player's socketable armor pieces (equipped + bag) with current socket counts and a crafter flavor line. Read-only — no charges, no mutation. Returns to front-menu on Enter
  - HELPER: New _armor_with_sockets_in_inventory(warrior) mirrors _weapons_with_sockets_in_inventory. Currently filters slot=="armor" only (chest piece) — helm/cape excluded from Phase 2 design. Update this filter when expanding Phase 2 slot coverage
  - SOCKET COUNTS UNCHANGED: _SOCKET_COUNTS_ARMOR stays at Normal 1, Uncommon 1, Rare/Epic/Legendary/Mythril 2. Player decided "leave it alone, close enough"

- ARMOR SOCKET PHASE 2 DESIGN NOTES (in crafter.py, ~50 lines):
  - Two planned armor-socket items documented:
    * Javelina Tusk — RETALIATION BLEED on incoming hits, start 2 dmg/tick × 2 turns at 75% socket power, no proc on DoT-to-player (cascade prevention)
    * Soul Amulet — DAMAGE ABSORB + HEAL on incoming hits, start ~20% absorb with half converted to heal, pairs with weapon-side Soul Pendant as lifesteal archetype
  - Open design questions logged for Phase 2:
    * Does Tusk retaliation count as the player attacking (bleed mastery title, score attribution)?
    * Does Soul Amulet heal trigger Pack Hunter / Apex Predator basic-atk multipliers?
    * Damage source attribution in combat log — separate line on application or just bleed ticks?
    * Future resistance system (sacs in armor sockets granting elemental resistance) — explicitly deferred, would need damage-type tags on all DoTs

- IMPLEMENTATION NOTES FOR PHASE 2 (when revisiting):
  - Mirror Phase 1 architecture: SOCKETABLE_INTO_ARMOR set, get_armor_socket_procs(armor) aggregator, socket_nerf_chance / socket_nerf_damage reused as-is
  - Combat hook: armor procs fire from inside apply_defence (or just after — TBD based on the absorb-vs-bleed timing question)
  - Crafter UI: add the armor side of _socket_item_into_X and _show_socket_menu_for_X mirroring the weapon versions; the menu plumbing is mostly UI copy-paste with "armor" swapped for "weapon"
  - Test coverage: armor proc smoke tests should cover the cascade case (Tusk proc on DoT-to-player must NOT chain into another retaliation)

- TEST COVERAGE:
  - _smoke_armor_sockets.py: 7 tests covering front-menu rendering, both branches, empty + populated armor state, no-mutation, source-level design-notes presence, Phase 1 weapon flow not broken
  - _visual_armor_sockets.py: renders both populated and empty armor preview screens for design review
  - All 7 tests pass; visual output reads cleanly

---

## v0.6.15 — Score Bug Fix, Blind Unification, Tier-3 Rebalance & QoL
*May 2026 | main: ~13,286 lines | monsters.py: ~2,490 lines | combat_log.py: ~263 lines*

- SCORE BUG FIX (CRITICAL):
  - combat_log.show_run_score() wrapper was: `_score_show(warrior, outcome); return`
  - Now: `return _score_show(warrior, outcome)`
  - The wrapper had been dropping the integer return value, so callers got None
  - Every `_final_score or 0` collapsed to 0, leaderboard saved every defeat as score=0
  - On-screen score breakdown worked correctly the whole time — bug was ONLY in the leaderboard save path
  - Detection: user noticed two leaderboard entries both showed L3/L5 + score 0
  - Initial suspicion was OUTCOME_MULTIPLIERS — confirmed defeat=1.0, not the cause
  - Traced via grep on `record_run` → `display_at_end_of_run` → `show_run_score` import chain
  - Smoke test verified fix: wrapper now returns int (190 in fake-warrior test)

- BLIND DAMAGE MULTIPLIER UNIFIED:
  - blind_damage_multiplier(hero) is now the single source of truth:
    - blind_turns >= 3 → 0.0  (skip turn — handled in turn loop, defensive value here)
    - blind_turns == 2 → 0.5  (50% damage)
    - blind_turns <= 1 → 1.0  (full damage)
  - power_strike: was using inline `0.5 if turns >= 2 else 0.75` table — now calls helper
  - player_basic_attack: was completely ignoring blind_turns — now calls helper with inline message
  - User-reported: blinded by goblin dust, skipped turn, then basic attack landed for 7 (max roll) on a 2-6 ATK + walking stick build

- TIER 3 + FALLEN STAT REBALANCE (monsters.py):
  - Goblin Warrior:  ATK 7-11 → 6-10, DEF 6 → 5
  - Drowned One:     ATK 7-10 → 6-9,  DEF 5 → 4
  - Hydra Hatchling: DEF 5 → 4 (ATK unchanged at 5-8)
  - Flayed One:      DEF 4 → 3 (ATK unchanged at 6-8)
  - Fallen Warrior:  ATK 6-10 → 7-11, DEF 5 → 6, HP 60 → 65
  - Hardened scaling unchanged (+1 DEF, +2 ATK per level via apply_level_scaling)
  - Fallen now leads tier-3 in every base stat category
  - Hardened Goblin Warrior at DEF 6 ties Fallen — acceptable since Goblin lacks Fallen's Defence Warp mechanic and Weapon Core drop

- INTERLUDE POTION ACCESS:
  - arena_quarters_interlude (round 4-5 day-rest) had no Use-a-Potion option
  - Player could buy progression potions (skill_point, stat_point, skill_rank_up) but had no way to drink them — combat refunded them correctly, but interlude had no path either
  - NEW: Option 15 "Use a potion" added to interlude hub menu (line ~2425)
  - Calls use_potion_menu(warrior, in_combat=False)
  - All 17 potion handlers audited for out-of-combat correctness — no other gaps found
  - Frostpine Tonic, Cure-All, antidote, burn_cream all correctly handle "no effect to clear" cases

- DEBUG MENU NUMBERING FIX:
  - Print order was: 1, 2, ..., 17, 20, 18, 19 (Title Grant printed before Exit Run/Exit Debug)
  - Renumbered: 17 = Debug Potion Menu, 18 = Title Grant Menu, 19 = Exit Current Run, 20 = Exit Debug Menu
  - Dispatch updated to match new numbers

- "FROSTPINE TONIC BUG" RESOLVED AS NOT-A-BUG:
  - v0.6.14 flagged Frostpine and Cure-All as not clearing acid_defence_loss
  - User playtest revealed: each new acid stack reapplies its own erosion fresh
  - "Tonic didn't work" was actually "got re-acided post-tonic, erosion rebuilt from new hit"
  - Behavior is correct as-is; removed from deferred-bugs list

- FILES MODIFIED:
  - Journey_To_Winter_Haven_v_06_15.py (renamed from v_06_14.py)
  - monsters.py (5 monster stat blocks updated)
  - combat_log.py (one-line return fix in show_run_score wrapper)

---

## v0.6.14 — Combat Fatigue, Hardened Nerfs & Play-Again Prompt
*May 2026 | main: ~13,265 lines | monsters.py: ~2,490 lines*

- COMBAT FATIGUE — new focus-streak save mechanic to end stalemates:
  - Triggers after turn 10 for regular fights, turn 15 for Chimera/Patronus
  - Both player and enemy roll independent d20s at start of their respective turns
  - Save DC escalates by streak tier: tier 0 = DC 10, tier 1 = DC 15, tier 2 = DC 20
  - Pass → advance one tier (tier 2 passing wraps back to 0)
  - Fail → lose 1 DEF if roll ≤13, lose 2 DEF if roll ≥14, tier resets to 0
  - State stored as `entity.fatigue_def_loss` (cumulative, fight-only) and `entity.fatigue_save_tier`
  - Cleared on fight end via `reset_after_battle` / `reset_between_rounds`

- NEW HELPERS:
  - `init_fatigue(entity)` — lazy-initialises fatigue state on warrior or monster
  - `fatigue_threshold_for(enemy)` — returns 15 for Chimera/Patronus, 10 otherwise
  - `roll_fatigue_save(entity, turn_count, enemy, is_player)` — core mechanic
  - All three placed just above `clear_all_status_effects()` in the main file

- APPLY_DEFENCE INTEGRATION:
  - `effective_def = max(0, self.defence - acid_loss - fatigue_loss)`
  - Fatigue stacks independently with acid_defence_loss
  - Negative-DEF bonus damage penalty (-10% per point below 0) now factors fatigue too

- ACID TICK INTEGRATION:
  - `effective_def` for tick scaling now includes fatigue_loss
  - Acid ticks see the same fully-drained DEF the player feels in combat

- TURN-LOOP HOOKS:
  - Player save fires at start of `if not player_turn_started:` block (line ~9305)
  - Monster save fires at start of `else:` enemy turn block (line ~9952)
  - Both gated by their respective thresholds

- NARRATION (silent rolls — no dice numbers shown):
  - Pass tier 0 → silent (would spam otherwise)
  - Pass tier 1 → 🧘 "Your focus holds — you steady your stance."
  - Pass tier 2 → 🧘 "Through the haze of exhaustion, you find a second wind!"
  - Fail -1 → 💨 "Fatigue creeps in — your guard wavers. (-1 DEF)"
  - Fail -2 → 💨 "The long fight catches up with you — your stance breaks! (-2 DEF)"
  - Monster fatigue narrated with enemy.display_name and parallel phrasing

- MATH VALIDATION (10k trial simulation):
  - 5 turns in fatigue: avg DEF lost ~3 (min 0, max 5)
  - 10 turns in fatigue: avg DEF lost ~6 (min 2, max 10)
  - Pass rates match design: 55% / 30% / 5%

- HARDENED HYDRA + GOBLIN WARRIOR — AP cap at 3:
  - Override added inside `apply_level_scaling` for name == "Hydra Hatchling" or "Goblin Warrior" at level == 2
  - Higher levels still scale via HP threshold formula (lvl 3: AP 4-5, lvl 4: AP 5, etc.)
  - WHY: Hardened Hydra acid spit at AP 4 could chain 4 times in a fight — even mid-fight Frostpine Tonic cleanse left 30+ acid tick damage potential

- HARDENED BLEED — Goblin Warrior savage_slash:
  - dmg_min / dmg_max reduced from 4-6 → 3-5 (now matches standard bracket)
  - Duration unchanged at 4 turns (vs 2 standard) — hardened still distinguished by duration

- HARDENED ACID — Hydra Hatchling acid spit:
  - Stack now tagged `"hardened": True` at apply time (only on hardened non-chimera)
  - Tick handler rolls 2-4 if hardened-flagged, otherwise standard 3-5
  - Chimera ignores the flag (it has its own x2 multiplier path)

- BUG NOTED (NOT fixed this version) — Frostpine Tonic + Cure-All:
  - Both potions clear `acid_stacks` but NEVER clear `acid_defence_loss`
  - Sizzling + tick damage stops, but effective DEF stays reduced (up to -3) for rest of fight
  - Identified during a hardened Hydra playtest — logged for future fix
  - Deferred so we could feel-test fatigue + AP nerf in isolation first

- DEMO PLAY-AGAIN PROMPT:
  - New `prompt_play_again()` helper just above `main_menu()`
  - Replaces `input("\\nPress Enter to close the demo...")` at all 5 endpoints
  - y/yes → `os.execv(sys.executable, [sys.executable] + sys.argv)` → fresh process
  - n/no → "Until next time, warrior. ⚔️" → `sys.exit(0)`
  - Loops on invalid input
  - Endpoints: Chimera victory, Chimera defeat, Patronus victory, Patronus defeat, arena death
  - WHY: Re-exec sidesteps the deeply-nested control flow issue (endings are inside battle_inner/chimera_battle/patronus_battle — unwinding would require threading a custom exception or "restart requested" flag through 4 layers of returns)

- DEFENSIVE FATIGUE CLEANUP BEFORE LOOT:
  - 4 loot-equip points now explicitly zero out fatigue_def_loss and fatigue_save_tier before offering loot:
    - Regular monster kill (player-turn block, ~line 9904)
    - DoT-kill block (~line 10021)
    - Chimera scale equip (~line 8506)
    - Patronus breastplate equip (~line 8931)
  - WHY: Mirrors existing defence_warp fix pattern. Equipment is additive on base DEF, and reset_between_rounds clears fatigue afterward, so this isn't a live bug — but if Chimera/Patronus victories ever continue into another fight in the future, this prevents silent DEF corruption.

- FILES MODIFIED:
  - Journey_To_Winter_Haven_v_06_14.py (renamed from v_06_13.py)
  - monsters.py (apply_level_scaling override, savage_slash bracket, acid spit hardened tag)
  - score.py (S+ rank threshold + description)

- NEW RANK — S+ "Demigod Champion" at score 6,500:
  - Added to RANK_THRESHOLDS top of list: ("S+", 6500)
  - Added to RANK_DESCRIPTIONS: "Demigod Champion. The Beast Gods themselves take notice."
  - Sits at ~70% of theoretical max (~9,600 on a perfect Chimera path) — must trigger most bonus systems to hit
  - _rank_for_score() walks list top-to-bottom and returns first match; S+ now catches scores ≥6,500 before falling through to S
  - Rank box display in show_run_score() adapts to 2-char ranks via existing dynamic padding (no change needed)
  - Verified rendering: ║   RANK:  S+                ║ (fits cleanly in 30-char box)

- FUTURE RANK LADDER (sketched, NOT implemented):
  - SS    "god champion"        — lowercase g, peer with the greek-pantheon-style Beast Gods
  - SS+   "Elder god champion"  — beyond pantheon-level
  - SSS   "God Champion"        — uppercase G, Holy Trinity tier (Nathan's intentional distinction)
  - SSS+  TBD — only nameable when someone actually achieves it
  - Sketched in a score.py comment for future expansion. Awaiting higher score ceilings.

---

## v0.6.13 — Progression Potions
*May 2026*

- THREE NEW PROGRESSION POTIONS — all out-of-combat only:
  - `skill_rank_up` — picks one learned skill (rank ≥ 1, not maxed) and advances it by 1 rank
  - `stat_point` — grants +2 stat points, immediately opens inline assignment menu
  - `skill_point` — grants +2 skill points, immediately opens show_skill_tree() to spend them
  - All three refund themselves if used during combat (with `bonus_action_used` cleared if applicable)

- SKILL RANK-UP POTION:
  - Builds list of learned skills (`hero.skill_ranks[key] >= 1` and `rank < max_rank`)
  - Refunds and bails if list is empty
  - Player picks from numbered list with "Cancel" option (refunds)
  - On confirm: `hero.skill_ranks[chosen_key] += 1`, adds to `hero.skills`, clears `hero.skill_progress[chosen_key]`
  - Calls `check_jack_of_all_trades(hero)` if available (defensive guard for cross-skill achievements)

- STAT POINT POTION:
  - `hero.stat_points += 2`
  - Inline while loop: 1) +5 Max HP, 2) +1 ATK, 3) +1 DEF, 4) +1 Max AP, 5) Save remaining
  - HP option also bumps current HP and recalculates `max_overheal`
  - AP option also bumps current AP
  - No per-level cap — player can dump both into one stat

- SKILL POINT POTION:
  - `hero.skill_points += 2`
  - Immediately calls `show_skill_tree(hero)` if available (uses globals() guard for safety)
  - Falls through to a simple "N skill points banked" message if tree isn't loaded

- USE_POTION_MENU SIGNATURE CHANGE:
  - `use_potion_menu(hero)` → `use_potion_menu(hero, in_combat=False)`
  - Combat callers pass `in_combat=True`
  - The three new potions inspect this flag and refund + bail if True
  - Non-combat callers can omit (defaults to False)

- DEFAULT POTIONS DICT UPDATED:
  - `frostpine_tonic: 0` (existing, gifted in prologue)
  - `skill_rank_up: 0` (new)
  - `stat_point: 0` (new)
  - `skill_point: 0` (new)

- FILES MODIFIED:
  - Journey_To_Winter_Haven_v_06_13.py — three new potion handlers, signature change, default dict update

---

> **DEVLOG GAP NOTE:** Entries for v0.6.06, v0.6.08, v0.6.11, and v0.6.12 are missing from the dev log
> — these are documented in CHANGELOG.md but never got the bullet-format treatment here. Backfill on a
> future cleanup pass if desired; CHANGELOG.md is the authoritative high-level history.

---

## v0.6.10 — Death Defier Rebalance, Death's Apprentice Title & Underworld Dialogue
*May 2026 | main: ~12,415 lines | titles.py: ~340 lines | score.py: updated*

- DEATH DEFIER — AP cost curve rebalanced:
  - Old curve: rank 1-2 cost 3 AP, rank 3-4 cost 4 AP, rank 5 cost 5 AP
  - New curve: rank 1-2 cost 1 AP, rank 3 costs 2 AP, rank 4 costs 3 AP, rank 5 costs 4 AP
  - Rationale: old curve was punitive enough that players saved the skill for emergencies rather than using it actively in combat
  - Combined with the new Death's Apprentice rebound damage, the lower cost makes Death Defier feel like a real combat decision point rather than a panic button

- RIVER SPIRIT — discount changed from flat-0 to per-rank:
  - Old behavior: River Spirit path = 0 AP regardless of rank (gate inside an if/else, river bypassed rank scaling entirely)
  - New behavior: River Spirit applies -1 AP discount at every rank (additive, not override)
  - New river costs: rank 1-2 = 0 AP, rank 3 = 1 AP, rank 4 = 2 AP, rank 5 = 3 AP
  - Rationale: flat-0 made River Spirit functionally identical at every rank, so the path's reward stopped scaling with player investment
  - Discount structure preserves river identity (cheap casts, free at low ranks) while letting SP investment matter

- NEW HELPER — _dd_ap_cost(hero):
  - Single source of truth for Death Defier AP cost calculation
  - Returns base cost from rank table (1/1/2/3/4), then subtracts 1 for River Spirit, subtracts 1 for Death's Apprentice mastery
  - Floor rule: max(0, cost) if death_defier_river, else max(1, cost) — non-river players always pay at least 1 AP
  - Both `activate_death_defier()` and `skill_menu()` now call this helper
  - Previously: same cost-calculation logic existed in both functions, a maintenance trap where edits to one could drift from the other

- DEATH CHALLENGER → DEATH'S APPRENTICE rename:
  - Internal key: `death_challenger` → `death_apprentice`
  - Display name: "Death Challenger" → "Death's Apprentice"
  - Files touched: `titles.py` (TITLE_DISPLAY, MASTERY_MAP, MASTERY_NAMES, MASTERY_DESC, comments, docstrings), `score.py` (TITLE_SCORE_VALUES), main file (`_dd_ap_cost` helper, rebound block, docstrings, comments)
  - Save-file compatibility: hard rename — existing saves with `death_challenger` in `hero.titles` will no longer recognize the title. Acceptable given playtest-stage development.
  - Old `Major_Versions/` and `Old .6 builds/` files left unchanged (frozen archive snapshots)

- DEATH'S APPRENTICE — psychic rebound damage:
  - Triggers inside `try_death_defier()` after the survival HP message
  - Guarded by `enemy is not None and "death_apprentice" in getattr(hero, "titles", set())`
  - Damage: `max(1, int(hero.max_hp * 0.20))`
  - Ignores defence — applied directly to `enemy.hp` (not through `apply_defence()`)
  - Tagged thematically as psychic damage in the mechanical readout
  - Does NOT interact with `psychic_exposed` bonus — the rebound is death acting through the apprentice, not a player attack, so existing psychic-vulnerability mechanics are sidestepped
  - Skipped if enemy.hp already <= 0 (no damage logged against an already-dead target)

- UNDERWORLD DIALOGUE on rebound:
  - Five variants stored as tuples of (setup, voice, enemy_reaction)
  - `random.choice()` picks one per trigger for variety across multiple Death Defier uses in a run
  - Tone: ancient, bureaucratic, indifferent — death as a bookkeeper
  - Sample voice lines: "This one is not yours to take." / "The accounting is incomplete." / "I would see what you become." / "Mark this one. The ledger is not yet closed." / "Not yet. I am still watching."
  - Enemy reaction lines render psychic damage as flavor: "a name has just been written down" / "something in their mind tears" / "the voice has touched something in them that was never meant to be touched"
  - Caps formatting (PRESENT, KNOWN, LOOKED) used for weight rather than volume — suggesting italics in a terminal context

- try_death_defier() signature extended:
  - New optional parameter: `enemy=None`
  - Three call sites updated to pass enemy: special-move death (line ~7103), basic-attack death (line ~7140), DoT death (line ~8910)
  - DoT case included intentionally — DoT was inflicted by an enemy, so the rebound still has a target
  - Debug invocation at line 2526 left without enemy arg (intentional — debug tests the survival logic in isolation)

- DOCSTRING CORRECTIONS:
  - `activate_death_defier()` docstring was stale — claimed AP costs of 1/2/0 (rank 1-2/3-4/5), but the code was actually 3/4/5 with -1 mastery discount
  - Updated to reflect the new 1/1/2/3/4 curve with full discount tables for all four player paths (Normal / Normal+DA / River / River+DA)
  - `MASTERY_DESC["death_apprentice"]` updated to describe both the AP discount AND the psychic rebound

- v0.6.10 IS A MINOR VERSION BUMP because no new player-facing systems were added — this is a balance + lore polish pass on existing Death Defier mechanics. Crafting (the next major feature) will likely push to v0.7.x.

---

## v0.6.09 — Merchant Shop, Title Polish, River Spirit Fix & Score Display
*May 2026 | main: ~12,150 lines | titles.py: ~340 lines | score.py: updated*

- NEW TITLE: True Jack of All Trades — breadth capstone:
  - Awarded when `all(hero.skill_ranks.get(s, 0) >= 2 for s in ["power_strike", "heal", "war_cry", "defence_break", "death_defier"])`
  - Added to `TITLE_DISPLAY` and `TITLE_BUFFS` in titles.py
  - Buffs: `{"max_hp": 5, "max_atk": 1, "min_atk": 1, "defence": 2, "max_ap": 1, "perm_special": 1, "berserk_bonus": 1}`
  - `check_true_jack_of_all_trades(hero)` function added between `check_breadth_titles` and `check_skill_mastery`
  - Idempotent — guards on `"true_jack_of_all_trades" in hero.titles` at top
  - Awarded via `award_title_with_buff()` for consistent buff display
  - Imported into main.py from titles
  - Called from `show_skill_tree()` after upgrade (alongside existing checks) and from `nob_interlude()` after rank-up

- TITLES.PY — `award_title_with_buff()` extended:
  - Previously handled `max_hp`, `defence`, `max_atk`/`min_atk`, `max_ap`
  - Added: `perm_special` (adrenaline) and `berserk_bonus`
  - Uses `getattr(hero, "perm_special", 0)` / `getattr(hero, "berserk_bonus", 0)` defaults to be safe on hero objects without those attributes set
  - Buff lines added: "+N Adrenaline" and "+N Berserk"

- ENDGAME TITLE BUFFS — Guardian and Dark Champion:
  - `TITLE_BUFFS["guardian"]`: `{"max_hp": 2, "defence": 2}` → `{"max_hp": 10, "defence": 4, "max_atk": 1, "min_atk": 1, "max_ap": 1}`
  - `TITLE_BUFFS["dark_champion"]`: `{"max_atk": 2, "min_atk": 2, "max_ap": 2}` → `{"max_hp": 5, "defence": 1, "max_atk": 4, "min_atk": 4, "max_ap": 4}`
  - Award sites unchanged — both still flow through `award_title_with_buff()` at the boss-victory scenes (main.py lines ~7895 and ~8267)

- REMOVED: divine_blessing and beast_gods_blessing:
  - Stripped from `TITLE_DISPLAY` (titles.py)
  - Stripped from `TITLE_BUFFS` (titles.py)
  - Stripped from `TITLE_SCORE_VALUES` (score.py)
  - Tier-3 comment header in `TITLE_SCORE_VALUES`: "hereditary blessings" → "breadth capstone"
  - Both were never referenced in any award call site — pure dead entries
  - Historical changelog entry in `_PATCH_NOTES` (v0.6.08 block) left untouched as historical record

- RIVER SPIRIT → DEATH DEFIER NAME/RANK FIX:
  - Bug 1: Name display checked `getattr(hero, "death_defier_river", False)` directly — flag stayed True after rank-up to preserve 0 AP cost, so name never updated
  - Bug 2: Survive-HP rank lookup pattern was `hero.skill_ranks.get("death_defier", 0) if not getattr(hero, "death_defier_river", False) else 1` — forced rank=1 forever for river-blessed heroes, making rank-up survive-HP changes invisible
  - Two helpers added in main.py just above `activate_death_defier`:
    - `_dd_display_as_river(hero)`: returns True only when `death_defier_river` AND `skill_ranks.get("death_defier", 0) == 0`
    - `_dd_effective_rank(hero)`: returns 1 for rank-0 starter blessing, actual rank once invested
  - Display sites updated (5 total): `apply_death_defier_save()` (~line 3561), `activate_death_defier()` (~3795), `Hero.show_combat_panel()` (~5689), `Hero.show_status()` (~5810), `skill_menu` Death Defier branch (~6395)
  - Activation flavour branch: was gated on `death_defier_river` (always-True) — now gated on `_dd_display_as_river(hero)`, so post-rank-up activation correctly falls through to good/evil/neutral path-aware flavour
  - PRESERVED: 0 AP cost (line ~3795) and -1 SP discount (line ~6225) still check `death_defier_river` directly — those persist past rank-up by design
  - Rank-up message in `show_skill_tree` ("The River Spirit's blessing evolves into Death Defier rank 1.") was already correct — left unchanged

- NOB INTERLUDE — TITLE CHECK FIX:
  - `nob_interlude()` mutated `warrior.skill_ranks[key]` directly without firing any title checks
  - Affected all five mastery titles: Brawl Master, Combat Medic, Charismatic Speaker, Armor Piercer, Death Challenger
  - Fix: added `check_skill_mastery(warrior, key)` and `check_true_jack_of_all_trades(warrior)` calls after the rank-up announcement
  - `check_jack_of_all_trades` and `check_breadth_titles` not called — Nob's eligibility filter requires existing rank > 0, so those rank-1 breadth checks would be no-ops; flagged in comment for future-proofing if Nob's rules ever change to teach new skills

- XP CURVE — LEVEL 1 → 2 RAISED:
  - `Warrior.__init__`: `self.xp_to_lvl = 10` → `self.xp_to_lvl = 15`
  - 1.75 scaling unchanged — new curve: 15, 26, 45, 78
  - Cumulative XP to hit level 5: 106 → 164 (+55%)
  - level_up() logic unchanged — only the starting bucket increased

- WALKING STAFF — atk_max LOWERED:
  - `walking_staff = Equipment(...atk_max=2...)` → `atk_max=1`
  - New range: 0 / 1 ATK, +1 DEF — was 0 / 2, +1 DEF
  - Rusted Sword (poor: 1-2 ATK, +rot proc) is now an unambiguous upgrade

- OVERSEER DIALOGUE — TEMPTATION REWRITE:
  - Removed: `"What you are feeling is sentiment. Sentiment is a luxury the arena does not permit."` (line ~7466)
  - Replaced with single narrative paragraph: `"Their voice settles into your bones, smooth and unhurried. Every word coaxes you toward agreement, as if compliance were the only natural answer."`
  - Surrounding choice prompt and good/evil branches unchanged
  - Iteration: drafted three versions (long Overseer-voiced, short narrative, longer hybrid) — short narrative chosen for tone and pacing

- SCORE DISPLAY — TOTAL DAMAGE PROMINENCE (score.py):
  - Combat Performance section: previously `_row(f"Damage Dealt ({raw_dmg_dealt})", f"+{dmg_score}{cap_dmg}")` — raw totals buried in parenthetical labels
  - New layout: two leading rows showing raw totals up front, divider line (`'·' * (width - 4)`), then weighted score contribution rows labeled with the weight multiplier (`Damage Dealt score (×0.5)`)
  - All other sections (Resources, Mastery, Luck, Subtotal, multiplier, Final Score, Rank) unchanged
  - Cap detection logic (`cap_dmg`, `cap_blk`) still applied to score-contribution rows, not raw rows

- FILE STRUCTURE:
  - `Journey_To_Winter_Haven_v_06_08.py` → `Old .6 builds/`
  - New file: `Journey_To_Winter_Haven_v_06_09.py`
  - `titles.py` updated (new title, removed blessings, extended `award_title_with_buff`, buffed Guardian/Dark Champion)
  - `score.py` updated (removed blessings, added True Jack to TITLE_SCORE_VALUES, score display rework)
  - `combat_log.py`, `monsters.py`, `gold.py`, `shared.py` unchanged

### Merchant Shop (added late in v0.6.09)

- NEW MODULE: `merchant.py` (~600 lines) — full implementation of the round 4-5 interlude shop:
  - Module-level config: `EQUIPMENT_RARITY_PRICES`, `POTION_PRICES`, `POTION_STOCK_COUNT`, `SELL_BACK_RATE`, `MERCHANT_VARIANT_CHANCE`
  - `MERCHANT_ARMORS` — list of (name, defence, max_hp, price) tuples for the 4 new fixed-tier basics
  - `MERCHANT_TRINKETS` — list of (name, defence, max_hp, atk_min, atk_max, max_ap_bonus, price) tuples for the 4 new fixed-stat basics
  - `CRAFTING_COMPONENT_NAMES` — set blocking sell-back of components (placeholder hint pointing at future crafter)
  - `NO_RESALE_NAMES` — set blocking boss drops, prologue Walking Staff, Frostpine Tonic from sale
  - `_find_main_module()` helper — robust main.py discovery via `__main__` then `sys.modules` scan; tolerates non-`__main__` import paths for testing
  - `_FACTORIES_CACHE` — lazy-built factory registry, scoped to first scene call
  - `_make_fixed_armor_factory()` / `_make_fixed_trinket_factory()` — closure builders, isolate Equipment construction from data tuples
  - `_build_factories()` — produces slot → list of (name, factory) registry; uses main's existing STATS dicts for weapon factories (no refactor of `make_loot`'s lambdas — parallel registry by design)
  - `_roll_weapon_variants()` — returns a list of rarities for a single weapon type. Normal always included; uncommon and rare are independent yes/no rolls per `MERCHANT_VARIANT_CHANCE`
  - `generate_merchant_stock()` — public entry; returns dict shape: `{"weapon_groups": [{"type_name", "variants": [...], "expanded"}], "armors": [{"item", "price", "sold"}], "trinkets": [...], "potions": {key: {"price", "stock"}}}`. Per-item `sold` flags live in the data structure rather than a parallel array
  - `merchant_scene(warrior)` — top-level loop; clears screen, generates stock, runs `_show_main_menu()` → parse input → dispatch loop. Handles "0" (leave), "S/s" (sell menu), and parsed (number, suffix) tuples for buy/toggle actions
  - `_show_main_menu()` — renders weapons (with parent rows + indented variants when expanded), armors, trinkets, potions. Returns `{code: (action_type, action_key)}` dict. Action types: `toggle_weapon`, `buy_weapon_variant`, `buy_armor`, `buy_trinket`, `buy_potion`. Codes are strings ("1", "1a", etc.) for uniform lookup
  - `_parse_menu_choice(raw)` — splits input into (number, suffix); accepts plain digits, digits+single-letter, returns None for everything else. Case-insensitive on suffix
  - `_buy_variant(warrior, variant_dict)` — unified buy handler for weapon variants, armors, and trinkets (all share `{"item", "price", "sold"}` shape). Confirm screen with `full_detail()`, gold deduction, inventory append, in-place `sold = True` flag flip
  - `_buy_potion()` — no confirm screen (potions are cheap and fast), stock decrement, gold deduction, `warrior.potions` increment
  - `_sell_back_menu()` — separate UI loop; lists unequipped non-blocked items with sell prices, components flagged "(crafting — see crafter)" and refused
  - `_sell_price()` — half of EQUIPMENT_RARITY_PRICES based on item.rarity, 1g floor
  - `_label_for_catalog()` — strips multi-line short_label() output for single-row display

- MENU UX — EXPANDABLE WEAPON VARIANTS:
  - Multi-variant weapons (2+ rarity tiers) render as a parent line with `[+]` (collapsed) or `[-]` (expanded) indicator and `(N of N variants)` hint (or `── ALL SOLD ──` if every variant is gone)
  - Single-variant weapons (normal only) render flat with full short_label and price, no expand step — clicking the parent number goes straight to `_buy_variant()`
  - Variant rows display indented (6-space prefix) with sub-letter codes: `1a`, `1b`, `1c`. Codes generated via `chr(ord('a') + var_idx)` so they match the parent number's position
  - Expand state lives on the weapon group dict (`group["expanded"]`); toggling is a one-line state flip, menu re-renders next loop iteration
  - Single visit means expand state doesn't need to persist across visits — fresh stock each merchant_scene call resets all expanded flags to False
  - Action map registers BOTH the parent code (e.g. "1") AND each variant code (e.g. "1a", "1b") when expanded, so a player can click the parent again to collapse OR click a sub-letter to buy without un-expanding first

- WEAPON VARIANT ROLLS (`merchant.MERCHANT_VARIANT_CHANCE`):
  - `{"uncommon": 0.50, "rare": 0.25}` — guaranteed normal listing per weapon type, independent yes/no rolls for higher tiers
  - POOR removed entirely from merchant pool
  - For each of 3 weapon types drawn per visit, the same weapon can appear at 1-3 rarity tiers
  - Possible outcomes per weapon type:
    - normal only:                  37.5% target
    - normal + uncommon:             37.5% target
    - normal + rare:                 12.5% target
    - normal + uncommon + rare:      12.5% target
  - Total weapon listings per visit:
    - Min 3 (every type rolls no/no)
    - Max 9 (every type rolls yes/yes)
    - Avg 5.25 (3 + 1.5 + 0.75)
  - 1000-roll empirical distribution: 35.3% normal-only, 39.3% normal+uncommon, 13.0% normal+rare, 12.4% all three (within target tolerance)
  - 100-visit empirical avg weapons/visit: 5.51 (target 5.25); observed range 3-8

- WEAPON POOL:
  - 5 items: Rusted Sword, Imp Trident, Goblin Dagger, Goblin Shortbow, Goblin War Blade
  - Javelina Tusk REMOVED — reclassified as crafting component
  - `random.sample(pool, k=3)` — guaranteed 3 distinct weapons per visit (no duplicates)

- NEW MERCHANT-ONLY ARMORS (`MERCHANT_ARMORS`):
  - All 4 are DEF-only with `max_hp=0` — crafted armors will provide HP
  - Copper Scale Vest: defence=1, 15g
  - Bronze Hauberk: defence=2, 30g
  - Iron Cuirass: defence=3, 50g
  - Frost-iron Cuirass: defence=4, 80g (rarity flagged "rare" for visual prestige despite no rolling)
  - Factory closures use Equipment with `rarity="normal"` (or "rare" for Frost-iron) and zero out non-relevant fields
  - `random.sample(pool, k=2)` — 2 distinct armors per visit

- NEW MERCHANT-ONLY TRINKETS (`MERCHANT_TRINKETS`):
  - All 4 are single-stat, no rarity variants
  - Stoneheart Pendant: max_hp=10, 25g
  - Tiger Fang: atk_min=2, atk_max=2, 30g
  - Stoneskin: defence=2, 25g (matches Bronze Hauberk DEF for slot-cost trade-off)
  - Spirit Crystal: max_ap_bonus=2, 30g (uses existing Equipment.max_ap_bonus field, applied via existing equip_item path)
  - `random.sample(pool, k=2)` — 2 distinct trinkets per visit
  - Drop trinkets (Charged Jagged Rock, Waterlogged Stone) untouched — keep rarity rolls and complex effects via `make_loot`

- NEW POTIONS (in main.py):
  - `cure_all` and `elixir` keys added to `Warrior.__init__`'s default potion dict
  - `potion_labels` display dict updated (display name "Cure-All Tonic", "Elixir")
  - `use_potion_menu()` extended with two new branches:
    - `cure_all`: clears `poison_active`/`poison_amount`/`poison_turns`/`poison_skip_first_tick`; clears `fire_stacks`/`burns`; clears `acid_stacks` list; clears `paralyzed` and `turn_stop`/`turn_stop_reason` IFF `turn_stop_reason == "paralyzed"` (preserves psychic-source stops); clears `blind_turns`/`blind_long`. Tracks list of cleared statuses for output line.
    - `elixir`: prints lead-in line, calls `heal_percent(hero, 0.50)` (which prints its own "+N HP" line), then `ap_percent(hero, 0.50)` returning recovered amount, then prints "+N AP" and current HP/AP totals
  - Both potions get `is_bonus` tracking and return value semantics matching antidote/burn_cream pattern
  - Debug potion menu (`_debug_potion_menu`): items 13 ("Cure-All Tonic") and 14 ("Elixir") added to POTION_LIST; "Add ALL potions x3" hotkey moved from 13 to 15

- ARENA_QUARTERS_INTERLUDE WIRED IN (main.py):
  - Menu line "5) Talk to merchant (wip)" → "5) Talk to merchant"
  - Handler: was 7 lines of placeholder dialogue; now 4 lines: clear, conditional `merchant_scene(warrior)` if not yet talked, second-visit "settled up" message, space(2)
  - `from merchant import merchant_scene` — local import inside the elif block (not at module top) to mirror the pattern shared.py and gold.py use; avoids circular-import risks
  - `merchant_stock` (local in interlude) holds the stock dict across choice iterations — `merchant_stock = merchant_scene(warrior, stock=merchant_stock)` rolls fresh on first call (stock=None) and reuses on subsequent calls. Sold items stay sold, potion counts persist. Re-roll exploit prevented, natural "leave and come back" workflow supported.

- SELL-BACK IMPLEMENTATION:
  - `_sell_back_menu(warrior)` — invoked from main menu choice "S" (case-insensitive)
  - Filter pipeline: walk `warrior.inventory`, exclude items present in any `warrior.equipment[slot]`, exclude items in `NO_RESALE_NAMES`
  - Components in the filtered list are still SHOWN (for player awareness) but flagged uncolored "(crafting — see crafter)" instead of price; selecting them shows the refusal flavor and loops
  - Confirmed sale flow: prompt with item label and price, confirm y/n, on yes: `warrior.gold += price` (NOT `total_gold_earned` — sell-back is repurposed wealth, not new earnings), `warrior.inventory.remove(item)`
  - Loop continues until player picks 0 or empty input — "Press Enter to go back" if no candidates

- ARMOR/ACCESSORY RECLASSIFICATION (no code change to drop tables):
  - Wolf Pelt, Dire Wolf Pelt — were equippable armor in v0.6.x, now treated as crafting components by the merchant logic (still drop, still equip if forced)
  - Poison Sac, Fire Sac, Acid Sac, Soul Pendant — were equippable accessories, now treated as crafting components by the merchant logic
  - Javelina Tusk — was a weapon drop, now reclassified
  - `make_loot` table in main.py UNCHANGED — these still mint with their original slot/stats. The reclassification is merchant-side only (sell-block + exclusion from merchant pool). Future crafter implementation will define their actual component behavior.

- TESTING:
  - Stock generation: 3 visits, varied rarity rolls and item picks, no duplicates within a visit
  - Distribution sanity: 2000 rolls vs target weights — within 2% tolerance
  - Purchase flow: gold deduction confirmed, `total_gold_earned` preserved, item lands in inventory, sold-flag set, second click on sold item shows refusal
  - Sell-back: bought-item resells at half-price (correct rounding), Wolf Pelt sell attempt refused with crafter message, lifetime gold preserved
  - Broke-player edge case: insufficient gold shows "need N more" inline label, purchase blocked
  - All tests run with `random.seed` for reproducibility

---

## v0.6.07 — Rot System, Weapon Identity Pass & Gold Overhaul
*May 2026 | main: ~11,600 lines | monsters.py: ~2,400 lines | gold.py: updated*

- NEW STATUS EFFECT: Rot — drains enemy/player max HP rather than current HP
  - Two variants: player-inflicted (Rusted Sword, flat stack drain) and enemy-inflicted (Brittle Skeleton / Chimera, percentage-based)
  - Player rot fields: `rot_max_hp_loss`, `rot_base_max_hp` added to `Hero.__init__`
  - Enemy rot fields: `rot_stacks_applied`, `rot_max_hp_loss` set dynamically on proc
  - `clear_rot(hero, restore_hp, source)` helper added — handles all clearing paths cleanly
  - Rot shown in combat HUD: `🟫 Rot: Max HP -X (base Y → current Z, cap %)`

- RUSTED SWORD REDESIGN:
  - Defence removed across all rarities (0 across the board)
  - Poison proc replaced with Rot proc
  - `RUSTED_SWORD_STATS` updated: `rot_chance`, `rot_stacks`, `rot_hp_per_stack` per rarity
  - poor: 15% / 1 stack / 1 HP | normal: 25% / 2 stacks / 1 HP | uncommon: 40% / 3 stacks / 1 HP
  - rare: 55% / 4 stacks / 2 HP | epic: 65% / 5 stacks / 3 HP | legendary: 75% / 6 stacks / 4 HP | mythril: 90% / 7 stacks / 5 HP
  - Cap: 30% of enemy max HP. Resets between fights
  - `Equipment.__init__` gains `rot_chance`, `rot_stacks`, `rot_hp_per_stack` params (default 0)
  - `stat_lines()` displays: `🟫 X% chance to rot (N stack(s), -Y max HP/stack)`
  - Combat proc block added after blind_chance check: applies stacks, prints drain message

- WALKING STAFF CHANGES:
  - Rarity: `poor` → `starter`
  - `atk_min`: 1 → 0 (can now whiff — makes the staff feel unreliable)
  - `starter` rarity added to `RARITY_ICONS` as empty string
  - `short_label()` and `full_detail()` updated: `starter` rarity skips icon and rarity word entirely
  - Displays as just "Walking Staff" with no prefix

- BRITTLE SKELETON SPECIAL — Rot Thrust:
  - Renamed from `brittle_skeleton_thrust` to `rot_thrust` in monsters.py
  - Old name kept as alias (`brittle_skeleton_thrust = rot_thrust`) for backwards compatibility
  - 50% proc chance on special use
  - Each proc: -20% of player current max HP, stacks, capped at 50% of `rot_base_max_hp`
  - Stronger variants get 2–3 special uses; proc chance stays the same
  - `CHIMERA_TIER1_POOL` updated to reference `rot_thrust`
  - `__all__` updated to export both `rot_thrust` and `brittle_skeleton_thrust`

- CHIMERA — ROT THRUST BORROWED MOVE:
  - When Chimera draws rot_thrust: proc chance 75%, cap 60% of player base max HP
  - Spawn flavour appends rot hint when rot_thrust is drawn
  - Defeat intervention: rot only cleared if `chimera.chimera_tier1.__name__ == "rot_thrust"`
  - `clear_all_status_effects` already calls `clear_rot(restore_hp=True)` — all other intervention paths covered

- ROT CLEARING RULES (wired in this version):
  - Regular rest → `reset_between_rounds` calls `clear_rot(restore_hp=False)` — max HP lifts, no heal
  - Long rest (rounds 4–5) → explicit `clear_rot(restore_hp=True)` before full heal
  - Patronus / win intervention → `clear_all_status_effects` covers it (restore_hp=True)
  - Chimera defeat intervention → conditional (only if rot_thrust drawn)
  - Rank 4+ First Aid → `clear_rot(restore_hp=False)` with heal penalty (see below)
  - Level up → does NOT clear rot; max HP stays reduced

- FIRST AID RANK 4 — ROT HEAL PENALTY:
  - Rot cleared before heal; `heal_penalty = rot_loss / rot_base_max_hp`
  - Effective heal: `0.40 * (1.0 - heal_penalty)`
  - Example: 40% rot loss → 24% effective heal instead of 40%
  - Message updated to show penalty percentage and effective heal rate
  - Status curing block moved before heal application so rot is cleared first

- FROSTPINE TONIC — ROT CLEAR (NO PENALTY):
  - `clear_rot(restore_hp=False, source="frostpine_tonic")` fires before heal
  - Max HP restored first so 40% heal calculates on full restored max HP
  - No heal penalty — unique item, handmade, one use only

- GOLD SYSTEM — VARIANT BONUS (gold.py):
  - `monster_lvl = getattr(enemy, "level", 1)`
  - `variant_bonus = max(0, (monster_lvl - 1) * 5)`
  - Hardened (lvl 2): +5g | Veteran (lvl 3): +10g | Elite (lvl 4+): +15g
  - Baked into `base_gold` so floor also reflects the variant
  - Breakdown line added: `+X gold (Veteran variant)`

- GOBLIN BOOKIE — PICKPOCKET TELL REMOVED (gold.py):
  - `print(wrap(f"(You didn't notice the {skim} gold...)"))` removed
  - Player now only sees "Something feels off but you can't quite place it."

- BUG FIX — RUN SCORE ON DEFEAT:
  - `warrior.show_all_game_stats()` (calls `display_run_score`) added to both defeat paths
  - DoT death path (line ~8593) and regular death path (line ~9344) both updated
  - Player now sees full performance rating and rank on loss, not just on win

---

## v0.6.05 — shared.py Architecture & Input Standardisation
*May 4, 2026 | main: ~11,100 lines | shared.py: new | monsters.py: ~2,300 lines*

- ARCHITECTURE: shared.py extracted from main file
  - Constants moved: `WIDTH`, `SPECIAL_MOVE_NAMES`, `DEFENCE_BREAK_STATS`
  - Utility functions moved: `wrap`, `space`, `clear_screen`, `continue_text`, `show_health`, `hp_bar`
  - Block functions moved: `weak_defensive_block`, `solid_defensive_block`, `strong_defensive_block`, `full_defensive_block`
  - Combat helpers moved: `lvl_bonus`, `ap_from_hp`, `scaled_xp_step`, `monster_math_breakdown`, `monster_deal_damage`, `get_ap_inflation`, `inflated_ap_cost`, `apply_turn_stop`, `try_death_defier`
  - Exception classes moved: `RestartException`, `QuickCombatException`, `GameOverException`
  - Base classes moved: `Equipment`, `Creator`, `Monster`
  - Main file imports all via `from shared import (...)`
- NEW: `show_end_summary(warrior)` — end-of-run summary screen
  - Displays potions remaining (labelled), equipped gear by slot (weapon/armor/accessory/trinket), and unequipped inventory (bag items)
  - Excludes equipped items from bag list to avoid duplication
- INPUT STANDARDISATION: all yes/no prompts game-wide → y/n
  - Confirmation prompts, equip offers, dialogue choices, tournament queries, weapon core equip, combat log prompts
  - `"Incorrect input, please enter yes or no."` → `"Incorrect input, please enter y or n."`
- BUG FIX: stat cap at level-up — `stat_cap = min(2, hero.stat_points)` replaces flat `stat_cap = 2`
  - Prevents level 5's 5-point windfall from being fully dumped into one stat

---

## v0.6.04 — Monster Balance Pass & Prologue Expansion
*May 4, 2026 | main: ~13,300 lines | monsters.py: ~2,300 lines*

- BALANCE: Tier 2 monster stat buff (+5 HP, +1 ATK, +1 DEF, +1 AP, ~+10% XP)
  - Red Slime: 16→21 HP, 2-4→3-5 ATK, 1→2 DEF, 2→3 AP, 16→18 XP
  - Noob Ghost: 16→21 HP, 3-6→4-7 ATK, 0→1 DEF, 2→3 AP, 13→15 XP
  - Goblin Archer: 15→20 HP, 3-5→4-6 ATK, 1→2 DEF, 2→3 AP, 17→19 XP
  - Dire Wolf Pup: 16→21 HP, 4-6→5-7 ATK, 3→4 DEF, 2→3 AP, 19→21 XP
  - Javelina: 18→23 HP, 3-6→4-7 ATK, 2→3 DEF, 2→3 AP, 18→20 XP
- BALANCE: Tier 3 monster stat buff (+10 HP, +2 ATK, +2 DEF, +2 AP, ~+20% XP)
  - Wolf Pup Rider: 21→31 HP, 3-7→5-9 ATK, 3→5 DEF, 2→4 AP, 23→28 XP
  - Hydra Hatchling: 25→35 HP, 3-6→5-8 ATK, 3→5 DEF, 2→4 AP, 27→33 XP
  - Flayed One: 23→33 HP, 4-6→6-8 ATK, 2→4 DEF, 2→4 AP, 25→30 XP
  - Drowned One: 27→37 HP, 5-8→7-10 ATK, 3→5 DEF, 3→5 AP, 30→36 XP
  - Goblin Warrior: 30→40 HP, 5-9→7-11 ATK, 4→6 DEF, 3→5 AP, 33→40 XP
- BALANCE: Hardened level scaling doubled
  - HP: +5/level → +10/level; ATK: +1/level → +2/level; DEF: +1/level → +2/level
- BALANCE: Hardened DoT values increased
  - Poison (Slime): 1-2 dmg/2 turns → 3-4 dmg/4 turns
  - Bleed (Savage Slash): 4-6 dmg/3 turns → 6-8 dmg/5 turns
  - Psychic Shred debuff duration: 3 turns → 4 turns
  - Psychic Drown: damage table 3/4/5 per stack → 5/6/7 per stack; duration 4 turns → 6 turns
  - Acid Spit (Hydra): 3 turn duration → 4 turn duration
- STORY: Aldric sendoff — flicker of concern added before "Eyes only" line; clasp rewritten from backslap to held-shoulder moment
- STORY: Forest journey — Day 1 adds eerie animal silence beat; Day 3 added (empty road, slow dread); Day 4 rewritten around loneliness; arrival rewritten with distant city lights and overnight camp
- STORY: Elwyn rename — Elwin → Elwyn throughout; farewell rewritten as warm hug + cheek kiss; "Stay out of trouble. And don't dawdle." moved to Elwyn's line; Aldric's section cleaned
- BUG FIX: Bo tackle path — was granting only heal potion despite dialogue implying two; corrected to heal only with matching dialogue (tree-branch path correctly grants both)
- BUG FIX: Skill investment loop — stale `input("Press Enter...")` removed from `show_skill_tree()`; back-to-back stat investment now works as intended

---

## v0.6.03 — Monster Extraction & Dev Shortcut Refactor
*April 30, 2026 | main: ~11,090 lines | monsters.py: ~2,300 lines*

- ARCHITECTURE: monsters.py extracted from main file
  - 18 classes: Green_Slime, Young_Goblin, Goblin_Archer, Goblin_Warrior, Brittle_Skeleton, Imp, Wolf_Pup, Dire_Wolf_Pup, Red_Slime, Fallen_Warrior, Noob_Ghost, Wolf_Pup_Rider, Javelina, Hydra_Hatchling, Flayed_One, Drowned_One, Young_Chimera, Patronus
  - 51 functions moved covering all special moves, AI, psychic/drown/chimera/patronus systems, and encounter helpers
  - 8 module-level constants: MONSTER_TYPES, TIER4_BOSSES, LEVEL_TITLES, CHIMERA_TIER1/2/3_POOL, CHIMERA_ELEMENTS, HEAL_PERCENTS_ENEMY
  - Main file: 13,255 → 11,090 lines (–2,175)
  - Explicit `__all__` list resolves Python 3.13 partial-module circular-import edge case
- DEV SHORTCUTS: `_try_dev_shortcut(raw)` helper centralises `q` (restart), `c/combat` (arena jump), `debug` (debug menu) — now works at every story prompt via both `continue_text()` and `check()`
- BUG FIX: restart now replaces `GAME_WARRIOR` with fresh `Warrior()` and clears `COMBAT_LOG` — previously leaked player name across restart causing name gate to fail
- STORY: Opening framing block added before name prompt — cold morning, eastern gate, ash drift from Frostveil Peak
- STORY: Aldric rewritten for scout mission — "Eyes only. You don't go inside. You don't pick a fight." Scene split across two screens
- STORY: Forest travel expanded from one afternoon to four-day trek with daily clear_screen beats
- LORE: Frostveil Peak canonised as semi-active volcano; ash etymology layered (ash trees + volcanic drift); LORE.md updated
- GAMEPLAY: Frostpine Tonic now replaces starting heal potion; lampshaded in-fiction

---

## v0.6.02 — Player Name Prompt & Re-prompt Gating
*April 30, 2026 | ~13,260 lines*

- NEW: `get_name_input()` called at top of `ashenveil_prologue()` — player names character at very first beat; defaults to "Umbra" on empty input
- UPDATED: hardcoded "You are Umbra" → `f"You are {warrior.name}"` in Ash Hall paragraph
- GATED: 5 legacy `get_name_input()` call sites wrapped in `if GAME_WARRIOR.name == "warrior":` — NPC dialogue still plays rhetorically, input prompt skipped when name already set
- CLEANUP: `get_name_input()` dead `while True:` loop and unused `global` declaration removed

---

## v0.6.01 — Ashenveil Prologue & Frostpine Tonic
*April 2026 | ~13,250 lines*

- NEW: `ashenveil_prologue()` — pre-arena backstory function with three sub-scenes: Aldric sendoff, Elwyn sendoff, Ashen Frost Forest travel
- NEW: Aldric sendoff scene — quest parchment handoff at city gate, shoulder clap, market-district girl tease, walks away mid-conversation
- NEW: Elwyn sendoff scene — presses small flask into player's hand, quiet farewell, no goodbye, walks back to house
- NEW: Frostpine Tonic — restores 40% max HP + clears all status effects + restores 2 AP; one use only; locked from shops and loot tables; unique item
- NEW: Ashen Frost Forest travel narrative — atmospheric single-afternoon walk in this version
- UPDATED: `intro_story_inner()` opening text flows from prologue arrival instead of old "wandering lost" framing

---

# ── v5 ERA — Arena & Systems Overhaul ───────────────────────────────────────

## v5.13 — Flayed One Bug Fix & Boss Balance
*April 2026 | ~12,800 lines*

- BUG FIX: `psychic_shred()` was applying a separate 25–50% ATK/DEF reduction on top of the charge system when called by Flayed One — reduced player to ATK 1–1 and DEF 0 in some scenarios; now damage-only when called by Flayed One; all stat drain handled exclusively by `_flayed_charge_tick()`; Chimera retains percentage-debuff version
- BALANCE: Chimera `psychic_shred` debuff reduced from 60% to flat 30% ATK/DEF for 4 turns — 60% interacted badly with the DEF-below-zero 10% damage bonus, creating a death spiral
- NEW: Chimera Oppressive Presence — if `psychic_shred` rolled as `chimera_tier3` at spawn, player begins fight at –2 ATK / –2 DEF; restored after fight via `_restore_primordial_stats()`
- VERIFIED: Patronus 30% passive damage reduction tied to `shield_equipped` — confirmed working, documented for clarity

---

## v5.12 — Chimera Carapace Passive & Bug Fixes
*April 2026 | ~13,038 lines*

- NEW: `chimera_atk_reduction` float in `Young_Chimera.__init__` — set to `0.20` always, bumped to `0.35` if `chimera_tier3 is psychic_shred`
- `monster_deal_damage`: reads `getattr(defender, "chimera_atk_reduction", 0.0)` before defence calc; reduces `raw_roll` to `max(1, int(raw_roll * (1.0 - reduction)))`; all non-Chimera enemies unaffected
- Chimera spawn flavour appends "🩸 Its hide pulses with corrupted energy — your strikes feel dulled..." when Flayed draw active
- BUG FIX: Charismatic Speaker ATK drift — `warrior.charismatic_speaker_bonus` now stored on apply; `reset_between_rounds` reads it back; was silently inflating ATK by +1 per fight at `max_atk ≥ 14`
- BUG FIX: Patronus DEF restore — `battle(warrior, patronus)` wrapped in `try/finally`; `_restore_patronus_def()` now guaranteed to fire even on unhandled exception
- WORD WRAP: Five bare `print()` calls in `arena_quarters_interlude` now use `wrap()` — were breaking layout on narrow tablet viewports

---

## v5.11 — Chimera Move Overhaul & Title System Expansion
*April 2026 | ~12,650 lines*

- OVERHAUL: Chimera borrowed move system fully rebuilt
  - Replaced broken `chimera_double`/`chimera_extra_turns` pattern with `hasattr(enemy, "chimera_tier1")` identity checks and dedicated helpers
  - `chimera_triple()` added — triples flat damage values on tier 1 moves (Brittle Thrust, Imp Sneak Attack)
  - All 13 borrowed moves now scale correctly with Chimera ATK: Poison Spit, Fire Spit, Goblin Cheap Shot, Wolf Pup Bite, Impact Bite, Devouring Bite, Ghost Life Leech, Paralyzing Shot, Blinding Charge, Savage Slash, Hydra Acid Spit, Psychic Shred, Psychic Drown
  - Savage Slash: `is_chimera` check fixed; bleed 6–10 for 3 turns now fires correctly
  - Hydra Acid Spit: `multiplier: 2` key added; tick handler reads it for 6–10/tick; DEF erosion -2 per hit (was -1)
  - Psychic Shred/Drown: `is_chimera` checks fixed; debuff % doubles and duration extends +1 correctly
- NEW: `chimera_combo_bonus` tiered by pool — tier 1: 2–5, tier 2: 5–10, tier 3: 8–14; pure damage tier 1 moves skip combo follow-up
- NEW: Blind — First Aid rank 2+ shows cure prompt during blind turns (same pattern as paralysis)
- CHANGE: Psychic debuffs removed from First Aid rank 5 clear — now uncleansable mid-combat by any demo-accessible skill; still clears in `reset_between_rounds`
- BALANCE: Skill costs rebalanced — Defence Break: 1/2/3/4/4 SP; Death Defier: 2/3/3/4/5 SP (was 2/2/3/4/5)
- NEW: Five skill mastery titles (rank 5, full game only)
  - Brawl Master (Power Strike 5): +2 min/max ATK permanently
  - Combat Medic (First Aid 5): passive 10% max HP regen end of each player turn
  - Charismatic Speaker (War Cry 5): +2 ATK for entire fight, stripped in `reset_between_rounds`
  - Armor Piercer (Defence Break 5): basic attacks reduce enemy DEF by 1 per hit
  - Death Challenger (Death Defier 5): Death Defier costs 1 less AP (floor 1)
- NEW: Two skill breadth titles (demo-reachable)
  - Chinker: 4th skill is Defence Break → +1 ATK
  - Death Delver: 4th skill is Death Defier → +5 Max HP
  - `check_breadth_titles(hero, skill_key)` replaces old separate functions; both always awarded regardless of build order
- NEW: `check_skill_mastery()` in `titles.py` — fires after every skill upgrade, awards mastery title if skill just hit rank 5

---

## v5.09 — Polish & Systems Pass
*April 2026 | ~12,365 lines*

- REFACTOR: `offer_loot()` helper centralised — all three drop points (main kill, DoT kill, Fallen Warrior) now show full stat card and immediate equip prompt with current slot comparison
- CHANGE: Charged Jagged Rock moved from accessory to trinket slot — can now coexist with Waterlogged Stone
- OVERHAUL: Charged Jagged Rock rebuilt with pool-based charge system, per-rarity charge cap, live HUD charge bar using rarity colours
- NEW: Death Defier dialogue is path-aware — River Spirit prayer (good path), Beast Gods chant (evil path), neutral otherwise
- NEW: `show_run_score()` on demo end screen — grand total damage breakdown split by basic, special, and DoT
- NEW: Debug title grant menu added
- FIX: Level-up stat cap scales with points available — double level-up correctly allows two points per category
- BUG FIX: `dd_name` scope bug (UnboundLocalError on Death Defier available state) resolved
- BUG FIX: Chimera tier 5 special never firing — fixed
- BUG FIX: Fallen Warrior XP not granted via `animate_xp_results` — fixed

---

## v5.08 — Moral Choice & Final Bosses
*April 2026 | ~12,000 lines*

- NEW: `fallen_warrior_moral_choice()` — Fallen Warrior death scene with Beast God intervention
  - Crush essence (evil) vs return essence (good) — locks player path permanently
  - Good path → `chimera_fight()` (true final boss)
  - Evil path → `patronus_fight()` (gated behind choice)
- OVERHAUL: Chimera rebuilt as true final boss — 80 HP / DEF 8 / ATK 14–18, charge-based AI, Primordial Surge as active move; full cinematic entry with heal + 2 temp AP + status clear
- OVERHAUL: Patronus fight properly gated behind evil moral choice
- NEW: Tainted Blade — corrupts Weapon Core in place on evil path (Duskbringer or Destiny Destroyer)
- NEW: Divine intervention threshold raised to 4 cycles for both boss fights
- NEW: Detailed round-by-round combat log — attack names, damage dealt/blocked, per-effect DoT sources

---

## v5.07 — Patronus Build
*April 2026 | ~11,000 lines*

- NEW: Patronus fully implemented as evil path final boss
  - Stats: 85 HP (+6 shield = 91 effective), DEF 4 (+6 shield effective), ATK 5–9, AP 7
  - Moveset: Double Strike R5, War Cry R5, Power Charge combo, First Aid (random rank), Defence Break (random rank)
  - Desperation scaling: 50/60/75/90% special chance at HP thresholds
  - Death Defier revives at 30% HP with shield stripped
  - Cycle-based Beast Gods intervention after 3 full cycles
- OVERHAUL: Chimera AI — strict special/rest alternation, 25% basic feint on special turns, `combat_cycles` tracker added (reused by Patronus)

---

## v5.06 — Chimera Overhaul & Defence Break Skill
*April 2026 | ~10,000 lines*

- BALANCE: Chimera stats updated — HP 75, ATK 7–12, DEF 6, AP 7
- OVERHAUL: Chimera move selection — weighted pool with turn-count escalation, last-used penalty, AP filtering
- NEW: Primordial Surge — signature breath attack; 3 charges, no recharge, rest-turn only; permanent stat degradation per charge
- NEW: Defence Break skill fully built — SKILL_DEFS entry, combat function, tick, `_award_defence_break()` wired into both Fallen Warrior kill paths
- RENAME: River Spirit renamed from Death Defier on the good path
- CHANGE: Goblin Shortbow replaces Paralyzing Arrow as weapon drop
- CHANGE: Boss drops given fixed stats — no rarity variance

---

## v5.05 — Bug Fixes & Skill System Upgrade
*April 2026*

- BUG FIX: `import math` crash in `player_basic_attack` — local import was shadowing module-level import
- BUG FIX: Charged Jagged Rock stale stats on hardened enemies — fixed
- CHANGE: All four skills capped at rank 5
- OVERHAUL: SKILL_DEFS upgraded with `rank_descs` dict and `tier2_name` field per skill
- NEW: `get_skill_desc()` helper — sliding two-rank lookahead window; tier 2 locked hint shown at rank 5

---

## v5.04 — Goblin Warrior (Tier 3)
*April 2026 | ~9,400 lines*

- NEW: Goblin Warrior — 30 HP, 5–9 ATK, DEF 4, AP 3; completes goblin tier ladder
- NEW: Savage Slash special — 33% independent proc after basic attack; bonus damage equal to half the basic roll (bypasses defence); applies 2 bleed stacks
- NEW: `warrior_bleed_dots` stack system — separate from Javelina tusk bleed
- NEW: Goblin War Blade weapon drop — per-rarity bleed scaling

---

## v5.03 — Drowned One, Waterlogged Stone & Inventory Overhaul
*April 2026 | ~9,100 lines*

- NEW: Drowned One — Tier 3, 27 HP, 5–8 ATK, DEF 3, AP 3
- NEW: Psychic Drown special — inflates all skill AP costs +1 per stack (max 3); flat true damage punishment if player can't afford any skill
- NEW: Waterlogged Stone trinket — absorbs 1 charge per enemy special; player spends turn to release and restore AP; persists between rounds
- NEW: Trinket equipment slot added to Hero
- NEW: `Equipment.full_detail()` loot card method
- NEW: `inventory_menu` inspect commands — `i#`, `iweapon`, etc.
- NEW: `_stone_usable()` helper wires stone into both rest menus dynamically

---

## v5.02 — Flayed One & Psychic Shred
*April 2026 | ~8,900 lines*

- NEW: Flayed One — Tier 3, 23 HP, 4–6 ATK, DEF 2, AP 2
- NEW: Psychic Shred special — 25% ATK+DEF reduction (30% hardened), 2-turn duration, stacks to 50%/60% on second hit, 90% ceiling, max 3 uses per fight
- NEW: Charged Jagged Rock accessory — Flayed One drop; ATK+DEF debuff proc
- OVERHAUL: `show_combat_stats()` debuff section fully rewritten — all active debuffs shown with tactical detail including pending tags and before/after values

---

## v5.01 — Title System & Fallen Warrior Desperation
*April 2026 | ~8,700 lines*

- ARCHITECTURE: Title system extracted to `titles.py` — first module split since `combat_log.py`
- NEW: `active_title` attribute added to Hero; titles carry display names via `TITLE_DISPLAY`
- NEW: Jack of All Trades title — unlocks when Power Strike, First Aid, and War Cry all reach rank 1; grants +1 to HP/ATK/DEF/AP
- NEW: `_switch_title_menu()` added to rest menu when 2+ titles owned
- OVERHAUL: Fallen Warrior desperation system — Defence Warp trigger chance scales with HP thresholds (10/25/50/75%) via `fallen_warp_should_trigger()`; replaces flat 33% roll; guaranteed 1-turn cooldown after each trigger

---

# ── v4 ERA — Loot System, Classes & Combat Foundation ───────────────────────

## v4.27 — Loot System Complete, Acid Sac Redesign
*April 2026 | ~8,700 lines*

- Acid Sac redesigned — poor: 3 dmg/1 turn/no DEF erosion; normal: 3 dmg/2 turns/-1 DEF; uncommon: 4 dmg/2 turns/-2 DEF; DEF restores after 2 turns; reapplying resets clock
- `element_erosion` added as proper Equipment parameter
- Hydra Hatchling acid tick bumped from 2–4 to flat 3–5 per tick
- All three combat log yes/no prompts now loop on invalid input
- Fallen Warrior HP raised to 60, AP raised to 5

---

## v4.26 — Debug Menu Overhaul
*April 2026*

- Debug menu Loot Manager — unified Give Loot and Equip Loot into one sub-menu: Give to Inventory, Equip Directly, Unequip Slot
- Loot Manager shows current equipped gear and live stats at top on every pass
- Debug Potion Menu — all 12 potion types, add any quantity, quick fill adds ×3 of everything
- Restore AP debug option added
- Level-up debug grants all levels silently in one pass
- Fallen Warrior defence lowered from 5 → 4

---

## v4.25 — Polish Pass
*April 2026*

- Acid Sac turn scaling fixed to match Poison and Fire Sac
- Quarters interlude spend points option hidden if no unspent points available
- Duplicate combat log option removed from quarters interlude menu

---

## v4.24 — Loot Key Audit
*March 2026*

- Javelina loot table key corrected from "javelina" to "Javelina" — Tusk was silently not dropping
- Full audit of all 14 monster names against loot table keys confirmed

---

## v4.23 — Weapon Core, Bug Pass & Reset Fixes
*March 2026*

- Weapon Core split into Defensive and Offensive forms; player chooses permanently on drop
- `burn_cream` now clears `hero.burns` list — burn DoT was continuing after potion use
- Level-up jackpot loop fixed — hardcoded `range(2)` changed to `range(num_p1_rolls)`
- `ALLOW_MONSTER_SELECT` declared at module level — was potential NameError
- Duplicate `simple_trainer_reaction()` removed — second definition was shadowing the correct one
- Chimera Scale equip now routes through `equip_item()` — direct assignment was giving double defence stats
- `weight_to_tier()` given fallback return 1 — was returning None silently
- `reset_between_rounds()` now clears acid, paralyze, and bleed between rounds

---

## v4.22 — Hidden Boss & Paralyze Overhaul
*March 2026*

- Paralyze rebuilt as true multi-turn lockdown; `chain_guard` and `post_paralyze_guard` added
- First Aid R4+ gives player choice during paralyze: cure and act, or struggle
- Young Chimera hidden boss added — random element on spawn; divine intervention at 5+ turns survived
- `chimera_fight()` wrapper added; turn survival tracked via `enemy.turns_survived`
- Player can view combat log on death
- Nob NPC increases one ranked skill

---

## v4.21 / v4.21.5 — Class Refactor & Combat Log Module
*March 2026*

- `combat_log.py` extracted as first separate module
- Hero stripped to universal base class; Warrior-specific systems moved to Warrior subclass
- Full combat log wired into `battle_inner()` — turn headers, choices, actions, DoT, death all logged
- Combat log accessible from all five exit points and debug menu

---

## v4.20.3 — First Aid Rename & HUD Fix
*March 2026*

- Skill "Heal" renamed to "First Aid" throughout; max rank reduced from 10 to 5
- Default player name changed from "Adventurer" to "Umbra"
- HUD gap between HP bar and berserk meter fixed

---

## v4.20.2 — Combat HUD Redesign
*March 2026*

- Combat HUD redesigned to two-column layout
- `arena_quarters_interlude` now has Inventory & Equipment option
- Both rest periods allow equipping between rounds

---

## v4.20.1 — Multi-dot Sacs
*March 2026*

- `element_max_dots` added to Equipment class
- Multi-dot sacs added — rare+ can apply multiple independent stacks up to cap
- `collect_dot_ticks` processes `poison_dots` list for extra poison ticks

---

## v4.19.3 — Equipment Routing & Loot Expansion
*2025 | ~7,460 lines*

- `equip_item()` and `unequip_item()` added — all equipment routing now goes through proper handlers
- Goblin Archer loot added (Paralyzing Arrow), Dire Wolf Pup loot added (Dire Wolf Pelt)
- `collect_dot_ticks()` updated with `is_player` flag
- Elem tags now show stack count e.g. "Burn stack 2/2!" for rare+ sacs

---

## v4.16 — Weapon vs Accessory Attack Split
*2025 | ~7,130 lines*

- `player_basic_attack()` split via `use_accessory` parameter — weapon attack vs accessory attack now handled cleanly and separately

---

## v4.15 — Round Number & Loot Scaling
*2025 | ~7,100 lines*

- `round_num` parameter added throughout — drop quality now scales dynamically with round progression
- `monster_level_for_round()` added — stronger monster variants appear in later rounds

---

## v4.14 — Monster Loot Expansion
*2025 | ~7,090 lines*

- Wolf Pup (Wolf Pelt), Brittle Skeleton (Rusted Sword), Imp (Imp Trident), Young Goblin (Goblin Dagger) loot entries added
- `proc_chance` and `blind_chance` added as Equipment parameters

---

## v4.12–v4.13 — Equipment Class & First Loot Drops
*2025 | ~6,840–6,920 lines*

- Equipment class introduced — weapons, armor, and accessories with rarity scaling
- `make_loot()` and `roll_rarity()` added — first working loot drop system
- Rarity ladder extended to 6 tiers: poor → normal → uncommon → rare → epic → legendary
- Green Slime (Poison Sac), Red Slime (Fire Sac), Hydra Hatchling (Acid Sac) loot added

---

## v4.11 — Combat Function Extraction
*2025 | ~6,710 lines*

- `battle()` and `battle_inner()` fully separated
- `collect_dot_ticks()` and `player_basic_attack()` extracted as standalone functions
- Codebase restructured in preparation for the loot system

---

# ── EARLY ERA — Prototype & Foundation ──────────────────────────────────────

## v3.15 — War Cry, First Aid & Debug Skill Editor
*2025 | ~5,400 lines*

- War Cry and First Aid added as rankable skills
- Blind damage multiplier implemented
- Debug skill editor added

---

## v3.12–v3.13 — Skill Tree, Power Strike & Death Defier
*2025 | ~4,800–4,920 lines*

- Power Strike fully implemented with rank scaling and AP costs
- Skill tree and `spend_points_menu()` added
- Death Defier and `activate_death_defier()` added
- `GameOverException`, `reset_between_rounds()`, War Cry tick system added
- Arena trainer stat point scene and goblin bookie payout added

---

## v3.2–v3.4 — Full Monster Roster
*2025 | ~4,150 lines*

- Full Tier 1 and Tier 2 monster roster finalised — 12 monsters all with unique special moves
- Berserk meter in place

---

## v0.144 — Turn Stop System & New Monster Moves
*2025 | ~3,650 lines*

- Goblin Archer, Wolf Pup Rider, Javelina, Brittle Skeleton added
- `apply_turn_stop()` and `resolve_player_turn_stop()` introduced — paralyze/stun foundation
- `show_health()` helper added; full and partial block flavour text functions added

---

## v0.143 — Warrior Subclass & Tier 2 Monsters Begin
*2024–2025 | ~3,430–3,490 lines*

- Warrior subclass split from Hero — first dedicated player class
- Ghost / Noob Ghost, Wolf Pup Rider, Red Slime added; Tier 2 monster work begins

---

## v0.141–v0.142 — Monster Expansion & Berserk Refinements
*2024 | ~3,200–3,400 lines*

- Monster roster expanding with differentiated names
- Berserk system refinements; potion and level-up menus stabilised; poison status in place

---

## v0.136 — Berserk Meter, Poison & Name Input
*2024 | ~2,930 lines*

- Berserk meter UI introduced; poison status effect added
- `get_name_input()` added — player can name their character
- Level-up menu and potion menu formalised

---

## v0.12 — Rage System & Developer Shortcuts
*2024 | ~1,920 lines*

- Rage system implemented — HP-based tiers at 75%/50%/25%/10% with escalating bonus damage
- Berserk mode introduced as rage peak state
- Rest mechanic added between rounds
- Universal developer shortcuts: `q` to restart, `c` to jump to arena
- `RestartException`, `QuickCombatException`, `GAME_WARRIOR` global all introduced

---

## v0.09 — Combat Stability Pass
*2023–2024 | ~725 lines*

- Double damage print bug, alternating turn logic, NoneType attacker crash, bloodlust stacking all fixed
- Monster weights adjusted; combat loop structure cleaned up

---

## v0.08 — First Structured Arena Combat
*2024 | ~660–715 lines*

- First structured arena combat loop
- Creator → Monster / Hero class hierarchy established
- Monster roster: Slime, Goblin, Skeleton, Wolf, Fallen Hero
- Basic attack rolls, XP, gold, defence, essence tracking; potions; three-item inventory
- Foundation that everything since has been built on

---

## October 2, 2025 — Stable Checkpoint
*763 lines*

- Near-identical to September build — saved as stable checkpoint before major architecture push

---

## September 17, 2025 — Story Text & Utility Functions
*763 lines*

- `clear_screen()`, `continue_text()`, and `check()` introduced — utility functions still present today
- `main()` function added; tournament intro story appears for the first time
- `textwrap` used for the first time for readable story text

---

## August 6, 2025 — Earliest Surviving Build
*590 lines*

- Creator base class exists but Skeleton is just `pass` — OOP still being learned
- Combat is standalone functions: `slime_battle()`, `skelton_battle()`, `ghost_battle()`
- Global variables track gold, HP, and essence — no class-based state management yet
- Comments show active learning throughout
- This is where Journey to Winter Haven began

## v0.8.04 — Seasonal Collectibles System (collectibles.py)
*August 11, 2026 | Session 28*

### Context
Built a full seasonal event system from scratch. Real-world month detection
controls which monsters, loot, and collectibles are available. Persistent
collection tracking across runs via seasonal_data.json. Collection Book UI
with checkmark progress and permanent score multiplier rewards.

### New File: collectibles.py (1,963 lines)
Self-contained module handling all seasonal content. Imports from shared.py,
uses the same Monster/Equipment classes as the rest of the game.

### Seasonal Detection
- `current_month()` checks system clock — no server sync needed
- Month helpers: `is_august()`, `is_march()`, `is_october()`, `is_december()`
- `get_active_seasons()` returns tags that loot tables and monster pools filter on
- Players who change their clock can access off-season content — that's fine,
  single-player discovery matters more than enforcement

### Persistence — seasonal_data.json
- Same load/save pattern as scores.json in leaderboard.py
- Two sections: "discovered" (collectible items) and "bestiary" (seasonal monsters)
- Records first-found date and total count for each piece
- `show_seasonal_collection()` displays everything found across all runs

### August — Birthday Cake 🎂
- Replaces Frostpine Tonic in August via `grant_seasonal_starting_item()`
- Same Elwyn scene, different dialogue and item
- Effect: Full HP + Full AP restore, Sugar Rush (+2 ATK for 3 turns)
- +0.10 permanent collection multiplier once found
- +50 flat score if saved (held through all fights without eating)
- Eat it: combat advantage + multiplier. Save it: +50 flat score. Real decision.

### March — Tome of Knowledge 📖
- Given ON TOP of Frostpine Tonic (both items in March)
- `elwyn_bookshelf_room()` — explorable bonus scene after Elwyn's sendoff
- Hero notices a glowing book on a dusty bookshelf, chooses to investigate or leave
- If investigated: Tome found, ranks up one learned skill by 1 (out of combat)
- Wife's birthday month — bookshelf discovery is an inside joke
- +0.10 permanent collection multiplier once found

### October — Halloween Event 🎃
Full 4-tier monster roster with unique loot drops:

| Monster | Tier | Special | Drop |
|---|---|---|---|
| Animated Jack O'Lantern | T1 | Pumpkin Flare (fire + burn) | Enchanted Candle (accessory, fire 1) |
| The Trickster (Sam-inspired) | T2 | Trick or Treat (steal AP / self-heal) | Sharpened Sucker (accessory, bleed) |
| Female Werewolf | T3 | Moonlight Frenzy (rapid 2-hit) | Werewolf Cloak (cape, better than Dire Wolf) |
| Headless Horseman | T4 | Headless Cleave (50% DEF bypass) + Dread Charge | Jack O'Lantern Head (helm, fire 2) |

Halloween Warrior set bonus (4 pieces equipped) — **Dread Aura**:
- Enemy ALWAYS loses their first turn (guaranteed fear)
- Every turn after: 25% chance enemy loses their turn
- Follows same apply/remove pattern as Wolf-Hide and Dire Wolf set bonuses
- +0.25 permanent collection multiplier for completing all 4 pieces

### December — Winter Solstice / Krampusnacht 🎄
Four-tier encounter pool tied to JTWH lore (the veil thins, old spirits emerge):

| Monster | Tier | Special |
|---|---|---|
| Elf on a Shelf | T1 | Tattle (−1 DEF for 2 turns, one-shot) |
| Mutated Gingerbread Man | T2 | Sugar Coat (self-heal 15-25% HP at <60%) |
| Killer Frosty | T3 | Blizzard Breath (cold damage + AP drain, every 4 turns) |
| Krampus | T4 | Chains of Punishment (two-hit combo + stun) + Krampus Rage (+2/+2 ATK at 75/50/25% HP) |

- +0.25 permanent collection multiplier for defeating all 4

### Collection Book 📚
- `show_collection_book()` — menu-accessible view of all collections
- Checkmark system (✅/⬜) for each piece in each collection
- Shows locked/unlocked multiplier per collection
- Total permanent multiplier displayed at top
- Max possible: +0.70 across all 4 collections (August +0.10, March +0.10,
  Halloween +0.25, December +0.25)

### Monster Injection System
- `inject_seasonal_monsters(MONSTER_TYPES, TIER4_BOSSES)` — one line in monsters.py
- Appends seasonal monsters to existing pools only when their month is active
- Checks for duplicates, safe to call multiple times

### Score Integration
- Cake saved bonus: +50 flat (separate from potion cap, like Frostpine's +25)
- `get_seasonal_score_bonus()` for per-run multiplier from consumed cake
- `get_collection_multiplier()` for permanent collection bonuses
- Both feed into score.py's multiplier stack alongside quick-kill and Nob's bet

### Planned (not yet built)
- November seasonal event — sister's birthday, will ask her what she wants
- Candle-in-Head socket combo (Enchanted Candle + Jack O'Lantern Head = powered up)
- Halloween T1-T3 monsters from earlier plan (Jack O'Lantern, Sam, Werewolf) now built
- Sprites for all seasonal pieces (checkmarks for now)
- Bestiary will eventually show monster heads or full body art
- Integration hooks documented in collectibles.py but not yet wired into other files

### Files Changed
- `collectibles.py` (NEW — 1,963 lines)

### Files That Need Integration Hooks (documented, not yet applied)
- `hero.py` — add birthday_cake and tome_of_knowledge to potions dict
- `story.py` — replace hardcoded tonic grant with grant_seasonal_starting_item()
- `combat.py` — use_potion branches, tick functions, fear/dread checks, loot rolls
- `score.py` — collection multiplier + cake saved bonus
- `monsters.py` — inject_seasonal_monsters() call
- `shared.py` — new special move names
- `crafter.py` — apply_halloween_set_bonus() in apply_all_set_bonuses()

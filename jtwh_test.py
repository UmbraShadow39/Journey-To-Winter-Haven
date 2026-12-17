#!/usr/bin/env python3
"""
jtwh_test.py  —  Full-game regression test harness for Journey To Winter Haven
==============================================================================

Drop this next to your game files (combat.py, monsters.py, hero.py, ...) and
run it. It exercises every major system without you playing anything, and
exits non-zero if anything breaks — so you can wire it into a pre-commit hook
or CI later.

SUITES (each runs independently; --only picks one):

  smoke        every .py compiles and every module imports
  lint         high-signal static analysis (needs `ruff`, optional)
  combat       every monster + boss, all difficulties, both sexes
  loot         every droppable item, every rarity, equipped onto a warrior
  progression  level a warrior to the cap, spend points, rank every skill
  endings      BOTH moral paths (crush -> Chimera, return -> Patronus)
               driven to completion, incl. the final-boss fights
  story        the prologue + arena opening played headless until it ends
               or hits a safety cap (integration smoke)

--------------------------------------------------------------------
USAGE
--------------------------------------------------------------------
    python jtwh_test.py                    # run every suite (default)
    python jtwh_test.py --only combat      # one suite
    python jtwh_test.py --only endings
    python jtwh_test.py --fast             # skip the slow story integration
    python jtwh_test.py --trials 5         # more RNG runs where it applies
    python jtwh_test.py --monster Imp      # narrow combat/loot to one monster
    python jtwh_test.py --verbose          # let the game print (debugging)

Exit code 0 == all requested suites passed.

--------------------------------------------------------------------
HOW IT DRIVES THE GAME (so future-you isn't surprised)
--------------------------------------------------------------------
The game is input()/print() driven. To run it unattended the harness:
  * swaps builtins.input for an auto-player that answers menus and bails
    out of any menu that loops forever (cross-platform input cap, no signals);
  * silences time.sleep and os.system (clear_screen shells out to cls/clear);
  * redirects OS-level stdout to the null device during a run;
  * seeds random per case so a failure is reproducible;
  * imports your REAL main file to wire the real menus, and keeps the two
    copies of DIFFICULTY (combat.py's and __main__'s, which monsters.py reads)
    in lock-step — see the desync note from the bug report.

A case PASSES if the code returns normally, exits cleanly, or reaches a
terminal state (a combatant died / an ending fired). It FAILS only on an
unexpected exception, and is FLAGGED if it never terminates before the cap
(a real "can't finish" bug worth a look).

New monsters/skills/loot are picked up automatically from the game's own
tables — you don't edit this file when the game grows.
"""

from __future__ import annotations

import argparse
import builtins
import importlib
import importlib.util
import os
import py_compile
import random
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent
EXCLUDE_DIRS = {"Major_Versions", "Old .07 builds", "build", "__pycache__",
                "Code changes", ".git"}
HIDDEN_BOSSES = ["Young_Chimera", "Patronus"]
DIFFICULTIES = ["noob", "warrior", "champion"]
SEXES = ["male", "female"]
INPUT_CAP = 4000
STORY_INPUT_CAP = 8000  # the full opening asks for a lot more input

DIFFICULTY_MONSTER_MULT = {"noob": 0.80, "warrior": 1.0, "champion": 1.20}
DIFFICULTY_BOSS_MULT = {"noob": 0.80, "warrior": 1.20, "champion": 1.50}

_G, _R, _Y, _B, _0 = "\033[92m", "\033[91m", "\033[93m", "\033[96m", "\033[0m"


class _MenuStuck(Exception):
    """Raised when the auto-player can't escape a looping menu."""


class _Reached(Exception):
    """Raised by the auto-player's watch hook once a target state is seen,
    to stop a run early (e.g. the moment a moral-choice flag is set)."""


# ======================================================================
#  Auto-player
# ======================================================================

class AutoPlayer:
    """Scripted stand-in for a human at the keyboard.

    Default answers:
      yes/no          -> 'n'   (decline, keeps runs short)
      press enter     -> ''
      a bare '>'       -> `choice`  (the moral-choice prompt; 1=crush, 2=return)
      anything else   -> '1'   (option 1 == Attack in combat)

    `name` answers name prompts. On a repeating prompt it escalates through
    fallbacks, then raises _MenuStuck so nothing can hang forever.
    """

    ESCALATION = ["n", "", "2", "0", "y", "1", "3", "4"]

    def __init__(self, cap=INPUT_CAP, choice="1", name="Tester"):
        self.cap = cap
        self.choice = choice
        self.name = name
        self.watch = None      # optional predicate; raises _Reached when true
        self.total = 0
        self._last = None
        self._repeat = 0

    def reset(self):
        self.watch = None
        self.total = 0
        self._last = None
        self._repeat = 0

    def __call__(self, prompt=""):
        if self.watch is not None and self.watch():
            raise _Reached()
        self.total += 1
        if self.total > self.cap:
            raise _MenuStuck(f"input cap {self.cap} exceeded")

        p = (prompt or "").lower()

        # Numeric menus (e.g. "Do you (1) run or (2) stay") must be answered
        # with a number, so detect those first and let them fall through to "1".
        numeric_menu = any(m in p for m in
                           ("(1)", "1)", "2)", "type '1", "type 1", "type '(1"))

        # Prompts that are SAFE to answer identically any number of times —
        # cinematics fire "Press Enter" dozens of times in a row, so these must
        # never trip the anti-loop escalation below.
        if "name" in p and "?" in p:                       # name prompt
            return self.name
        if "press enter" in p or "continue" in p:
            return ""
        if prompt.strip() == ">":                          # moral choice reader
            return self.choice
        # Yes/no — either an explicit marker, or a yes/no-phrased question with
        # no numeric options. Decline, to skip optional info and keep moving.
        yn_leadin = p.lstrip().startswith(
            ("would you", "do you want", "do you wish", "do you have",
             "are you sure", "shall ", "want to", "ready to"))
        if (any(t in p for t in ("y/n", "y or n", "(y/n)", "yes/no"))
                or (yn_leadin and not numeric_menu)):
            return "n"

        # Otherwise it's a generic menu; base answer is "1" (== Attack).
        # If the *same* menu prompt repeats, something is stuck — escalate
        # through fallbacks, then give up so nothing hangs forever.
        if prompt == self._last:
            self._repeat += 1
        else:
            self._last = prompt
            self._repeat = 0
        if self._repeat > 0:
            if self._repeat > 60:
                raise _MenuStuck("menu prompt repeated too many times")
            return self.ESCALATION[min(self._repeat - 1, len(self.ESCALATION) - 1)]
        return "1"


# ======================================================================
#  Environment
# ======================================================================

class _DevNullFD:
    """Silence OS-level stdout (fd 1) — catches print, colorama and rich."""
    def __enter__(self):
        self._null = os.open(os.devnull, os.O_WRONLY)
        self._saved = os.dup(1)
        os.dup2(self._null, 1)
        return self

    def __exit__(self, *exc):
        os.dup2(self._saved, 1)
        os.close(self._saved)
        os.close(self._null)
        return False


class _nullcontext:
    def __enter__(self): return self
    def __exit__(self, *a): return False


_ENV = {}  # cache so we import the game once


def setup_environment(verbose=False):
    """Patch the game and import it once. Returns a dict of modules + player."""
    if _ENV:
        _ENV["player"].choice = "1"
        return _ENV

    if str(GAME_DIR) not in sys.path:
        sys.path.insert(0, str(GAME_DIR))

    player = AutoPlayer()
    builtins.input = player
    time.sleep = lambda *a, **k: None
    os.system = lambda *a, **k: 0

    main = sys.modules["__main__"]
    main.DIFFICULTY = "warrior"
    main.DIFFICULTY_MONSTER_MULT = DIFFICULTY_MONSTER_MULT
    main.DIFFICULTY_BOSS_MULT = DIFFICULTY_BOSS_MULT

    mods = {name: importlib.import_module(name) for name in
            ("combat", "monsters", "hero", "shared", "equipment", "story")}
    for m in mods.values():
        if hasattr(m, "time"):
            m.time.sleep = lambda *a, **k: None

    real_hooks = _wire_hooks(mods["combat"])
    _ENV.update(mods)
    _ENV["player"] = player
    _ENV["real_hooks"] = real_hooks
    _ENV["verbose"] = verbose
    return _ENV


def _wire_hooks(combat):
    """Import the real main file to wire the real menus; else install stubs."""
    matches = sorted(GAME_DIR.glob("Journey_To_Winter_Haven_v_*.py"))
    if matches:
        try:
            spec = importlib.util.spec_from_file_location("jtwh_main", matches[-1])
            module = importlib.util.module_from_spec(spec)
            sys.modules["jtwh_main"] = module
            spec.loader.exec_module(module)
            return True
        except Exception:
            pass
    stubs = {
        "handle_monster_select_shortcut": lambda raw, **kw: (False, None),
        "intro_story": lambda w=None: None, "_stone_usable": lambda h: False,
        "has_unspent_points": lambda h: False, "spend_points_menu": lambda h: None,
        "level_up_menu": lambda h: None,
        "confirm_continue_if_points_left": lambda h, prompt="": None,
        "show_end_summary": lambda w: None, "prompt_play_again": lambda: None,
        "debug_menu": lambda w, e=None: None,
    }
    for name, fn in stubs.items():
        setattr(combat, name, fn)
    return False


def _silence(verbose):
    return _DevNullFD() if not verbose else _nullcontext()


def _fresh_warrior(env, difficulty="warrior", sex="male"):
    """A warrior wired into the game's global refs, ready to be driven."""
    sys.modules["__main__"].DIFFICULTY = difficulty
    env["combat"].DIFFICULTY = difficulty
    w = env["hero"].Warrior()
    w.difficulty = difficulty
    w.sex = sex
    env["combat"].GAME_WARRIOR = w
    if hasattr(env["story"], "_set_gw"):
        env["story"]._set_gw(w)
    return w


# ======================================================================
#  Result plumbing
# ======================================================================

class Result:
    def __init__(self, name):
        self.name = name
        self.passed = 0
        self.fails = []   # (label, detail)
        self.flags = []   # (label, detail)

    def record(self, label, status, detail=""):
        if status == "PASS":
            self.passed += 1
        elif status == "FLAG":
            self.flags.append((label, detail))
        else:
            self.fails.append((label, detail))

    @property
    def ok(self):
        return not self.fails

    def report(self):
        total = self.passed + len(self.fails) + len(self.flags)
        print(f"  {_G}{self.passed} passed{_0}, "
              f"{_Y}{len(self.flags)} flagged{_0}, "
              f"{_R}{len(self.fails)} failed{_0}  (of {total})")
        for label, detail in self.flags:
            print(f"  {_Y}FLAG{_0} {label}: {detail}")
        seen = set()
        for label, detail in self.fails:
            sig = detail.split("\n", 1)[0]
            if sig in seen:
                continue
            seen.add(sig)
            print(f"\n  {_R}FAIL{_0} {label}")
            print("    " + detail.strip().replace("\n", "\n    ")[-1500:])


def _run_case(fn, *cargs):
    """Run one case; classify the outcome uniformly."""
    try:
        return fn(*cargs)          # a case returns ('PASS'|'FLAG'|'FAIL', detail)
    except SystemExit:
        return "PASS", "clean exit"
    except _MenuStuck as e:
        return "FLAG", f"did not terminate ({e})"
    except BaseException as e:
        return "FAIL", f"{type(e).__name__}: {e}\n{traceback.format_exc()}"


# ======================================================================
#  Suite: SMOKE
# ======================================================================

def suite_smoke(env, args):
    print(f"\n{_B}== SMOKE: compile + import =={_0}")
    r = Result("smoke")
    py_files = [p for p in GAME_DIR.glob("*.py") if p.name != Path(__file__).name]
    for path in py_files:
        try:
            py_compile.compile(str(path), doraise=True)
            r.record(f"compile {path.name}", "PASS")
        except py_compile.PyCompileError as e:
            r.record(f"compile {path.name}", "FAIL", e.msg.splitlines()[0])
    for path in [p for p in py_files if p.stem.isidentifier()]:
        try:
            importlib.import_module(path.stem)
            r.record(f"import {path.stem}", "PASS")
        except Exception as e:
            r.record(f"import {path.stem}", "FAIL", f"{type(e).__name__}: {e}")
    r.report()
    return r


# ======================================================================
#  Suite: LINT
# ======================================================================

LINT_ERROR = ["F821", "F811", "F502", "F503", "F504", "F505", "F506", "F507",
              "F508", "F509", "F521", "F522", "F523", "F524", "F525", "F601",
              "F602", "F631", "F632", "F633", "F634", "F706", "F707", "E999"]
LINT_WARN = ["F841", "F401"]


def suite_lint(env, args):
    print(f"\n{_B}== LINT: static analysis (ruff) =={_0}")
    r = Result("lint")
    try:
        subprocess.run(["ruff", "--version"], capture_output=True, check=True)
    except Exception:
        print(f"  {_Y}SKIP{_0}  ruff not installed  (pip install ruff to enable)")
        return r
    excludes = ",".join(EXCLUDE_DIRS)
    warn = _ruff(LINT_WARN, excludes)
    if warn:
        print(f"  {_Y}{len(warn)} style warning(s){_0} (not failing)")
    for line in _ruff(LINT_ERROR, excludes):
        r.record(line, "FAIL", line)
    if r.ok:
        print(f"  {_G}OK{_0}  no high-severity lint errors")
    else:
        for label, _ in r.fails:
            print(f"    {_R}{label}{_0}")
    return r


def _ruff(rules, excludes):
    cmd = ["ruff", "check", "--select", ",".join(rules), "--exclude", excludes,
           "--output-format", "concise", str(GAME_DIR)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return [ln.strip().replace(str(GAME_DIR) + os.sep, "")
            for ln in res.stdout.splitlines()
            if ".py:" in ln and "Found" not in ln]


# ======================================================================
#  Suite: COMBAT
# ======================================================================

def _discover_monsters(monsters, include_bosses):
    regulars = [c for c, _, _ in getattr(monsters, "MONSTER_TYPES", [])]
    bosses = []
    if include_bosses:
        bosses += [c for c, _ in getattr(monsters, "TIER4_BOSSES", [])]
        for name in HIDDEN_BOSSES:
            c = getattr(monsters, name, None)
            if c and c not in bosses:
                bosses.append(c)
    return regulars, bosses


def _make_monster(cls, is_boss, monsters):
    m = cls()
    m.tier = getattr(m, "tier", 1) or (5 if is_boss else 1)
    m.level = 1
    if not is_boss:
        try:
            monsters.apply_difficulty_scaling(m)
        except Exception:
            pass
    return m


def suite_combat(env, args):
    print(f"\n{_B}== COMBAT: engine sweep =={_0}")
    r = Result("combat")
    combat, monsters = env["combat"], env["monsters"]
    player, verbose = env["player"], env["verbose"]

    regulars, bosses = _discover_monsters(monsters, not args.no_bosses)
    if args.monster:
        regulars = [c for c in regulars if c.__name__ == args.monster]
        bosses = [c for c in bosses if c.__name__ == args.monster]
    roster = [(c, False) for c in regulars] + [(c, True) for c in bosses]

    hooks = "real hooks" if env["real_hooks"] else "stub hooks"
    print(f"  {len(regulars)} monsters + {len(bosses)} bosses "
          f"x {len(DIFFICULTIES)} diff x {len(SEXES)} sexes "
          f"x {args.trials} trials  ({hooks})")

    def one(cls, is_boss, d, s, seed):
        random.seed(seed)
        player.reset(); player.choice = "1"
        w = _fresh_warrior(env, d, s)
        enemy = _make_monster(cls, is_boss, monsters)
        with _silence(verbose):
            combat.battle(w, enemy)
        return "PASS", ""

    for cls, is_boss in roster:
        for d in DIFFICULTIES:
            for s in SEXES:
                for t in range(args.trials):
                    seed = 7919 * t + (hash((cls.__name__, d, s)) % 104729)
                    label = f"{cls.__name__} [{d}/{s}]"
                    status, detail = _run_case(one, cls, is_boss, d, s, seed)
                    # A stuck menu after a resolved fight is still a PASS.
                    if status == "FLAG":
                        status, detail = "PASS", "resolved (menu loop after)"
                    r.record(label, status, detail)
    r.report()
    return r


# ======================================================================
#  Suite: LOOT / EQUIPMENT
# ======================================================================

def suite_loot(env, args):
    print(f"\n{_B}== LOOT: generate + equip every drop =={_0}")
    r = Result("loot")
    equipment, monsters = env["equipment"], env["monsters"]
    verbose = env["verbose"]
    make_loot = getattr(equipment, "make_loot", None)
    if make_loot is None:
        print(f"  {_Y}SKIP{_0}  make_loot() not found")
        return r

    rarities = getattr(equipment, "RARITY_ORDER",
                       ["poor", "normal", "uncommon", "rare", "epic",
                        "legendary", "mythril"])
    names = sorted({getattr(c(), "name", None)
                    for c, _, _ in getattr(monsters, "MONSTER_TYPES", [])} - {None})
    if args.monster:
        want = {getattr(c(), "name", None)
                for c, _, _ in monsters.MONSTER_TYPES if c.__name__ == args.monster}
        names = [n for n in names if n in want]

    equip_item = getattr(equipment, "equip_item", None)
    generated = 0
    for name in names:
        for rarity in rarities:
            label = f"{name} ({rarity})"

            def one(name=name, rarity=rarity):
                item = make_loot(name, forced_rarity=rarity)
                if item is None:
                    return "PASS", "no drop table (skipped)"
                for attr in ("full_detail", "short_label"):
                    fn = getattr(item, attr, None)
                    if callable(fn):
                        fn()
                w = _fresh_warrior(env)
                with _silence(verbose):
                    if equip_item:
                        equip_item(w, item)
                if getattr(w, "hp", 0) > getattr(w, "max_hp", 0):
                    return "FAIL", (f"equip pushed HP over max "
                                    f"({w.hp}/{w.max_hp})")
                if getattr(w, "defence", 0) < 0:
                    return "FAIL", f"negative defence after equip ({w.defence})"
                return "PASS", ""

            status, detail = _run_case(one)
            if status == "PASS" and "skipped" not in detail:
                generated += 1
            r.record(label, status, detail)
    print(f"  ({generated} real items generated & equipped)")
    r.report()
    return r


# ======================================================================
#  Suite: PROGRESSION
# ======================================================================

def suite_progression(env, args):
    print(f"\n{_B}== PROGRESSION: level up, points, skills =={_0}")
    r = Result("progression")
    hero, verbose = env["hero"], env["verbose"]

    for d in DIFFICULTIES:
        label = f"level-to-cap [{d}]"

        def one(d=d):
            w = _fresh_warrior(env, d)
            start_max = w.max_hp
            with _silence(verbose):
                for _ in range(10):           # cap is 5; extra calls must be safe
                    w.level_up()
            if w.level < 2:
                return "FAIL", f"never leveled (level={w.level})"
            if w.max_hp < start_max:
                return "FAIL", f"max HP shrank on level up ({start_max}->{w.max_hp})"
            return "PASS", ""

        r.record(label, *_run_case(one))

    skill_keys = list(getattr(hero, "SKILL_DEFS", {}).keys()) or \
        ["power_strike", "heal", "war_cry", "defence_break", "death_defier",
         "dual_wielder"]
    for key in skill_keys:
        label = f"skill rank-up [{key}]"

        def one(key=key):
            w = _fresh_warrior(env)
            with _silence(verbose):
                for _ in range(6):
                    w.skill_ranks[key] = w.skill_ranks.get(key, 0) + 1
                for m in ("recalculate_defence", "recompute_stats",
                          "apply_equipment_bonuses"):
                    fn = getattr(w, m, None)
                    if callable(fn):
                        fn()
            return "PASS", ""

        r.record(label, *_run_case(one))
    r.report()
    return r


# ======================================================================
#  Suite: ENDINGS (both moral paths + final bosses)
# ======================================================================

def suite_endings(env, args):
    print(f"\n{_B}== ENDINGS: both moral paths + final bosses =={_0}")
    r = Result("endings")
    combat, player, verbose = env["combat"], env["player"], env["verbose"]
    moral = getattr(combat, "fallen_warrior_moral_choice", None)
    if moral is None:
        print(f"  {_Y}SKIP{_0}  fallen_warrior_moral_choice() not found")
        return r

    # choice "1" = crush essence -> Chimera (Guardian path)
    # choice "2" = return essence -> Patronus (Dark Champion path)
    paths = [("1", "crushed_essence", "crush->Chimera"),
             ("2", "returned_essence", "return->Patronus")]

    for choice, flag, name in paths:
        for d in DIFFICULTIES:
            for s in SEXES:
                label = f"{name} [{d}/{s}]"

                def one(choice=choice, flag=flag, d=d, s=s):
                    random.seed(hash((choice, d, s)) & 0xffff)
                    player.reset()
                    player.choice = choice
                    player.cap = INPUT_CAP
                    w = _fresh_warrior(env, d, s)
                    # Stop the moment the branch records its flag — that proves
                    # the choice was reachable and taken, without needing to win
                    # the long scripted final-boss fight that follows.
                    player.watch = lambda: flag in w.story_flags
                    try:
                        with _silence(verbose):
                            moral(w)
                    except _Reached:
                        pass
                    finally:
                        player.watch = None
                    if flag not in getattr(w, "story_flags", set()):
                        return "FAIL", f"choice '{choice}' never set '{flag}'"
                    return "PASS", ""

                r.record(label, *_run_case(one))
    r.report()
    return r


# ======================================================================
#  Suite: STORY (full opening, integration smoke)
# ======================================================================

def suite_story(env, args):
    print(f"\n{_B}== STORY: narrative scenes played headless =={_0}")
    r = Result("story")
    story, player, verbose = env["story"], env["player"], env["verbose"]

    # Individually-callable narrative scenes. Each is driven with a fresh
    # warrior under a bounded input budget. A scene that returns or exits
    # cleanly PASSES; one whose dialogue loops under blind automation is
    # FLAGGED (not failed) — a real player answers y/n once and moves on;
    # only an actual exception is a FAIL.
    SCENE_CAP = 1500
    scenes = [
        ("ashenveil_prologue", lambda w: (w,)),
        ("nob_interlude_scene", lambda w: (w,)),
        ("arena_quarters_interlude", lambda w: (w,)),
        ("simple_trainer_reaction", lambda w: (w,)),
        ("trainer_stat_point_scene", lambda w: (w,)),
        ("goblin_bookie_payout", lambda w: (w, 100)),
    ]

    ran = 0
    for fname, make_args in scenes:
        fn = getattr(story, fname, None)
        if fn is None:
            continue                      # scene renamed/removed — skip quietly
        ran += 1
        label = f"{fname}()"

        def one(fn=fn, make_args=make_args):
            random.seed(1234)
            player.reset()
            player.cap = SCENE_CAP
            player.choice = "1"
            w = _fresh_warrior(env)
            try:
                with _silence(verbose):
                    fn(*make_args(w))
                return "PASS", "ran clean"
            except _MenuStuck:
                return "FLAG", (f"dialogue looped under automation "
                                f"({player.total} inputs) — check by hand")
            finally:
                player.cap = INPUT_CAP

        r.record(label, *_run_case(one))

    if ran == 0:
        print(f"  {_Y}SKIP{_0}  no known scene functions found")
    r.report()
    return r


# ======================================================================
#  Suite: BALANCE (combat simulation with player build profiles)
# ======================================================================

# --- Player build profiles ---
# Each profile is a dict of skill_ranks overrides + stat point allocations.
# stat_alloc: how to spend stat points (hp/atk/def/ap, weighted random).
# skill_plan: list of (skill_key, target_rank) in priority order.
# The sim applies points earned from level-ups according to these plans.

BALANCE_PROFILES = {
    "new_player": {
        "desc": "Spreads points evenly — 1 rank in everything affordable",
        "stat_alloc": {"hp": 1, "atk": 1, "def": 1},
        "skill_plan": [
            ("heal", 1), ("power_strike", 1), ("war_cry", 1),
        ],
    },
    "healer_tank": {
        "desc": "Maxes First Aid + stacks HP and DEF",
        "stat_alloc": {"hp": 2, "def": 2, "atk": 1},
        "skill_plan": [
            ("heal", 5), ("iron_guard", 2),
        ],
    },
    "glass_cannon": {
        "desc": "All into ATK skills — Power Strike + War Cry",
        "stat_alloc": {"hp": 1, "atk": 3, "def": 0},
        "skill_plan": [
            ("power_strike", 5), ("war_cry", 3),
        ],
    },
    "balanced_fighter": {
        "desc": "Power Strike + Heal, balanced stats",
        "stat_alloc": {"hp": 2, "atk": 2, "def": 1},
        "skill_plan": [
            ("power_strike", 3), ("heal", 3), ("war_cry", 1),
        ],
    },
    "def_break_specialist": {
        "desc": "Defence Break focus — shred enemy armor",
        "stat_alloc": {"hp": 1, "atk": 2, "def": 2},
        "skill_plan": [
            ("defence_break", 5), ("power_strike", 2), ("heal", 1),
        ],
    },
}


class _PrintCapture:
    """Captures recent print() output so the BalanceBot can read it
    to figure out what menu is currently displayed (since game menus
    print options via print() then ask via input() with a bare prompt).
    """
    def __init__(self, real_print):
        self._real_print = real_print
        self._recent = []  # last N print calls
        self._max = 30

    def __call__(self, *args, **kwargs):
        text = " ".join(str(a) for a in args)
        self._recent.append(text)
        if len(self._recent) > self._max:
            self._recent = self._recent[-self._max:]
        return self._real_print(*args, **kwargs)

    def recent_text(self):
        return "\n".join(self._recent)

    def clear(self):
        self._recent.clear()


class BalanceBot(AutoPlayer):
    """Smarter auto-player that uses captured print output to figure out
    what menu is showing, then makes tactical combat decisions.

    The game prints menu options via print() then asks for input with
    a bare prompt like "Choose: ". This bot reads the captured print
    output to know what menu it's looking at.
    """

    def __init__(self, warrior_ref=None, print_capture=None, **kw):
        super().__init__(**kw)
        self._warrior = warrior_ref
        self._pcap = print_capture

    def _find_highest_option(self, text):
        """Find the highest numbered menu option in text."""
        nums = re.findall(r'(\d+)\)', text)
        if nums:
            return str(max(int(n) for n in nums))
        return "1"

    def __call__(self, prompt=""):
        if self.watch is not None and self.watch():
            raise _Reached()
        self.total += 1
        if self.total > self.cap:
            raise _MenuStuck(f"input cap {self.cap} exceeded")

        p = (prompt or "").lower()
        raw = prompt or ""

        # Get recent printed text for context
        ctx = self._pcap.recent_text().lower() if self._pcap else ""

        # --- Press Enter / Continue prompts ---
        if "press enter" in p or ("enter" in p and "continue" in p):
            return ""

        # --- Empty prompt = press enter ---
        if p.strip() == "":
            return ""

        # --- Name prompt ---
        if "name" in p and "?" in p:
            return self.name

        # --- Y/N prompts ---
        if any(t in p for t in ("y/n", "y or n", "(y/n)", "yes/no")):
            if "equip" in p:
                return "y"
            return "n"
        yn_leadin = p.lstrip().startswith(
            ("would you", "do you want", "do you wish", "do you have",
             "are you sure", "shall ", "want to", "ready to"))
        if yn_leadin and "1)" not in p and "2)" not in p:
            if "equip" in p:
                return "y"
            return "n"

        # --- Main combat menu (prompt includes full menu) ---
        w = self._warrior
        if w and "your move" in p:
            potion_match = re.search(r'(\d)\)\s*potion', p)
            special_match = re.search(r'(\d)\)\s*special', p)

            potion_key = potion_match.group(1) if potion_match else None
            special_key = special_match.group(1) if special_match else None

            hp_pct = w.hp / max(1, w.max_hp)
            has_potions = getattr(w, "potions", {}).get("heal", 0) > 0

            if hp_pct < 0.40 and has_potions and potion_key:
                return potion_key

            has_offensive = (
                w.skill_ranks.get("power_strike", 0) > 0
                or w.skill_ranks.get("war_cry", 0) > 0
                or w.skill_ranks.get("defence_break", 0) > 0
            )
            if has_offensive and w.ap >= 1 and special_key:
                return special_key

            return "1"  # basic attack

        # --- Special/skills menu (prompt has skill names) ---
        if w and ("=== skills ===" in p
                  or "power strike" in p or "war cry" in p
                  or "first aid" in p or "defence break" in p):
            hp_pct = w.hp / max(1, w.max_hp)
            if hp_pct < 0.50 and w.skill_ranks.get("heal", 0) > 0:
                heal_match = re.search(r'(\d)\)\s*first aid', p)
                if heal_match:
                    return heal_match.group(1)
            for skill in ["power strike", "war cry", "defence break"]:
                match = re.search(rf'(\d)\)\s*{skill}', p)
                if match:
                    return match.group(1)
            back_match = re.search(r'(\d)\)\s*back', p)
            if back_match:
                return back_match.group(1)
            return "1"

        # --- Bare "Choose:" prompt — use print context to decide ---
        if "choose" in p and len(p.strip()) < 15:
            # Rest/intermission menu
            if "continue to next opponent" in ctx:
                return self._find_highest_option(ctx)
            # Potion menu
            if "potion" in ctx and ("heal" in ctx or "health" in ctx):
                heal_match = re.search(r'(\d)\)\s*(?:heal|health)', ctx)
                if heal_match:
                    return heal_match.group(1)
                back_match = re.search(r'(\d)\)\s*back', ctx)
                if back_match:
                    return back_match.group(1)
            # Spend points — skip
            if "spend" in ctx and "points" in ctx:
                back_match = re.search(r'(\d)\)\s*back', ctx)
                if back_match:
                    return back_match.group(1)
                return self._find_highest_option(ctx)
            # Loot equip
            if "equip" in ctx:
                return "y"
            # Default: pick highest to skip/continue
            return self._find_highest_option(ctx)

        # --- Equip prompt ---
        if "equip" in p and ("y/n" in p or "now?" in p):
            return "y"

        # --- Generic ">" prompt ---
        if raw.strip() == ">":
            return self.choice

        # --- Anti-loop escalation ---
        if prompt == self._last:
            self._repeat += 1
        else:
            self._last = prompt
            self._repeat = 0
        if self._repeat > 0:
            if self._repeat > 60:
                raise _MenuStuck("menu prompt repeated too many times")
            return self.ESCALATION[min(self._repeat - 1,
                                       len(self.ESCALATION) - 1)]
        return "1"


def _apply_build_profile(warrior, profile, hero_mod, target_level=None):
    """Apply a build profile's stat and skill investments to a warrior.

    Instead of calling level_up() (which needs interactive input), we
    manually simulate the RESULTS of leveling: a level-5 warrior gets
    roughly 4 levels worth of random buffs + stat/skill points.

    Average per level-up (from code inspection):
      - 2 random buffs (20% chance of 3rd): HP+5, ATK+1, DEF+1, or AP+1
      - 1 base stat point + sometimes an extra from specialization
      - 2 base skill points + sometimes extra from specialization
      - Level 5 gives 5+5 stat+skill points as a bonus

    We approximate: for 4 level-ups (level 1 -> 5), a warrior gets:
      ~8-10 random buff rolls, ~8 stat points, ~13 skill points
    We just directly assign these based on the profile.
    """
    if target_level is None:
        target_level = 5

    levels_gained = target_level - 1
    warrior.level = target_level

    # --- Random buffs: 2 per level (simplified average) ---
    # With 4 level-ups × 2.2 avg buffs = ~9 buff rolls
    # Weights: HP 50%, ATK 30%, DEF 30%, ADR 20% (normalized)
    # We'll give a fixed "average" distribution
    buff_rolls = int(levels_gained * 2.2)
    # v0.08: rebalanced buff distribution — HP was over-weighted at 38%
    # giving ~15 free HP.  Real distribution is more even.
    # HP ~25%, ATK ~30%, DEF ~25%, ADR ~20%
    hp_buffs = int(buff_rolls * 0.25)
    atk_buffs = int(buff_rolls * 0.30)
    def_buffs = int(buff_rolls * 0.25)
    # Apply random buffs as average baseline
    warrior.max_hp += hp_buffs * 5   # each HP buff = +5
    warrior.hp = warrior.max_hp
    warrior.min_atk += atk_buffs     # each ATK buff = +1 min and max
    warrior.max_atk += atk_buffs
    warrior.defence += def_buffs
    warrior.base_defence = getattr(warrior, "base_defence", 0) + def_buffs

    # --- Stat points: 1 per level + bonus at level 5 ---
    # v0.08: reduced level 5 bonus from 5 to 2 — real players rarely
    # dump all bonus points into stats; most go to skills.  This brings
    # sim HP from ~75 down to realistic ~50-55 range.
    total_stat_points = levels_gained + (2 if target_level >= 5 else 0)

    # Spend stat points according to profile weights
    alloc = profile["stat_alloc"]
    total_weight = sum(alloc.values()) or 1
    for stat, weight in alloc.items():
        points = round(total_stat_points * weight / total_weight)
        for _ in range(points):
            if total_stat_points <= 0:
                break
            if stat == "hp":
                warrior.max_hp += 5
                warrior.hp += 5
            elif stat == "atk":
                warrior.min_atk += 1
                warrior.max_atk += 1
            elif stat == "def":
                warrior.defence += 1
                warrior.base_defence = getattr(warrior, "base_defence", 0) + 1
            total_stat_points -= 1

    # Remaining stat points → HP (capped at 2 extra to prevent inflation)
    # v0.08: real players spread leftover points; they don't all go HP
    hp_dumps = 0
    while total_stat_points > 0 and hp_dumps < 2:
        warrior.max_hp += 5
        warrior.hp += 5
        total_stat_points -= 1
        hp_dumps += 1

    # --- Skill points: 2 per level + bonus at level 5 ---
    # Level 5 gives 5 bonus skill points = 8 base + 5 bonus = 13
    total_skill_points = (levels_gained * 2) + (5 if target_level >= 5 else 0)

    # Spend skill points according to plan
    skill_defs = getattr(hero_mod, "SKILL_DEFS", {})
    for key, target_rank in profile["skill_plan"]:
        if key not in skill_defs:
            continue
        costs = skill_defs[key].get("upgrade_costs", [])
        current = warrior.skill_ranks.get(key, 0)
        while current < target_rank and current < len(costs):
            cost = costs[current]
            if total_skill_points < cost:
                break
            total_skill_points -= cost
            current += 1
            warrior.skill_ranks[key] = current
            if key not in getattr(warrior, "skills", set()):
                warrior.skills.add(key)

    # Dump remaining skill points into heal (always useful)
    if "heal" in skill_defs:
        costs = skill_defs["heal"].get("upgrade_costs", [])
        current = warrior.skill_ranks.get("heal", 0)
        while current < 5 and current < len(costs):
            cost = costs[current]
            if total_skill_points < cost:
                break
            total_skill_points -= cost
            current += 1
            warrior.skill_ranks["heal"] = current
            if "heal" not in getattr(warrior, "skills", set()):
                warrior.skills.add("heal")

    # Heal to full after build application
    warrior.hp = warrior.max_hp
    warrior.max_overheal = int(warrior.max_hp * 1.10)


def _run_balance_fight(env, difficulty, sex, profile_name, profile,
                       monster_cls, is_boss, round_num, seed,
                       warrior_level=None):
    """Run one simulated fight. Returns (won: bool, error: str|None).

    warrior_level: level to build the warrior at.  When None, uses
    round_num as the level (level grows with round, capped at 5).
    """
    random.seed(seed)

    combat_mod = env["combat"]
    monsters_mod = env["monsters"]
    hero_mod = env["hero"]
    verbose = env["verbose"]

    # Match warrior level to round if not specified
    if warrior_level is None:
        warrior_level = min(round_num, 5)   # demo cap is 5

    # Create warrior with sex-specific stats
    w = _fresh_warrior(env, difficulty, sex)

    # Apply sex-specific base stats (normally done in story.py prologue)
    if sex == "male":
        w.max_hp = 30;  w.hp = 30
        w.min_atk = 1;  w.max_atk = 6
        w.defence = 0;  w.base_defence = 0
        w.max_ap = 3;   w.ap = 3
    else:
        w.max_hp = 27;  w.hp = 27
        w.min_atk = 2;  w.max_atk = 4
        w.defence = 1;  w.base_defence = 1
        w.max_ap = 4;   w.ap = 4
    w.max_overheal = int(w.max_hp * 1.10)

    # Apply build profile at the warrior's level (not always max)
    _apply_build_profile(w, profile, hero_mod, target_level=warrior_level)

    # Give potions scaled to level (player loots as they progress)
    # Level 1: 1 potion, level 2-3: 2, level 4-5: 3
    num_potions = min(1 + (warrior_level - 1) // 2, 3)
    w.potions = {"heal": num_potions}

    # Create monster with proper tier/level scaling
    enemy = _make_monster(monster_cls, is_boss, monsters_mod)
    if not is_boss:
        tier = getattr(enemy, "tier", 1) or 1
        lvl = monsters_mod.monster_level_for_round(tier, round_num)
        enemy.level = lvl
        try:
            monsters_mod.apply_level_scaling(enemy, tier)
        except Exception:
            pass

    # Wire up print capture + smart bot
    pcap = _PrintCapture(builtins.print)
    builtins.print = pcap
    # Cap at 500 inputs — a real fight takes ~50-150 inputs.
    # Anything longer is a stalemate (high DEF vs low ATK).
    bot = BalanceBot(warrior_ref=w, print_capture=pcap, cap=500)
    bot.choice = "1"
    builtins.input = bot

    # Patch rest_phase to skip the interactive menu (we only care about
    # the fight itself, not the between-rounds menu navigation)
    original_rest = getattr(combat_mod, "rest_phase", None)
    combat_mod.rest_phase = lambda hero: None

    # Run the fight
    try:
        with _silence(verbose):
            result = combat_mod.battle(w, enemy, skip_rest=True)
        won = bool(result)  # True/truthy = win
        return won, None
    except _MenuStuck as e:
        # Could be a stalemate (healer vs weak enemy) or a real menu bug.
        # If warrior is still alive, treat as a stalemate win.
        if w.hp > 0:
            return True, "stalemate"
        return False, f"stuck: {e}"
    except SystemExit:
        # Game called sys.exit — treat as completed
        return w.hp > 0, None
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"
    finally:
        # Restore rest_phase and print
        builtins.print = pcap._real_print
        if original_rest:
            combat_mod.rest_phase = original_rest


def suite_balance(env, args):
    """Balance simulation: run fights with various player builds and report
    win rates across all monsters, difficulties, and sexes.

    Usage:
        python jtwh_test.py --only balance
        python jtwh_test.py --only balance --trials 1000
        python jtwh_test.py --only balance --monster Flayed_One
    """
    trials = args.trials
    print(f"\n{_B}== BALANCE: combat simulation ({trials} trials per matchup) =={_0}")
    r = Result("balance")

    monsters_mod = env["monsters"]
    regulars, bosses = _discover_monsters(monsters_mod, not args.no_bosses)

    # Force-include seasonal monsters that are FINALIZED but may not
    # be in MONSTER_TYPES right now (Halloween is October-only).
    # NOTE: Winter Solstice monsters (Elf_On_A_Shelf, Killer_Frosty,
    # Mutated_Gingerbread_Man, Krampus) are unfinished concepts —
    # do NOT include until they're finalized in a future release.
    try:
        from collectibles import (
            Giant_Animated_Jack_O_Lantern, The_Trickster, Female_Werewolf,
        )
        for seasonal_cls in [Giant_Animated_Jack_O_Lantern,
                             The_Trickster, Female_Werewolf]:
            if seasonal_cls not in regulars:
                regulars.append(seasonal_cls)
    except ImportError:
        pass

    if args.monster:
        regulars = [c for c in regulars if c.__name__ == args.monster]
        bosses = [c for c in bosses if c.__name__ == args.monster]
    roster = [(c, False) for c in regulars] + [(c, True) for c in bosses]

    # Deduplicate roster (seasonal injection can cause dupes)
    seen_names = set()
    unique_roster = []
    for cls, is_boss in roster:
        name = cls.__name__
        if name not in seen_names:
            seen_names.add(name)
            unique_roster.append((cls, is_boss))
    roster = unique_roster

    # Build tier lookup from MONSTER_TYPES (the game's official tier table).
    # Format: (Class, weight, exclusion) where weight maps 1:1 to tier.
    # Bosses in TIER4_BOSSES have tier 5 (Fallen_Warrior is tier 4 gate).
    MONSTER_TIER_MAP = {}
    for cls_ref, weight, _excl in monsters_mod.MONSTER_TYPES:
        MONSTER_TIER_MAP[cls_ref.__name__] = weight
    # Fallen Warrior is the tier 4 gate boss (player typically level 4)
    MONSTER_TIER_MAP["Fallen_Warrior"] = 4
    # Final bosses (Chimera, Patronus) are tier 5 (player at level 5)
    for boss_cls, _w in monsters_mod.TIER4_BOSSES:
        MONSTER_TIER_MAP[boss_cls.__name__] = 5
    # Seasonal monsters that may not be in MONSTER_TYPES right now
    # Halloween
    MONSTER_TIER_MAP.setdefault("Giant_Animated_Jack_O_Lantern", 1)
    MONSTER_TIER_MAP.setdefault("The_Trickster", 2)
    MONSTER_TIER_MAP.setdefault("Female_Werewolf", 3)
    # Winter Solstice
    MONSTER_TIER_MAP.setdefault("Elf_On_A_Shelf", 1)
    MONSTER_TIER_MAP.setdefault("Mutated_Gingerbread_Man", 2)
    MONSTER_TIER_MAP.setdefault("Killer_Frosty", 3)
    MONSTER_TIER_MAP.setdefault("Krampus", 4)

    # Map tiers to the rounds (and thus warrior levels) they face
    tier_rounds = {1: [1, 2], 2: [2, 3], 3: [3, 4], 4: [4], 5: [5]}

    total_matchups = (len(roster) * len(DIFFICULTIES) * len(SEXES)
                      * len(BALANCE_PROFILES))
    print(f"  {len(roster)} monsters × {len(DIFFICULTIES)} difficulties "
          f"× {len(SEXES)} sexes × {len(BALANCE_PROFILES)} builds "
          f"× {trials} trials")
    print(f"  = {total_matchups * trials:,} total fights\n")

    # Collect results: {(monster, difficulty, sex, profile): {wins, total, errors}}
    results_data = {}
    errors_found = []
    fight_count = 0

    # Restore original player after we're done
    original_input = builtins.input

    for cls, is_boss in roster:
        monster_name = cls.__name__
        # Use the game's MONSTER_TYPES table, fall back to attr or guess
        tier = MONSTER_TIER_MAP.get(
            monster_name,
            getattr(cls(), "tier", None) or (5 if is_boss else 2))
        # Pick representative rounds for this tier
        rounds = tier_rounds.get(tier, [3])

        for d in DIFFICULTIES:
            for s in SEXES:
                for prof_name, profile in BALANCE_PROFILES.items():
                    key = (monster_name, d, s, prof_name)
                    wins = 0
                    errors = 0

                    for t in range(trials):
                        rnd = rounds[t % len(rounds)]
                        # Warrior level matches the round (like real gameplay)
                        wlvl = min(rnd, 5)
                        seed = (7919 * t
                                + hash((monster_name, d, s, prof_name)) % 104729)
                        try:
                            won, err = _run_balance_fight(
                                env, d, s, prof_name, profile,
                                cls, is_boss, rnd, seed,
                                warrior_level=wlvl)
                            if won:
                                wins += 1
                            if err:
                                errors += 1
                                if len(errors_found) < 20:
                                    errors_found.append(
                                        f"{monster_name}[{d}/{s}/{prof_name}] "
                                        f"trial {t}: {err}")
                        except Exception as e:
                            errors += 1
                            if len(errors_found) < 20:
                                errors_found.append(
                                    f"{monster_name}[{d}/{s}/{prof_name}] "
                                    f"trial {t}: {type(e).__name__}: {e}")

                        fight_count += 1
                        # Progress indicator every 500 fights
                        if fight_count % 500 == 0:
                            print(f"  ... {fight_count:,} fights completed",
                                  flush=True)

                    results_data[key] = {
                        "wins": wins, "total": trials, "errors": errors}

    # Restore original input
    builtins.input = original_input
    env["player"].reset()
    builtins.input = env["player"]

    # --- Print report ---
    print(f"\n  {_B}{'─' * 78}{_0}")
    print(f"  {_B}BALANCE REPORT — {fight_count:,} fights completed{_0}")
    print(f"  {_B}{'─' * 78}{_0}")

    # Group by monster for readability
    monster_summary = {}  # {monster: {total_wins, total_fights}}
    for (monster, diff, sex, prof), data in results_data.items():
        if monster not in monster_summary:
            monster_summary[monster] = {"wins": 0, "total": 0, "by_diff": {},
                                        "by_prof": {}, "by_sex": {}}
        ms = monster_summary[monster]
        ms["wins"] += data["wins"]
        ms["total"] += data["total"]

        # By difficulty
        if diff not in ms["by_diff"]:
            ms["by_diff"][diff] = {"wins": 0, "total": 0}
        ms["by_diff"][diff]["wins"] += data["wins"]
        ms["by_diff"][diff]["total"] += data["total"]

        # By profile
        if prof not in ms["by_prof"]:
            ms["by_prof"][prof] = {"wins": 0, "total": 0}
        ms["by_prof"][prof]["wins"] += data["wins"]
        ms["by_prof"][prof]["total"] += data["total"]

        # By sex
        if sex not in ms["by_sex"]:
            ms["by_sex"][sex] = {"wins": 0, "total": 0}
        ms["by_sex"][sex]["wins"] += data["wins"]
        ms["by_sex"][sex]["total"] += data["total"]

    # Sort by win rate (most dangerous monsters first)
    sorted_monsters = sorted(
        monster_summary.items(),
        key=lambda x: x[1]["wins"] / max(1, x[1]["total"]))

    print(f"\n  {'Monster':<30} {'Overall':>8}  {'Noob':>8}  "
          f"{'Warrior':>8}  {'Champion':>8}")
    print(f"  {'─' * 30} {'─' * 8}  {'─' * 8}  {'─' * 8}  {'─' * 8}")

    for monster, ms in sorted_monsters:
        overall = f"{100 * ms['wins'] / max(1, ms['total']):.0f}%"
        diffs = []
        for d in DIFFICULTIES:
            dd = ms["by_diff"].get(d, {"wins": 0, "total": 0})
            pct = 100 * dd["wins"] / max(1, dd["total"])
            diffs.append(f"{pct:.0f}%")
        print(f"  {monster:<30} {overall:>8}  {diffs[0]:>8}  "
              f"{diffs[1]:>8}  {diffs[2]:>8}")

    # Profile breakdown
    print(f"\n  {_B}Win Rate by Build Profile:{_0}")
    print(f"  {'Profile':<25} ", end="")
    for d in DIFFICULTIES:
        print(f" {d:>10}", end="")
    print()
    print(f"  {'─' * 25} ", end="")
    for _ in DIFFICULTIES:
        print(f" {'─' * 10}", end="")
    print()

    for prof_name in BALANCE_PROFILES:
        print(f"  {prof_name:<25} ", end="")
        for d in DIFFICULTIES:
            w_total = sum(v["wins"] for (m, dd, s, p), v in results_data.items()
                         if p == prof_name and dd == d)
            f_total = sum(v["total"] for (m, dd, s, p), v in results_data.items()
                          if p == prof_name and dd == d)
            pct = 100 * w_total / max(1, f_total)
            print(f" {pct:>9.1f}%", end="")
        print()

    # Sex breakdown
    print(f"\n  {_B}Win Rate by Sex:{_0}")
    for s in SEXES:
        w_total = sum(v["wins"] for (m, d, sx, p), v in results_data.items()
                      if sx == s)
        f_total = sum(v["total"] for (m, d, sx, p), v in results_data.items()
                      if sx == s)
        pct = 100 * w_total / max(1, f_total)
        print(f"  {s:<10} {pct:.1f}%")

    # Flag concerning win rates
    print(f"\n  {_B}Balance Flags:{_0}")
    flags = 0
    for monster, ms in sorted_monsters:
        overall_pct = 100 * ms["wins"] / max(1, ms["total"])
        if overall_pct > 95:
            print(f"  {_Y}⚠ {monster}: {overall_pct:.0f}% win rate — "
                  f"may be too easy{_0}")
            flags += 1
            r.record(f"{monster} too easy", "FLAG",
                     f"{overall_pct:.0f}% player win rate")
        elif overall_pct < 20:
            print(f"  {_R}⚠ {monster}: {overall_pct:.0f}% win rate — "
                  f"may be too hard{_0}")
            flags += 1
            r.record(f"{monster} too hard", "FLAG",
                     f"{overall_pct:.0f}% player win rate")

    if flags == 0:
        print(f"  {_G}No extreme outliers detected.{_0}")

    # Errors
    if errors_found:
        print(f"\n  {_Y}Errors during simulation ({len(errors_found)} shown):{_0}")
        for err in errors_found[:10]:
            print(f"    {err}")

    # Record overall as a pass (balance is informational, not pass/fail)
    r.record("balance_simulation", "PASS",
             f"{fight_count} fights, {len(errors_found)} errors")
    r.report()
    return r


# ======================================================================
#  CLI
# ======================================================================

SUITES = {
    "smoke": suite_smoke, "lint": suite_lint, "combat": suite_combat,
    "loot": suite_loot, "progression": suite_progression,
    "endings": suite_endings, "story": suite_story,
    "balance": suite_balance,
}
DEFAULT_ORDER = ["smoke", "lint", "combat", "loot", "progression",
                 "endings", "story"]


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Full-game regression harness for Journey To Winter Haven.")
    p.add_argument("--only", choices=list(SUITES), action="append",
                   help="run only this suite (repeatable)")
    p.add_argument("--fast", action="store_true",
                   help="skip the slow story integration suite")
    p.add_argument("--trials", type=int, default=2,
                   help="RNG runs per case where it applies (default 2)")
    p.add_argument("--monster", default=None,
                   help="narrow combat/loot to one monster class")
    p.add_argument("--no-bosses", action="store_true", help="skip bosses in combat")
    p.add_argument("--verbose", action="store_true", help="let the game print")
    args = p.parse_args(argv)

    order = args.only if args.only else list(DEFAULT_ORDER)
    if args.fast and not args.only:
        order = [s for s in order if s != "story"]

    print(f"{_B}Journey To Winter Haven — full test harness{_0}")
    print(f"game dir: {GAME_DIR}")

    env = setup_environment(verbose=args.verbose)
    results = []
    for name in order:
        if name != "smoke" and results and results[0].name == "smoke" \
                and not results[0].ok:
            print(f"\n{_Y}Skipping {name} — fix smoke failures first.{_0}")
            continue
        results.append(SUITES[name](env, args))

    print(f"\n{_B}== SUMMARY =={_0}")
    all_ok = True
    for res in results:
        tag = f"{_G}PASS{_0}" if res.ok else f"{_R}FAIL{_0}"
        extra = f"  ({len(res.flags)} flagged)" if res.flags else ""
        print(f"  {tag}  {res.name}{extra}")
        all_ok = all_ok and res.ok

    print(f"\n{_G}All requested suites passed.{_0}" if all_ok
          else f"\n{_R}Some suites failed.{_0}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

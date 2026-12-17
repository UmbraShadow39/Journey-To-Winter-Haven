# combat.py
# Thin re-export wrapper — keeps `from combat import X` working everywhere.
# Actual code lives in combat_core, combat_skills, combat_attacks, combat_boss.
# Split during v0.8 modular refactor.

import sys
import combat_core

# ── Re-export everything from the four sub-modules ──────────────────
from combat_core import *      # noqa: F401,F403
from combat_skills import *    # noqa: F401,F403
from combat_attacks import *   # noqa: F401,F403
from combat_boss import *      # noqa: F401,F403

# Underscore-prefixed names are skipped by `import *` but other files
# import them from combat, so we pull them in explicitly.
from combat_core import (      # noqa: F401
    _dd_ap_cost, _dd_display_as_river, _dd_effective_rank,
    _lycanthropy_tick, _stone_absorb_charge, _stone_usable,
)
from combat_skills import (    # noqa: F401
    _arcane_proficiency_multiplier, _award_defence_break,
    _clear_defence_break, _get_frost_ring, _get_ring_of_blizzard,
    _tick_defence_break,
)
from combat_boss import (      # noqa: F401
    _ensure_level_5_for_final_boss,
)

# ── Forward runtime injections to combat_core ───────────────────────
# Main.py does `import combat as _combat_module` then sets attributes
# like `_combat_module.DIFFICULTY = "champion"`. Those assignments land
# on THIS module's namespace. The sub-modules read mutable globals from
# combat_core, so we forward every injected name there too. Dict refs
# (DIFFICULTY_BOSS_MULT etc.) are the same objects, so the forwarding is
# harmless self-assignment for those — it matters for strings/booleans
# like DIFFICULTY, COMBAT_DETAIL, DEBUG and the callback stubs.

_FORWARDED_TO_CORE = frozenset({
    # Mutable scalars / callback stubs injected by main
    "DIFFICULTY", "COMBAT_DETAIL", "DEBUG", "GAME_WARRIOR",
    "show_end_summary", "prompt_play_again", "intro_story",
    "handle_monster_select_shortcut", "spend_points_menu",
    "has_unspent_points", "_stone_usable", "debug_menu",
    "confirm_continue_if_points_left", "_real_input",
    # Dict references (harmless but keeps everything in sync)
    "DIFFICULTY_BOSS_MULT", "DIFFICULTY_MONSTER_MULT",
    "DIFFICULTY_SCORE_MULT", "DIFFICULTY_GOLD_MULT",
    "DIFFICULTY_XP_MULT",
})

class _CombatModuleWrapper(type(sys.modules[__name__])):
    """Intercept attribute setting so main.py's injections reach combat_core."""
    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        if name in _FORWARDED_TO_CORE:
            setattr(combat_core, name, value)

sys.modules[__name__].__class__ = _CombatModuleWrapper

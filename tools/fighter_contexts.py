"""Build-time ownership for the existing CTB4 runtime selectors."""

ACTOR_CONTEXTS = {"GOUKI": 1, "MORRIGAN": 2, "TABASA": 3, "KEN": 4}
CONTEXT_ACTORS = {context: actor for actor, context in ACTOR_CONTEXTS.items()}

# T105 gives every fighter a selector so shared tiles never leak between actors.
# KEN, GOUKI, MORRIGAN and TABASA keep their earlier values.
T105_CONTEXTS = {
    **ACTOR_CONTEXTS,
    "RYU": 5,
    "CHUN-LI": 6,
    "SAKURA": 7,
    "LEI-LEI": 8,
    "FELICIA": 9,
    "IBUKI": 10,
    "ZANGIEF": 11,
    "DAN": 12,
}


def active_contexts(selectors: set[int]) -> dict[str, int]:
    if selectors - (set(CONTEXT_ACTORS) | {255}):
        raise ValueError("table has an unassigned character context")
    return {
        actor: context
        for actor, context in ACTOR_CONTEXTS.items()
        if context in selectors
    }

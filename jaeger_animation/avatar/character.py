"""Pack presentation energy, matching Jaeger Avatar bundle exports."""

import math


def dial(value):
    """A trait's setting, 0 to 1; None for anything that is not a number (a pack's typo is left out, not guessed)."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        return None
    return min(1.0, max(0.0, float(value)))


def dials(group):
    return {
        str(k): v
        for k, raw in (group if isinstance(group, dict) else {}).items()
        if (v := dial(raw)) is not None
    }


def dynamics(character):
    """How lively her body is, as the page's Expression dial takes it (0.5 calm to 1.5 big; 1 is the body as drawn).
    A pack may say it outright (performance.energy); otherwise it follows who she is: outgoing, warm and playful
    characters move more, quiet and cool ones less.
    ponytail: one number from three traits; a dial per kind of motion (gesture size, head, blink) if one number is seen to be too blunt."""
    said = (
        character.get("performance", {}).get("energy")
        if isinstance(character.get("performance"), dict)
        else None
    )
    if dial(said) is not None or (
        isinstance(said, (int, float))
        and not isinstance(said, bool)
        and math.isfinite(said)
    ):
        return round(min(1.5, max(0.5, float(said))), 2)
    groups = (
        character.get("traits") if isinstance(character.get("traits"), dict) else {}
    )
    hexaco, style = dials(groups.get("hexaco")), dials(groups.get("expression"))
    parts = [
        v
        for v in (hexaco.get("extraversion"), style.get("warmth"), style.get("humor"))
        if v is not None
    ]
    return round(0.5 + sum(parts) / len(parts), 2) if parts else 1.0

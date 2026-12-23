"""Practice activity keys and their evidence tags, independent of assessment."""

PRACTICE_GAMES = {
    "practice_mango_harvest": "sustained_attention",
    "practice_memory_match": "working_memory",
    "practice_shape_sort": "working_memory",
    "practice_firefly_rescue": "sustained_attention",
    "practice_river_rangers": "working_memory",
    "practice_little_railway_master": "working_memory",
    "practice_jungle_expedition": "working_memory",
    "practice_penguin_picnic": "sustained_attention",
    "practice_garden_guardian": "sustained_attention",
    "practice_potion_panic": "working_memory",
}
PRACTICE_GAME_VERSION = "1.0.0"


def valid_practice_event(version: str, event_type: str, payload: dict) -> bool:
    if version != PRACTICE_GAME_VERSION:
        return False
    if event_type in ("skip", "quit"):
        return not payload
    round_number = payload.get("round")
    if type(round_number) is not int or round_number < 0:
        return False
    if event_type == "complete":
        return payload.keys() == {"round"}
    if event_type != "response" or payload.get("outcome") not in (
        "correct",
        "incorrect",
        "missed",
    ):
        return False
    reaction_ms = payload.get("reaction_ms", 0)
    return (
        payload.keys() <= {"round", "outcome", "reaction_ms"}
        and type(reaction_ms) is int
        and reaction_ms >= 0
    )

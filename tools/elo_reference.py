"""One immutable, platform-independent set of stock games for standard TRAGEDY."""
import hashlib
import json
from pathlib import Path


VALIDATION = Path(__file__).resolve().parents[1] / "validation"
REFERENCE = VALIDATION / "elo-reference-1680.json"
WINDOWS = VALIDATION / "elo-2026-12-12.json"
LINUX = VALIDATION / "strength-2026-12-19"
ROUNDS = 20


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def settings_for_pool(settings):
    return {k: v for k, v in settings.items() if k != "engine_sha256"}


def compatible(reference, settings):
    return (settings_for_pool(settings) == reference["settings"]
            and settings.get("engine_sha256") in reference["engines"].values())


def validate(reference):
    # Import locally because the league runner also consumes this module.
    from run_elo import check_game, game_key, roster, schedule
    bots = roster()
    settings = reference["settings"]
    base, linux = read(WINDOWS), read(LINUX / "reference.json")
    engines = {"Windows": base["settings"]["engine_sha256"],
               "Linux": linux["settings"]["engine_sha256"]}
    if (reference["engines"] != engines or settings != settings_for_pool(base["settings"])
            or settings != settings_for_pool(linux["settings"]) or settings["bots"] != bots
            or reference["model"] != base["model"] or reference["model"] != linux["model"]):
        raise ValueError("Reference league conditions differ")
    keys = [k for k, _ in schedule(bots) if "TRAGEDY" not in k[1:3]]
    if len(keys) != 84 or len(reference["games"]) != len(keys) * ROUNDS:
        raise ValueError("Expected 20 complete stock rounds")
    if [r["platform"] for r in reference["rounds"]] != ["Windows", "Linux", "Linux"] + ["Windows"] * 17:
        raise ValueError("Unexpected platform mix")
    seen = set()
    for i, g in enumerate(reference["games"]):
        r, j = divmod(i, len(keys))
        if g["round"] != r+1 or game_key(g) != keys[j]:
            raise ValueError("Missing or repeated reference fixture")
        check_game(keys[j], g)
        fingerprint = g["source_sha256"]
        if len(bytes.fromhex(fingerprint)) != 32 or fingerprint in seen:
            raise ValueError("Duplicate or invalid reference evidence")
        seen.add(fingerprint)
    if reference["sha256"] != digest({k: v for k, v in reference.items() if k != "sha256"}):
        raise ValueError("Reference checksum mismatch")
    return reference


def load_reference():
    return validate(read(REFERENCE))


def subject_games(rows):
    return [g for g in rows if g["left"] == "TRAGEDY"]


def subject_digest(rows):
    return digest(sorted(subject_games(rows), key=lambda g: (g["map"], g["right"], g["leg"])))


def paired_scores(rows):
    """Keep enough evidence in the timeline to reproduce a full fit without raw profiles."""
    pairs = {}
    for row in subject_games(rows):
        key = row["map"], row["right"]
        legs = pairs.setdefault(key, {})
        if row["leg"] in legs:
            raise ValueError("Repeated leg")
        legs[row["leg"]] = row["score"]
    if len(pairs) != 14 or any(set(legs) != {1, 2} for legs in pairs.values()):
        raise ValueError("Incomplete subject round")
    return [dict(map=m, opponent=o, scores=[legs[1], legs[2]])
            for (m, o), legs in sorted(pairs.items())]


def scoring_games(data, reference=None):
    """Expand a compact 28-game result. Historical 112-game files retain their meaning."""
    if "reference_sha256" not in data:
        return data["games"]
    ref = reference if reference is not None else load_reference()
    if (data["reference_sha256"] != ref["sha256"] or data["model"] != ref["model"]
            or data["reference_games"] != len(ref["games"]) or data["reference"] != REFERENCE.name
            or not compatible(ref, data["settings"])):
        raise ValueError("Unknown reference, game settings or model")
    from run_elo import check_game, game_key, schedule
    keys = [key for key, _ in schedule(data["settings"]["bots"]) if key[1] == "TRAGEDY"]
    if [game_key(g) for g in data["games"]] != keys:
        raise ValueError("Expected one fresh, complete TRAGEDY schedule")
    for key, game in zip(keys, data["games"]):
        check_game(key, game)
    return ref["games"] + data["games"]


def published_league(settings, date, archive, games, reference):
    from run_elo import standings
    data = dict(settings=settings, date=date, tragedy_sha256=archive,
                reference=REFERENCE.name, reference_sha256=reference["sha256"],
                reference_games=len(reference["games"]), model=reference["model"], games=games)
    all_games = scoring_games(data, reference)
    data["ratings"] = standings(settings["bots"], all_games)
    data["ratings_by_map"] = {
        m["map"]: standings(settings["bots"], [g for g in all_games if g["map"] == m["map"]])
        for m in settings["maps"]
    }
    return data

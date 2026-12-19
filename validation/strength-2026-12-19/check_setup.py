"""Verify the recorded initial rules for both practice players in every diagnostic segment."""
from collections import Counter, defaultdict
from verify import require, table


def main():
    segments = defaultdict(dict)
    counts, retired, observed = Counter(), Counter(), Counter()
    for r in table("practice_setup.csv"):
        key = r["trial"], int(r["segment"])
        slot = int(r["slot"])
        require(slot in (1, 2) and slot not in segments[key], "Duplicate setup")
        require(len(bytes.fromhex(r["raw_sha256"])) == 32, "Invalid source log digest")
        tech = set(r["completed"].split())
        require(len(tech) == int(r["count"]) > 0, "Missing completed topic")
        require("R-Wpn-MG-Damage01" in tech and int(r["heavy_damage"]) > 17, "Base weapon unchanged")
        if "R-Wpn-MG-Damage02" in tech:
            require(int(r["light_damage"]) >= 16, "Early gun damage")
        if "R-Wpn-MG-Damage03" in tech:
            expected = 37 if "R-Wpn-MG-Damage04" in tech else 32
            require(int(r["heavy_damage"]) == expected, "Heavy gun damage")
        if key[0].startswith("retrofit"):
            def level(family, values):
                return values[sum(t in tech for t in family)]
            rate = level(["R-Wpn-Rocket-ROF01", "R-Wpn-Rocket-ROF02"], [16000, 13600, 11200])
            damage = level(["R-Wpn-Rocket-Damage04", "R-Wpn-Rocket-Damage05"], [186, 213, 240])
            pause = 434 if "R-Wpn-MG-ROF02" in tech else 560
            armor = 19 if "R-Vehicle-Metals03" in tech else 16
            require((int(r["rocket_reload_ms"]), int(r["rocket_damage"])) == (rate, damage), "Rocket rules")
            require((int(r["gun_pause_ms"]), int(r["armor"])) == (pause, armor), "Gun or armor rules")
        segments[key][slot] = r
    for (name, seq), pair in segments.items():
        require(set(pair) == {1, 2}, "Missing player setup")
        for field in ("raw_sha256", "rounds"):
            require(pair[1][field] == pair[2][field], "Setup mismatch")
        if not name.startswith("retrofit"):
            require(pair[1]["completed"] == pair[2]["completed"], "Unequal upgrades")
        counts[name] += int(pair[1]["rounds"])
    for row in table("excluded_practice.csv"):
        name = row["trial"]
        require(name not in counts and len(bytes.fromhex(row["raw_sha256"])) == 32, "Excluded setup")
        retired[name.replace("0", "1", 1)] += int(row["rounds"])
    for filename in ("formations.csv", "upgrades.csv", "defenses.csv"):
        observed.update(r["drill"] for r in table(filename))
    require(retired == counts == observed, "Incomplete replacement or unexpected practice results")
    print(f"{sum(counts.values())} setup-verified trials across {len(segments)} segments")
    print(f"{sum(retired.values())} earlier trials excluded")


if __name__ == "__main__":
    main()

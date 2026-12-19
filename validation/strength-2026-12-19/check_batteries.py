"""Verify tactical exercises against two mixed formations and an early twin screen."""
from collections import Counter, defaultdict
import json
from statistics import mean

from verify import ROOT, require, table


def load_costs():
    base = ROOT / "research/upstream/4.7.0/data/mp/stats"
    def read(name):
        return json.loads((base / (name + ".json")).read_bytes())
    body, propulsion, weapons = read("body"), read("propulsion"), read("weapons")
    prices = {}
    for entry in table("battery_costs.csv"):
        key = entry["code"]
        require(key not in prices and len(key) == 1, "Duplicate or ambiguous unit code")
        hull = body[entry["body"]]["buildPower"]
        prop = propulsion[entry["propulsion"]]["buildPower"]
        weapon = weapons[entry["turret"]]["buildPower"]
        price = hull + (hull * prop) // 100 + weapon
        require(int(entry["cost"]) == price, "Template price")
        prices[key] = price
    return prices


def check():
    prices = load_costs()
    groups, receipts = defaultdict(dict), {}
    for entry in table("batteries.csv"):
        key = entry["trial"], entry["variant"], int(entry["formation"]), int(entry["trial_slot"])
        slot = int(entry["slot"])
        require(key[3] in (1, 2) and slot in (1, 2) and slot not in groups[key], "Duplicate slot")
        require(1 <= key[2] <= 3, "Formation out of range")
        receipt = (key[0], entry["segment"])
        digest = entry["log_sha256"]
        require(receipts.setdefault(receipt, digest) == digest and len(bytes.fromhex(digest)) == 32,
                "Invalid log digest")
        require(sum(prices[k] for k in entry["team"]) == int(entry["cost"]), "Formation price")
        upgrades = set(entry["completed"].split())
        dmg = sum(k.startswith("R-Wpn-MG-Damage") for k in upgrades)
        require(int(entry["hmg"]) == {2: 27, 3: 32, 4: 37}[dmg], "Heavy machine gun strength")
        require(int(entry["hmg_ms"]) == (560 if "R-Wpn-MG-ROF01" in upgrades else 700), "Fire cycle")
        armor = "R-Vehicle-Metals01" in upgrades
        require(int(entry["armor"]) == (13 if armor else 10), "Viper armor")
        require(int(entry["medium_armor"]) == (20 if armor else 15), "Cobra armor")
        require(int(entry["hit_point_pct"]) == (130 if armor else 100), "Hull durability")
        rockets = "R-Wpn-Rocket-Damage02" in upgrades
        require(int(entry["pod"]) == (34 if rockets else 22), "Pod damage")
        require(int(entry["array"]) == (45 if rockets else 29), "Array damage")
        if key[0] == "ground77":
            shell = "R-Cyborg-Metals01" in upgrades
            require(int(entry["cyborg_armor"]) == (17 if shell else 12), "Infantry armor")
            require(int(entry["cyborg_pct"]) == (135 if shell else 100), "Infantry hull")
            require(int(entry["cyborg_gun"]) == {2: 18, 3: 21}[dmg], "Cyborg chaingun")
            shells = "R-Wpn-Cannon-Damage01" in upgrades
            require(int(entry["cyborg_heavy"]) == (50 if shells else 40), "Heavy gunner")
        require(0 < int(entry["fired"]) <= len(entry["team"]), "Missing engagement")
        require(0 <= int(entry["alive"]) <= len(entry["team"]), "Impossible survivor count")
        require(0 <= float(entry["residual"]) <= int(entry["cost"]), "Impossible residual value")
        groups[key][slot] = entry
    require(Counter(k[0] for k in groups) == {"array67": 72, "mix73": 72, "ground77": 72},
            "Incomplete study")
    require(len(receipts) == len(set(receipts.values())) == 72, "Repeated or incomplete segments")
    totals, baseline, rosters = defaultdict(list), {}, {}
    for key, pair in groups.items():
        name, variant, formation, trial = key
        a, b = pair[trial], pair[3-trial]
        require(a["duration_ms"] == b["duration_ms"] and 0 < int(a["duration_ms"]) <= 100000,
                "Duration")
        require(abs(int(a["cost"])/int(b["cost"]) - 1) < 0.04, "Unbalanced prices")
        for key_name, entry in [(variant, a), ("opponent", b)]:
            roster = entry["team"]
            setup = (roster, entry["completed"])
            first, tech = rosters.setdefault((name, key_name, formation), setup)
            require((first, tech) == setup, "Side swap changed the lineup")
        enemy = b["team"], b["completed"], b["cost"]
        require(enemy == baseline.setdefault((name, formation), enemy), "Opponent not held constant")
        reverse = groups[name, variant, formation, 3-trial]
        for field in ("team", "cost", "completed"):
            require(a[field] == reverse[3-trial][field] and b[field] == reverse[trial][field],
                    "Missing reversed setup")
        totals[name, variant].append(float(a["residual"])-float(b["residual"]))
    for (name, variant, formation), (roster, tech) in rosters.items():
        first, studies = rosters[name, variant, 1]
        rotation = (3 * (formation - 1)) % len(first)
        require(first[rotation:] + first[:rotation] == roster and tech == studies, "Lineup rotation")
    print("Drill     Variant          N     Higher   Mean residual margin")
    for (name, variant), results in sorted(totals.items()):
        require(len(results) == 6, "Missing a formation or side")
        print(f"{name:10}{variant:16}{len(results):2}   {sum(v > 0 for v in results):5}   {mean(results):+10.2f}")
    print(f"{len(groups)} exercises across {len(receipts)} verified logs")


if __name__ == "__main__":
    check()

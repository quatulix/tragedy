"""Check the separate release scenarios and report engine outcomes, without fitting Elo."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from verify import require, table, HERE, ROOT


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    data = json.loads((HERE / "coverage.json").read_bytes())
    ref = json.loads((HERE / "reference.json").read_bytes())
    require(data["engine"] == ref["settings"]["engine_sha256"], "Unexpected game executable")
    require(data["script"] == digest(ROOT / "tools/run_release_suite.py"), "Original suite changed")
    require(data["phase"] == "coverage" and data["pairs"] == 1, "Wrong release phase")
    require(data["limit_minutes"] == 30 and data["difficulty"] == "Medium", "Wrong settings")
    roster = {r["build"]: r["sha256"] for r in table("candidates.csv")}
    conditions = {"rush-ffa-mixed-TRAGEDY", "bloat-teams-mixed-TRAGEDY",
                  "highground-nb_generic-TRAGEDY", "startup-t2-FishBot_v0_5_3-TRAGEDY",
                  "ntw-PeacemakerAI-TRAGEDY"}
    wanted = {(s, n) for s in conditions for n in (1, 2)}
    configs = {}
    packages = {}
    observations = {}
    for build, group in data["builds"].items():
        require(group["packages"]["TRAGEDY.wz"] == roster[build], "Package mismatch")
        for mod, sha in group["packages"].items():
            if mod != "TRAGEDY.wz":
                require(packages.setdefault(mod, sha) == sha, "Opponent package mismatch")
        records = group["records"]
        require(group["valid"] == len(records) == 10 and not group["failures"], "Incomplete coverage")
        require({(r["scenario"], r["game"]) for r in records} == wanted, "Missing scenario")
        require(len({(r["scenario"], r["position"]) for r in records}) == 10, "Unswapped start")
        require(Counter(r["self_outcome"] for r in records) == group["outcomes"], "Outcome mismatch")
        pairs = {}
        for r in records:
            key = (r["scenario"], r["game"])
            config = (r["scenario_sha256"], r["position"], r["scripts"])
            require(configs.setdefault(key, config) == config, "Unequal configuration")
            require(r["scripts"].count("tragedy.js") == 1, "Missing standard bot")
            require(0 < r["gestures"] and 0 < r["second"] <= 10 and 0 < r["minute"] <= 300,
                    "Input count out of range")
            require(r["self_outcome"] in ("winner", "contender", "loser"), "Unexpected outcome")
            if r["self_outcome"] == "contender":
                require(r["status"] == "game_timeout", "Unresolved without timeout")
            if r["status"] == "host_eliminated":
                require(r["self_outcome"] == "loser", "Unexpected host label")
            pairs[key] = r["self_outcome"]
        observations[build] = pairs
        print(build, group["outcomes"], "technical failures", len(group["failures"]))
    require(set(observations) == {"origin", "quay"}, "Wrong coverage packages")
    for s in sorted(conditions):
        print(s, *[" / ".join(observations[t][s, n] for n in (1, 2)) for t in ("origin", "quay")])


if __name__ == "__main__":
    check()

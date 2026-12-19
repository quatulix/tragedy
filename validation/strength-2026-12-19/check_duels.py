"""Recompute the separate direct comparisons in direct.csv, checking both players."""
from collections import Counter, defaultdict
from itertools import product

from verify import check_game, require, table


def read_duels(rows, builds):
    by_name = defaultdict(dict)
    seeds, digests = set(), set()
    subjects = {}
    for row in rows:
        batch, level, rep = row["batch"], row["map"], int(row["round"])
        names = row["baseline"], row["build"]
        require(set(names) <= builds and len(set(names)) == 2, "Unexpected subjects")
        require(names == subjects.setdefault(batch, names), f"Mixed subjects in {batch}")
        slot, pos = int(row["candidate_slot"]), int(row["candidate_position"])
        require(slot in (1, 2) and pos in (1, 2) and rep > 0, "Invalid duel")
        key = rep, level, slot, pos
        require(key not in by_name[batch], f"Repeated fixture in {batch}")
        token = batch, level, slot, pos, int(row["seed"])
        require(token not in seeds, f"Repeated seed for {token}")
        seeds.add(token)
        for column in ("game_log_sha256", "new_inputs_sha256", "old_inputs_sha256"):
            digest = row[column]
            require(len(bytes.fromhex(digest)) == 32 and digest not in digests, "Duplicate or invalid log")
            digests.add(digest)

        def player(which, seat):
            second = int(row[which + "_peak_1s"])
            minute = int(row[which + "_peak_60s"])
            gestures = int(row[which + "_inputs"])
            require(0 < second <= 10 and second <= minute <= min(300, gestures), "Duel input limits")
            return dict(outcome=row[which + "_outcome"], position=seat,
                        audit=dict(peak_second=second, peak_minute=minute))

        # Canonicalize the candidate as the left player for the project scorer.
        points = float(row["points"])
        game = dict(map=level, left="TRAGEDY", right="Previous", leg=pos, score=points,
                    status=row["result"], seconds=float(row["seconds"]),
                    players=[player("new", pos), player("old", 3-pos)])
        check_game((level, "TRAGEDY", "Previous", pos), game)
        by_name[batch][key] = points

    for batch, data in by_name.items():
        levels = {k[1] for k in data}
        rounds = max(k[0] for k in data)
        expected = set(product(range(1, rounds+1), levels, (1, 2), (1, 2)))
        require(expected == set(data), f"Missing slot or starting position in {batch}")
    return by_name, subjects


def describe(data):
    counts = Counter(data)
    scores = sum(data)
    return (f"{scores:5.1f}/{len(data)} points, {100*scores/len(data):4.1f}%, "
            f"{counts[1]} wins {counts[0.5]} draws {counts[0]} losses")


def main():
    builds = {row["build"] for row in table("candidates.csv")}
    batches, subjects = read_duels(table("direct.csv"), builds)
    for name in sorted(batches):
        data = batches[name]
        old, new = subjects[name]
        print(f"{name} ({new} vs {old})", describe(list(data.values())))
        for level in sorted({k[1] for k in data}):
            print(f"  {level:16}", describe([v for k, v in data.items() if k[1] == level]))


if __name__ == "__main__":
    main()

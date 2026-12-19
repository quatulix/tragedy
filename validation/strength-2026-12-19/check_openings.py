"""Recompute the stopped diagnostic panels. None of these rows are scored."""
from collections import defaultdict
import json
from verify import HERE, read_baseline, require, table

COUNTS = ("combatants", "trucks", "derricks", "factories", "labs", "generators",
          "inputs_at_frame", "failed_build_commands")


def integer(value, low=0):
    number = int(value)
    require(number >= low and str(number) == value, "Invalid counter")
    return number


def verify(records, comparisons, plan, index, available, engine, scored):
    """Check all short games against archived programs, positions and sample times."""
    groups = defaultdict(dict)
    seen = set()
    traces = {}
    schedules = plan["schedules"]
    for tag, digest in plan["instrumented"].items():
        require(tag not in index, "A diagnostic player is also a candidate")
        index[tag] = digest
    for row in records:
        name, tag = row["batch"], row["build"]
        require(name in schedules and tag in index, "Unknown diagnostic")
        scheme = schedules[name]
        require(tag in scheme["arms"] and row["reference"] == scheme["arms"][0], "Program list")
        require(index[tag] == row["archive_sha256"] and row["matches_archive"] == "1", "Archive")
        require(row["observer_sha256"] == scheme["observer"] and row["engine_sha256"] == engine, "Setup")
        fixture = row["map"], "TRAGEDY", row["opponent"], integer(row["position"], 1)
        require(fixture in available, "Unexpected test fixture")
        block = groups[name, tag]
        require(fixture not in block, "Repeated diagnostic game")
        block[fixture] = row
        integer(row["seed"])
        for column in ("journal_sha256", "field_sha256"):
            digest = row[column]
            require(len(bytes.fromhex(digest)) == 32 and digest not in seen and digest not in scored,
                    "Duplicate or invalid diagnostic trace")
            seen.add(digest)
        traces[row["journal_sha256"]] = row
        for key in COUNTS:
            integer(row[key])
        stop = integer(row["cutoff_s"], 1)
        require(stop == scheme["cutoff"], "Sample time")
        for key in ("first_factory_order_s", "first_production_order_s", "first_research_order_s"):
            require(not row[key] or 0 < float(row[key]) <= stop+0.002, "Order beyond sample")
        lost = int(row["natural_loss"])
        require(lost in (0, 1), "Natural result")
        end = integer(row["end_ms"])
        if lost:
            require((name, tag, fixture, end) == ("early92", "graduate", ("Gamma", "TRAGEDY", "Cobra", 1), 855002),
                    "Unexpected natural result")
        else:
            require(end == scheme["planned"]*1000+1202, "Unplanned simulation end")
        require(stop*1000 < end, "Absent final sample")
        require(0 < integer(row["peak_second"]) <= 10 and
                int(row["peak_second"]) <= integer(row["peak_minute"]) <= 300, "Input peak")
        require(0 < int(row["inputs_at_frame"]) <= integer(row["inputs_at_stop"]), "Inputs beyond game")
    expected = {(name, tag) for name, scheme in schedules.items() for tag in scheme["arms"]}
    require(expected == set(groups), "Incomplete diagnostic schedule")
    require(sum(int(row["natural_loss"]) for row in records) == 1, "Missing early defeat")
    for result in comparisons:
        name, tag = result["batch"], result["build"]
        require((name, tag) in expected, "Extra comparison")
        expected.remove((name, tag))
        scheme = schedules[name]
        base = scheme["arms"][0]
        require(result["reference"] == base and int(result["cutoff_s"]) == scheme["cutoff"], "Wrong control")
        cases = {tuple(case) for case in scheme["fixtures"]}
        before, after = groups[name, base], groups[name, tag]
        require(set(before) == set(after) == cases and len(cases) == integer(result["n"]), "Missing matched case")
        common = sum(before[k]["seed"] == after[k]["seed"] for k in cases)
        require(common == integer(result["same_seed"]), "Seed match")
        for column in COUNTS:
            a = sum(int(before[k][column]) for k in cases)
            b = sum(int(after[k][column]) for k in cases)
            require(integer(result[column]) == b and int(result[column+"_delta"]) == b-a, "Incorrect total")
    require(not expected, "Missing comparison")
    return traces


def check():
    reference, order, _ = read_baseline()
    scored = {row["inputs_sha256"] for row in table("matches.csv")}
    index = {row["build"]: row["sha256"] for row in table("candidates.csv")}
    data = table("diagnostics.csv")
    script = json.loads((HERE / "diagnostics.json").read_bytes())
    summary = table("diagnostic_totals.csv")
    traces = verify(data, summary, script, index, set(order), reference["settings"]["engine_sha256"], scored)
    for row in table("measured_openings.csv"):
        key = row["inputs_sha256"]
        require(key in traces, "Missing detailed sample")
        for a, b in (("batch", "batch"), ("build", "build"), ("sampled_s", "cutoff_s"),
                     ("inputs_at_sample", "inputs_at_frame"), ("surviving", "combatants"), ("wells", "derricks")):
            require(row[a] == traces[key][b], "Different sample or counter")
    print(f'{len(script["schedules"])} stopped panels, {len(summary)} arms, {len(data)} games')


if __name__ == "__main__":
    check()

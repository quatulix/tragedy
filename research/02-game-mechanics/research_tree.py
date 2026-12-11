"""Look up research prerequisites in the local multiplayer data."""

import argparse
import json
from graphlib import TopologicalSorter
from pathlib import Path


RESEARCH_DATA = (
    Path(__file__).resolve().parents[1]
    / "upstream/4.7.0/data/mp/stats/research.json"
)


def research_plan(topics, targets, completed):
    """Return pending research topics in dependency order."""
    graph = {}
    pending = list(targets)
    while pending:
        topic = pending.pop()
        if topic in completed or topic in graph:
            continue
        prerequisites = [p for p in topics[topic].get("requiredResearch", []) if p not in completed]
        graph[topic] = prerequisites
        pending.extend(prerequisites)
    return list(TopologicalSorter(graph).static_order())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="+", help="one or more research IDs")
    parser.add_argument(
        "--completed", nargs="+", default=[], metavar="ID",
        help="research already completed, including all its prerequisites",
    )
    args = parser.parse_args()
    topics = json.loads(RESEARCH_DATA.read_text(encoding="utf-8"))
    unknown = (set(args.target) | set(args.completed)) - topics.keys()
    if unknown:
        parser.error("Unknown research ID(s): " + ", ".join(sorted(unknown)))

    completed = set(research_plan(topics, args.completed, set()))
    plan = research_plan(topics, args.target, completed)
    print(f"{'Research':38} {'Power':>6} {'Points':>7}  Other requirements")
    for topic in plan:
        data = topics[topic]
        requirements = list(data.get("requiredStructures", []))
        if "disabledWhen" in data:
            requirements.append(f"disabledWhen={data['disabledWhen']}")
        print(f"{topic:38} {data.get('researchPower', 0):6} "
              f"{data['researchPoints']:7}  {', '.join(requirements)}")
    power = sum(topics[t].get("researchPower", 0) for t in plan)
    points = sum(topics[t]["researchPoints"] for t in plan)
    print(f"{len(plan)} topics, {power} power, {points} research points")


if __name__ == "__main__":
    main()

"""Recompute the human input limits from the AI's per-gesture journal."""

from collections import Counter, deque
import json


def audit_direct(path, slot):
    """Count accepted direct orders, independently of the human gesture audit."""
    last = -1
    actors = set()
    commands = rejected = peak_tick = batch = 0
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith(("TRORDERERROR ", "TRGEST ")):
                raise ValueError(f"{path.name}: unexpected dispatcher event: {line.strip()}")
            if not line.startswith("TRDIRECT "):
                continue
            row = json.loads(line[9:])
            if row["player"] != slot or row["t"] < last or type(row["result"]) is not bool:
                raise ValueError(f"{path.name}: invalid direct order")
            if row["t"] != last:
                actors.clear()
                batch = 0
                last = row["t"]
            if not row["result"]:
                rejected += 1
                continue
            ids = row["actors"]
            if not ids or len(set(ids)) != len(ids) or actors.intersection(ids):
                raise ValueError(f"{path.name}: conflicting orders at {last}")
            actors.update(ids)
            commands += 1
            batch += 1
            peak_tick = max(peak_tick, batch)
    if not commands:
        raise ValueError(f"{path.name}: missing direct orders")
    return {"commands": commands, "rejected": rejected, "peak_tick": peak_tick}


class PurchaseAudit:
    """Verify menu sequences in numbered transactions, including rejected commands."""

    panels = {"build": "construction", "produce": "production", "research": "research"}

    def __init__(self, require_actions=False):
        self.numbered = True if require_actions else None
        self.action = 0
        self.closed = False
        self.attempts = Counter()
        self.menus = Counter()

    def observe(self, row):
        numbered = "action" in row
        if self.numbered is None:
            self.numbered = numbered
        if numbered != self.numbered:
            raise ValueError("Missing or inconsistent input transaction numbers")
        # Older archives report timing but cannot distinguish cancelled
        # transactions from immediate retries of the same key.
        if not numbered:
            return
        action = row["action"]
        if type(action) is not int or action <= 0 or action < self.action:
            raise ValueError("Invalid input transaction number")
        kind, step = row.get("kind"), row.get("step")
        identity = kind, row.get("key"), row.get("actors")
        if action != self.action:
            self.action, self.identity, self.closed = action, identity, False
            self.menu, self.icon = False, False
        if self.closed or identity != self.identity:
            raise ValueError(f"Changed or reused input transaction {action}")
        if step == "panel":
            if kind not in self.panels or self.menu or row.get("panel") != self.panels[kind]:
                raise ValueError(f"Invalid purchase menu in transaction {action}")
            self.menu = True
            self.menus[kind] += 1
        if step == "building-symbol":
            if kind != "build" or not self.menu or self.icon:
                raise ValueError(f"Invalid construction icon in transaction {action}")
            self.icon = True
        if step == "command" and kind in self.panels:
            if not self.menu or (kind == "build" and not self.icon):
                raise ValueError(f"Unpaid {kind} steps in transaction {action}")
            self.attempts[kind] += 1
        if step == "command" or step == "cancel-drag" or row.get("result") is not None:
            self.closed = True


def audit_inputs(path, *, require_actions=False):
    purchases = PurchaseAudit(require_actions)
    history = deque()
    last = -60000
    fatigue_until = 0
    peak_second = peak_minute = total = new_contacts = 0
    successes, rejected = Counter(), Counter()
    peak_droids = peak_oil = states = 0
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith("TRORDERERROR "):
                raise ValueError(line.strip())
            if line.startswith("TRSTATE "):
                s = json.loads(line[8:])
                states += 1
                peak_droids = max(peak_droids, s["droids"])
                peak_oil = max(peak_oil, s["oil"])
                new_contacts = max(new_contacts, s["visible"])
            if not line.startswith("TRGEST "):
                continue
            row = json.loads(line[7:])
            purchases.observe(row)
            t = row["t"]
            if t - last < (400 if t < fatigue_until else 100):
                raise ValueError(f"{path.name}: input spacing violation at {t}")
            while history and history[0] <= t - 60000:
                history.popleft()
            history.append(t)
            n1 = sum(s > t - 1000 for s in reversed(history))
            n2 = sum(s > t - 2000 for s in reversed(history))
            if n1 > 10 or len(history) > 300 or n1 != row["n1"] or len(history) != row["n60"]:
                raise ValueError(f"{path.name}: rolling input window mismatch at {t}")
            if n1 >= 10 or n2 >= 15:
                fatigue_until = max(fatigue_until, t + 2000)
            if row["fatigueUntil"] != fatigue_until:
                raise ValueError(f"{path.name}: fatigue mismatch at {t}")
            last = t
            total += 1
            peak_second = max(peak_second, n1)
            peak_minute = max(peak_minute, len(history))
            if row["result"] is True:
                successes[row["kind"]] += 1
            elif row["result"] is False:
                rejected[row["kind"]] += 1
    if not states or not total:
        raise ValueError(f"{path.name}: missing activity journal")
    return {"gestures": total, "peak_second": peak_second, "peak_minute": peak_minute,
            "accepted": dict(successes), "rejected": dict(rejected), "peak_droids": peak_droids,
            "known_oil": peak_oil, "peak_visible_contacts": new_contacts}

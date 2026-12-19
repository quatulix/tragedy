// Only own state and evidence supplied by the perception adapter enter the economy.
var trLedger = { orders: {}, retry: {}, failures: {}, factoryUse: {}, scouts: {}, explored: {}, ownedOil: {}, lostOil: {} };
const TR_ECON_YARD = typeof TR_STYLE!=="undefined" && TR_STYLE==="opening" && !TR_FIXED;
const TR_ECON_GROWTH = typeof TR_STYLE!=="undefined" && TR_STYLE==="growth" && !TR_FIXED;

// 4.7.0 charges an entire order at its first positive work tick. P-Q also
// falls by the full price when a request enters the engine queue, and is
// unchanged when a queued request is subsequently paid. Income only reduces
// the observed fall. Keep each actor/plot claim until completion regardless.
function trEconomyFunds(view) {
    const balance = view.power - view.queued;
    const pending = trEconOrders().filter(o => o.sent && o.cost);
    const total = pending.reduce((sum,o) => sum + o.cost, 0);
    // Each observed drop is a lower bound on new charges since the last
    // sample. Keep the corresponding upper bound on outstanding purchases
    // across deposits and later submissions. Start conservatively on load.
    const drop = Math.max(0, trLedger.funds - balance);
    const remaining = trLedger.outstanding - drop;
    const bound = Number.isFinite(remaining) ? Math.min(total, Math.max(0, remaining)) : total;
    trLedger.funds = balance;
    let unresolved = 0;
    for (const order of pending) {
        // Only a whole price larger than the bound is impossible to owe.
        // If either of two equal orders could be unpaid, reserve both.
        if (order.cost <= bound) {
            unresolved += order.cost;
            continue;
        }
        order.settlement = "engine-power";
        order.cost = 0;
    }
    trLedger.outstanding = Math.min(unresolved, bound);
}

function trEconDistance(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); }
function trEconRouteOpen(view, truck, point, coreWork) {
    // Keep local construction possible while the base is under pressure.
    if (coreWork && trEconDistance(view.home,point)<=8 && trEconDistance(view.home,truck)<=8 &&
            trEconDistance(truck,point)<=8) return true;
    return typeof trRouteRisk!=="function" || trRouteRisk(view,truck,point)<0.5;
}
function trEconOrders() { return Object.values(trLedger.orders); }
function trEconHeld(actor) { return trEconOrders().some(o => o.actor === actor || (o.spread && o.spread.includes(actor))); }
function trEconBudget(view) {
    return Math.max(0, view.power - view.queued - trEconOrders().reduce((sum, o) => sum + o.cost, 0));
}
function trEconBuildingKind(stat) {
    const kinds = {A0LightFactory: FACTORY, A0CyborgFactory: CYBORG_FACTORY, A0ResearchFacility: RESEARCH_LAB, A0CommandCentre: HQ,
        A0PowerGenerator: POWER_GEN, A0ResourceExtractor: RESOURCE_EXTRACTOR,
        A0VTolFactory1: VTOL_FACTORY, A0RepairCentre3: REPAIR_FACILITY, A0VtolPad: REARM_PAD,
        GuardTower1: DEFENSE, "Sys-SensoTower01": DEFENSE, "AASite-QuadMg1": DEFENSE};
    return kinds[stat];
}
function trEconAt(view, order) {
    return view.structs.find(s => s.x === order.x && s.y === order.y
        && (order.module || s.stattype === trEconBuildingKind(order.stat)));
}
function trEconRelease(order, now, failed) {
    if (failed) {
        const previous=trLedger.failures[order.key];
        const count=previous && now-previous.time<120000 ? previous.count+1 : 1;
        trLedger.failures[order.key]={time:now,count:count};
        trLedger.retry[order.key]=now+(order.kind==="build" ? Math.min(90000,10000*count*count) : 2000);
        if (order.spread) {
            // A paid move can be accepted while the stack remains wedged.
            // Change direction before spending more inputs on the same pair.
            const recent=count>1 && previous.targets ? previous.targets.slice(-3) : [];
            if (order.sent) recent.push({x:order.x,y:order.y});
            trLedger.failures[order.key].targets=recent;
            trLedger.retry[order.key]=now+Math.min(60000,2000*count*count);
        }
    } else if (order.sent) delete trLedger.failures[order.key];
    delete trLedger.orders[order.key];
}
function trEconomyOrder(intent, ok) {
    const order = trLedger.orders[intent.key];
    if (!order) return;
    // Count distinct paid placement failures, never cancelled orders or
    // guesses about the terrain that caused the failure.
    if ((TR_ECON_YARD || TR_ECON_GROWTH) && order.stat==="A0LightFactory" && order.lastTick<60000 && !trLedger.yardDone) {
        if (ok) trLedger.yardDone=true;
        else if (intent.placementRejected) {
            const misses=trLedger.yardMisses || (trLedger.yardMisses={});
            misses[order.key]={x:order.x,y:order.y,time:order.lastTick};
        }
    }
    if (!ok) { trEconRelease(order, order.lastTick, true); return; }
    if (order.sent) return;
    if (order.cost && Number.isFinite(trLedger.outstanding)) trLedger.outstanding += order.cost;
    order.sent = true;
    order.progress = order.lastTick;
    if (order.survey && !order.standby) trLedger.explored[order.x + "," + order.y] = order.lastTick;
}
function trEconReconcile(view) {
    for (const k of Object.keys(trLedger.retry)) if (trLedger.retry[k] <= view.now) delete trLedger.retry[k];
    const oilNow = {};
    for (const s of view.structs) if (s.stattype === RESOURCE_EXTRACTOR) oilNow[s.x+","+s.y] = true;
    for (const k of Object.keys(trLedger.ownedOil)) if (!oilNow[k]) trLedger.lostOil[k] = view.now;
    trLedger.ownedOil = oilNow;
    for (const order of trEconOrders()) {
        order.lastTick = view.now;
        const unit = view.droids.find(d => d.id === order.actor);
        const building = view.structs.find(s => s.id === order.actor);
        if (!unit && !building) { trEconRelease(order, view.now, false); continue; }
        if (!order.sent) {
            if (view.now >= order.expires) trEconRelease(order, view.now, false);
            continue;
        }
        if (order.spread) {
            const together = view.droids.filter(d => order.spread.includes(d.id) && d.x===unit.x && d.y===unit.y);
            if (together.length < order.spread.length) trEconRelease(order, view.now, false);
            else if (view.now - order.progress > 5000) trEconRelease(order, view.now, true);
            continue;
        }
        if (order.kind === "research" && trHasResearch(order.stat)) {
            // The capability list refreshes every half second. Wait one refresh
            // before filling the newly free lab with an unrelated topic.
            if (TR_ECON_GROWTH && order.stat==="R-Wpn-MG-Damage01" && view.now<230000)
                trLedger.nextAmmo=view.now+500;
            trEconRelease(order, view.now, false); continue;
        }
        if (building && (order.kind === "produce" || order.kind === "research")) {
            if (!trIdle(building)) { order.busy = true; continue; }
            if (order.busy || view.now - order.progress > 2500) trEconRelease(order, view.now, false);
            continue;
        }
        // A stationary helper progresses with the selected foundation. A new
        // structure at the same coordinates is a different job.
        const site = order.kind === "help" ? view.structs.find(s => s.id === order.target) :
            order.kind === "build" && trEconAt(view, order);
        if (order.kind === "help" && !site) {
            trEconRelease(order, view.now, false); continue;
        }
        if (site && site.status === BUILT && (!order.module || site.modules > order.modulesBefore)) {
            trEconRelease(order, view.now, false); continue;
        }
        if (!unit) continue;
        const distance = trEconDistance(unit, order);
        if (distance + 0.5 < order.distance || (site && site.health > order.health)) {
            order.distance = distance;
            order.progress = view.now;
        }
        if (site) {
            if (order.kind==="build" && !order.module && site.status!==BUILT && order.health>=0 && site.health>order.health) {
                order.cost=0;
                order.settlement="construction-progress";
            }
            order.health = site.health;
        }
        if (order.survey) {
            if (order.outward && trEconOil(view,unit).some(o=>trEconDistance(unit,o)<14 &&
                    !trLedger.retry["economy/build/A0ResourceExtractor/"+o.x+"/"+o.y])) {
                trEconRelease(order,view.now,false);
                continue;
            }
            if (distance < 1.5) {
                if (!order.arrived) order.arrived = view.now;
                if ((order.yard && trKnownTile(order.x, order.y)) ||
                    view.now - order.arrived >= 2000) trEconRelease(order, view.now, false);
            } else if (view.now - order.progress > 8500) trEconRelease(order, view.now, true);
            continue;
        }
        if (view.now - order.progress > 12000) {
            // While a real construction order still works on a foundation its price stays reserved.
            if (site && site.status !== BUILT && unit.order === DORDER_BUILD && distance < 4) continue;
            trEconRelease(order, view.now, true);
        }
    }
}
function trEconSubmit(view, intent, actor, cost, extra) {
    if (trEconHeld(actor.id) || trLedger.orders[intent.key] || trLedger.retry[intent.key] > view.now
            || cost > trEconBudget(view)) return false;
    intent.actors = extra && extra.spread || [actor.id];
    intent.expires = view.now + 8000;
    trLedger.orders[intent.key] = Object.assign({key: intent.key, kind: intent.kind,
        actor: actor.id, stat: intent.stat, x: intent.x, y: intent.y, target: intent.target,
        progress: view.now, lastTick: view.now, created: view.now, expires: intent.expires,
        distance: Number.isFinite(intent.x) ? trEconDistance(actor, intent) : 0, health: -1,
        cost: cost, sent: false}, extra || {});
    if (trSubmit(intent) === false) {
        delete trLedger.orders[intent.key];
        return false;
    }
    return true;
}
function trEconCount(view, stat) {
    const kind = trEconBuildingKind(stat);
    return view.structs.filter(s => s.stattype === kind).length +
        trEconOrders().filter(o => o.kind === "build" && o.stat === stat && !trEconAt(view, o)).length;
}
function trEconOil(view, truck) {
    const choices = [];
    const generators=view.structs.filter(s=>s.stattype===POWER_GEN && s.status===BUILT);
    const derricks=trEconCount(view,"A0ResourceExtractor");
    const needCapacity=derricks>=4*generators.length;
    const upgraded=generators.some(s=>s.modules>0);
    // Baseline income per connected derrick; module and research improve the return.
    const rate=(0.55+(upgraded?0.28:0))*(trHasResearch("R-Struc-PowerModuleMk1")?1.25:1);
    for (const oil of view.oil) {
        if (trOilOccupied(view, oil.x, oil.y) || trEconOrders().some(o => o.kind === "build"
                && o.x === oil.x && o.y === oil.y)) continue;
        const danger = view.contacts.filter(c => c.kind === "droid" && c.role !== "truck"
            && trEconDistance(c, oil) < 10).length;
        const guards = view.droids.filter(d => d.weapons && d.weapons.length && trEconDistance(d, oil) < 9).length;
        const lost = trLedger.lostOil[oil.x + "," + oil.y];
        if (danger > guards || (lost !== undefined && view.now - lost < 60000 && guards === 0)) continue;
        // An exposed well under recent pressure needs enough local cover
        // before a constructor is sent back to it.
        const frontier=trEconDistance(view.home,oil)>=12;
        const lostRecently=lost!==undefined && view.now-lost<75000;
        const alarm=(view.alarms || []).some(a=>view.now-a.time<25000 && trEconDistance(a,oil)<=7);
        if (frontier && guards<2 && (lostRecently || alarm)) continue;
        if (!trEconRouteOpen(view,truck,oil)) continue;
        const travel = trEconDistance(truck, oil);
        // A nearby surveyor can interrupt its trip for a claim. A builder
        // already committed to construction cannot take on the same job.
        if (frontier && travel>12 && view.droids.some(d=>trEconTruck(d) && d.health>=55 &&
                trEconDistance(d,oil)<travel-8 && trEconRouteOpen(view,d,oil) && (!trEconHeld(d.id) ||
                    trEconOrders().some(o=>o.actor===d.id && o.outward)))) continue;
        const workSeconds = 10 + travel/1.2 + (needCapacity?20:0);
        const escortCost = danger*6 + (danger ? 0.3*trEconDistance(view.home,oil) : 0);
        const expectedNet = Math.max(0,90-workSeconds)*rate - (needCapacity?12.5:0) - escortCost;
        const fresh = view.reconFreeOil && view.reconFreeOil.x===oil.x && view.reconFreeOil.y===oil.y;
        const score = -expectedNet + 0.10*travel - (fresh ? 8 : 0);
        choices.push({x: oil.x, y: oil.y, score: score});
    }
    return choices.sort((a, b) => a.score - b.score || a.x-b.x || a.y-b.y);
}
function trEconTargets(view, strategy) {
    const needs = strategy.needs || {};
    const threat = needs.defense || 0, tank = needs.antiTank || 0, air = needs.antiAir || 0;
    const oils = view.structs.filter(s => s.stattype === RESOURCE_EXTRACTOR && s.status === BUILT).length;
    // Give the second lab its own branch while the first finishes mobility.
    const parallel = oils >= 3 && threat < 0.65 &&
        view.structs.filter(s => s.stattype === RESEARCH_LAB && s.status === BUILT).length >= 2;
    const goals = [
        ["R-Wpn-MG1Mk1",1], ["R-Struc-PowerModuleMk1",parallel ? 0.975 : (oils >= 4 ? 0.85 : 0.62)],
        ["R-Wpn-MG2Mk1",parallel ? 0.97 : 0.91], ["R-Wpn-Rocket05-MiniPod",0.77 + tank * 0.17],
        ["R-Vehicle-Prop-Halftracks",0.74], ["R-Wpn-MG3Mk1",parallel ? 0.956 : 0.78 + (needs.antiCyborg || 0)*0.14],
        ["R-Struc-Factory-Module",0.69], ["R-Vehicle-Body05",0.68],
        ["R-Wpn-Rocket01-LtAT",0.65 + tank*0.26], ["R-Vehicle-Metals01",parallel && view.droids.filter(trEconArmed).length>=8 ? 0.90 : 0.61 + Math.max(tank,threat)*0.17],
        ["R-Struc-Research-Module",0.56], ["R-Struc-Research-Upgrade01",0.55],
        ["R-Struc-Factory-Upgrade01",0.55], ["R-Wpn-MG4",0.53], ["R-Vehicle-Body09",0.50],
        ["R-Wpn-Rocket07-Tank-Killer",0.48+tank*0.12], ["R-Vehicle-Metals03",0.46],
        ["R-Vehicle-Prop-Tracks",0.47], ["R-Wpn-MG5",0.43]
    ];
    if (TR_ECON_OUTPOSTS && oils >= 4) goals.push(["R-Defense-Tower01",0.88+0.04*threat]);
    else if (threat > 0.65) goals.push(["R-Defense-Tower01",0.86]);
    if (air >= 0.42) goals.push(["R-Wpn-AAGun03",0.89+0.07*air],["R-Defense-AASite-QuadMg1",0.79]);
    if ((needs.siege || 0) >= 0.4) goals.push(["R-Wpn-Mortar01Lt",0.84],["R-Sys-Sensor-Turret01",0.86],["R-Wpn-Mortar3",0.62]);
    if ((needs.mobility || 0) >= 0.45) goals.push(["R-Vehicle-Prop-Hover",0.91]);
    if (view.droids.filter(d => d.health < 75).length >= 2 || oils >= 6) goals.push(["R-Struc-RepairFacility",0.72]);
    if (oils >= 8 && (needs.siege >= 0.5 || needs.mobility >= 0.6 || oils >= 12)) {
        goals.push(["R-Struc-VTOLPad",0.65],["R-Struc-VTOLFactory",0.67],["R-Vehicle-Prop-VTOL",0.66],["R-Wpn-Bomb01",0.64]);
    }
    // The first MG remains the opening priority; half-tracks materially improve
    // survival against common early fire while the opponent is being identified.
    if (view.now < 480000 && air < 0.7) goals.push(["R-Vehicle-Prop-Halftracks",0.985]);
    if (TR_ECON_GROWTH) {
        // Unlock the standard gun first. The first laboratory switches to
        // engineering and half-tracks while a second improves the first guns.
        const branches=[
            "R-Wpn-MG1Mk1","R-Sys-Engineering01","R-Vehicle-Prop-Halftracks",
            "R-Wpn-MG-Damage02","R-Struc-PowerModuleMk1","R-Wpn-MG2Mk1",
            "R-Struc-Factory-Module","R-Wpn-MG-Damage03","R-Vehicle-Body05",
            "R-Struc-Factory-Upgrade01","R-Struc-Research-Module","R-Wpn-MG3Mk1",
            "R-Struc-Research-Upgrade01","R-Wpn-Rocket05-MiniPod","R-Vehicle-Metals01",
            "R-Struc-Research-Upgrade03","R-Vehicle-Metals02","R-Wpn-MG4"
        ];
        for (const pair of goals) if (!pair[0].includes("AAGun") && !pair[0].includes("AASite"))
            pair[1]*=0.88;
        branches.forEach((topic,i)=>{
            const goal=goals.find(g=>g[0]===topic);
            if (goal) goal[1]=Math.max(1-i*0.006,goal[1]);
            else goals.push([topic,1-i*0.006]);
        });
    }
    return goals.sort((a,b) => b[1]-a[1]);
}
function trEconPaths(view, goals) {
    const available = {}, done = {}, byGoal = [];
    for (const t of view.techs) available[t.id] = t;
    for (const goal of goals) {
        const seen = {}, depth = {}, next = [];
        let power = 0;
        function visit(id) {
            if (!(id in done)) done[id] = trHasResearch(id);
            if (done[id]) return 0;
            if (seen[id]) return depth[id];
            seen[id] = true;
            const row = TR_ECON_RESEARCH[id];
            if (!row) return 0;
            power += row[0];
            let longest = 0;
            for (let i=2;i<row.length;i++) longest = Math.max(longest, visit(row[i]));
            if (available[id]) next.push(available[id]);
            depth[id] = longest + row[1];
            return depth[id];
        }
        const criticalPoints = visit(goal[0]);
        if (criticalPoints) byGoal.push({goal:goal[0], priority:goal[1], power:power, criticalPoints:criticalPoints, next:next});
    }
    return byGoal;
}
function trEconResearch(view, plans) {
    const labs = view.structs.filter(s => s.stattype === RESEARCH_LAB && trIdle(s) && !trEconHeld(s.id));
    if (!labs.length) return;
    if (view.now<trLedger.nextAmmo && !view.techs.some(t=>t.id==="R-Wpn-MG-Damage02")) return;
    const armed=view.droids.filter(trEconArmed).length;
    const reserve=armed>0 && armed<10 && trEconCount(view,"A0LightFactory")>0;
    for (const lab of labs) {
        let chosen = false;
        for (const plan of plans) {
            for (const topic of plan.next) {
                if (trEconOrders().some(o => o.kind === "research" && o.stat === topic.id)) continue;
                const keepForFactory = reserve && plan.priority<0.85 ? 60 : 0;
                if (trEconBudget(view)<topic.power+keepForFactory) continue;
                const key = "economy/research/" + lab.id + "/" + topic.id;
                chosen = trEconSubmit(view, {key:key,kind:"research",stat:topic.id,priority:0.65+plan.priority*0.18},lab,topic.power);
                if (chosen) break;
            }
            if (chosen) break;
        }
    }
}

// A cheap unrelated topic can occupy the second lab for longer than it
// takes to earn the difference. Protect its next short, available step
// briefly. A busy lab, an unfunded base or an emergency ends the wait.
function trEconNextUpgrade(view,strategy) {
    if (!TR_ECON_GROWTH || view.now>=475000 || (strategy.needs.defense || 0)>=0.6 ||
            !view.structs.some(s=>s.stattype===RESEARCH_LAB && trIdle(s) && !trEconHeld(s.id))) return false;
    const pending=trEconOrders();
    const priority=["R-Wpn-MG1Mk1","R-Wpn-MG-Damage01","R-Sys-Engineering01",
        "R-Vehicle-Prop-Halftracks","R-Wpn-MG-Damage02","R-Vehicle-Engine01","R-Struc-PowerModuleMk1","R-Wpn-MG2Mk1"];
    const choices=[];
    for (const id of priority) {
        const topic=view.techs.find(t=>t.id===id);
        if (!topic || pending.some(o=>o.kind==="research" && o.stat===id)) continue;
        choices.push({goal:id,priority:1,next:[topic]});
    }
    if (!choices.length) return false;
    trEconResearch(view,choices);
    if (!view.structs.some(s=>s.stattype===RESEARCH_LAB && trIdle(s) && !trEconHeld(s.id)) ||
            !view.structs.some(s=>s.stattype===POWER_GEN && s.status===BUILT) ||
            view.structs.filter(s=>s.stattype===RESOURCE_EXTRACTOR && s.status===BUILT).length<3) return false;
    const first=choices.find(p=>!trEconOrders().some(o=>o.stat===p.goal));
    if (!first || trEconBudget(view)>=first.next[0].power) return false;
    const prior=trLedger.holdTopic;
    if (!prior || prior.id!==first.goal || view.now-prior.since>27000)
        trLedger.holdTopic={id:first.goal,since:view.now};
    return view.now-trLedger.holdTopic.since<8000;
}

function trEconTruck(d) { return d.droidType === DROID_CONSTRUCT; }
function trEconArmed(d) { return Array.isArray(d.weapons) && d.weapons.length > 0; }
function trEconWeapons(d) { return (d.weapons || []).map(w => typeof w === "string" ? w : w.id); }
function trEconTemplate(view, factory, body, prop, turret) {
    if (![body,prop,turret].every(trHasComponent)) return null;
    const known = view.templates.find(t => t.body === body && t.propulsion === prop
        && (t.construct === turret || t.sensor === turret || (t.weapons || []).indexOf(turret) >= 0));
    if (!known && !view.structs.some(s => s.stattype === HQ && s.status === BUILT)) return null;
    const design = {body:body, prop:prop, turret:turret, name:known ? known.name : "TR " + body + " " + prop + " " + turret};
    const cost = trTemplateCost(design, factory);
    return Number.isFinite(cost) && cost >= 0 ? {design:design,cost:cost} : null;
}
function trEconRoles(view, strategy, factory) {
    const needs = strategy.needs || {};
    const pending = trEconOrders().filter(o => o.kind === "produce");
    const trucks = view.droids.filter(trEconTruck).length + pending.filter(o => o.role === "truck" || o.role === "engineer").length;
    const armed = view.droids.filter(trEconArmed).length + pending.filter(o => o.role !== "truck").length;
    const oils = view.structs.filter(s => s.stattype === RESOURCE_EXTRACTOR && s.status === BUILT).length;
    const roles = [];
    function countRole(role, predicate) {
        return view.droids.filter(predicate).length + pending.filter(o => o.role === role).length;
    }
    if (factory.stattype === VTOL_FACTORY) {
        if (view.structs.some(s => s.stattype === REARM_PAD && s.status === BUILT))
            roles.push({role:"vtol", turrets:["Bomb1-VTOL-LtHE","Rocket-VTOL-Pod","MG1-VTOL"]});
        return roles;
    }
    if (factory.stattype === CYBORG_FACTORY) {
        if (trucks === 0) roles.push({role:"engineer",turrets:["CyborgSpade"]});
        roles.push({role:"cyborg",turrets:needs.antiTank > 0.4 ? ["CyborgRocket","CyborgChaingun"] : ["CyborgChaingun","CyborgRocket"]});
        return roles;
    }
    const combatUnlocked = view.structs.some(s=>s.stattype===HQ && s.status===BUILT) && trHasComponent("MG1Mk1");
    const defend = needs.defense || 0, expand = needs.expand || 0;
    let targetTrucks = oils >= 8 ? 7 : 5;
    if (expand>0.42 && defend<0.58 && oils>=4 && trEconBudget(view)>=180) targetTrucks++;
    // Keep the first vehicle line free for combat once two builders can
    // cover the base and another two can survey the frontier.
    if (oils<10 && (armed<10 || trEconBudget(view)<300)) targetTrucks=4;
    const openingCrew=TR_ECON_GROWTH && view.now<165000 && defend<0.6 && trucks<6;
    if (trucks < trDroidLimit(DROID_CONSTRUCT) && (openingCrew || trucks < 3 || (!combatUnlocked && trucks < Math.min(5,targetTrucks)) ||
            (trucks < targetTrucks && armed >= trucks-1 && (needs.defense || 0)<0.7))) {
        roles.push({role:"truck",turrets:["Spade1Mk1"]});
    }
    const antiTank = ["Rocket-HvyA-T","Rocket-LtA-T","Rocket-Pod"];
    const mg = ["MG5TWINROTARY","MG4ROTARYMk1","MG3Mk1","MG2Mk1","MG1Mk1"];
    const ownedAT = countRole("at", d => trEconWeapons(d).some(w => antiTank.indexOf(w)>=0));
    const atFraction = Math.max(0.10, Math.min(0.78, 0.33 + 0.45*(needs.antiTank || 0) - 0.30*(needs.antiCyborg || 0)));
    if (armed >= 3 && needs.antiAir > 0.43 && countRole("aa",d => trEconWeapons(d).includes("QuadMg1AAGun")) < Math.ceil(armed * 0.18)) {
        roles.push({role:"aa",turrets:["QuadMg1AAGun"]});
    }
    if (armed >= 4 && needs.siege > 0.4) {
        const sensors = countRole("sensor",d => d.droidType === DROID_SENSOR);
        if (sensors === 0) roles.push({role:"sensor",turrets:["SensorTurret1Mk1"]});
        else if (view.droids.some(d => d.droidType === DROID_SENSOR) && countRole("mortar",d => d.hasIndirect) < Math.ceil(armed*0.25)) {
            roles.push({role:"mortar",turrets:["Mortar3ROTARYMk1","Mortar1Mk1"]});
        }
    }
    if (armed >= 2 && ownedAT < (armed+1)*atFraction) roles.push({role:"at",turrets:antiTank});
    roles.push({role:"mg",turrets:mg},{role:"at",turrets:antiTank});
    return roles;
}
function trEconProduce(view, strategy) {
    const factories = view.structs.filter(s => [FACTORY,CYBORG_FACTORY,VTOL_FACTORY].includes(s.stattype) && trIdle(s));
    // Saving a few seconds of income avoids repeatedly buying the cheapest
    // wheeled design as soon as the balance recovers from the previous order.
    const canSave = factories.length > 0 && view.droids.filter(d => trEconArmed(d) && d.health >= 55).length >= 3 &&
        view.structs.some(s => s.stattype === POWER_GEN && s.status === BUILT) &&
        view.structs.filter(s => s.stattype === RESOURCE_EXTRACTOR && s.status === BUILT).length >= 3 &&
        ((strategy.needs || {}).defense || 0) < 0.65;
    production: for (const factory of factories) {
        if (trEconHeld(factory.id)) continue;
        if (view.droids.length + trEconOrders().filter(o => o.kind === "produce").length >= trDroidLimit()) break;
        let accepted = false;
        for (const option of trEconRoles(view,strategy,factory)) {
            let bodies = factory.modules >= 2 ? ["Body9REC","Body5REC","Body1REC"] :
                (factory.modules >= 1 ? ["Body5REC","Body1REC"] : ["Body1REC"]);
            let props = strategy.needs && strategy.needs.mobility >= 0.45 ? ["hover01","HalfTrack","wheeled01"] : ["HalfTrack","wheeled01"];
            if (option.role === "truck") { bodies=["Body1REC"]; props=strategy.needs && strategy.needs.mobility >= 0.45 ? ["hover01","wheeled01"] : ["wheeled01"]; }
            if (option.role === "vtol") props=["V-Tol"];
            if (option.role === "cyborg" || option.role === "engineer") { bodies=["CyborgLightBody"]; props=["CyborgLegs"]; }
            for (const turret of option.turrets) {
                for (const body of bodies) {
                    for (const prop of props) {
                        const model = trEconTemplate(view,factory,body,prop,turret);
                        if (!model) continue;
                        // Do not immediately spend the last balance on a
                        // wheeled model while the armoured one is affordable
                        // within the next generator cycle.
                        if (TR_ECON_GROWTH && option.role==="mg" && prop==="HalfTrack" &&
                                trEconBudget(view)<model.cost && trEconBudget(view)+25>=model.cost &&
                                view.structs.some(s=>s.stattype===POWER_GEN && s.status===BUILT)) continue production;
                        if (canSave && option.role === "mg" && prop === "HalfTrack" && body === "Body1REC" &&
                                (turret === "MG1Mk1" || turret === "MG2Mk1") && model.cost > trEconBudget(view)) continue production;
                        const priority = option.role === "truck" && !view.droids.some(trEconTruck) ? 0.99 :
                            0.81 + ((strategy.needs || {}).defense || 0)*0.08;
                        accepted = trEconSubmit(view,{key:"economy/produce/"+factory.id,kind:"produce",design:model.design,
                            priority:priority}, factory,model.cost,{role:option.role});
                        if (accepted) break;
                    }
                    if (accepted) break;
                }
                if (accepted) break;
            }
            if (accepted) break;
        }
    }
}
function trEconOutposts(view,truck) {
    if (!TR_ECON_OUTPOSTS || !trHasStructure("GuardTower1") || trEconBudget(view)<TR_ECON_BUILD_POWER.GuardTower1+55) return [];
    const live=view.structs.filter(s=>s.stattype===RESOURCE_EXTRACTOR && s.status===BUILT);
    if (live.length<4 || !view.structs.some(s=>s.stattype===POWER_GEN && s.status===BUILT)) return [];
    const far=live.filter(o=>trEconDistance(o,view.home)>=10);
    const defenses=view.structs.filter(s=>s.stattype===DEFENSE && s.canHitGround!==false)
        .concat(trEconOrders().filter(o=>o.stat==="GuardTower1" && !trEconAt(view,o)));
    if (defenses.filter(s=>far.some(o=>trEconDistance(s,o)<=9)).length>=2) return [];
    const free=view.droids.filter(d=>trEconTruck(d) && !trEconHeld(d.id) && d.health>=55);
    const jobs=[];
    for (const oil of far) {
        if (defenses.some(s=>trEconDistance(s,oil)<=9)) continue;
        const dist=trEconDistance(truck,oil);
        if (free.some(d=>trEconDistance(d,oil)+4<dist && trEconRouteOpen(view,d,oil))) continue;
        const cluster=live.filter(s=>trEconDistance(s,oil)<=9).length;
        const alarms=(view.alarms || []).filter(a=>view.now-a.time<=30000 && trEconDistance(a,oil)<=13).length;
        const contacts=view.contacts.filter(c=>c.role!=="truck" && trEconDistance(c,oil)<=15);
        if (!alarms && !contacts.length && live.length<5 && cluster<2) continue;
        // A live assault which is already on the well needs mobile help, not a sacrificed builder.
        if (contacts.some(c=>trEconDistance(c,oil)<5) &&
                !view.droids.some(d=>trEconArmed(d) && trEconDistance(d,oil)<8)) continue;
        const priority=0.85 + Math.min(0.09,0.015*cluster + 0.025*alarms + 0.02*contacts.length);
        jobs.push({stat:"GuardTower1",priority:priority,anchor:oil,radius:5,score:priority-dist*0.0005});
    }
    return jobs.sort((a,b)=>b.score-a.score);
}
function trEconBuildingList(view, strategy, truck, plans) {
    const needs = strategy.needs || {};
    const count = stat => trEconCount(view,stat);
    const jobs=[];
    function add(stat, priority, point, module) {
        if (trHasStructure(stat)) jobs.push({stat:stat,priority:priority,point:point,module:module});
    }
    const fac=count("A0LightFactory"), lab=count("A0ResearchFacility"), hq=count("A0CommandCentre");
    const gen=count("A0PowerGenerator"), derricks=count("A0ResourceExtractor");
    const nextLine=TR_ECON_GROWTH && fac===1 && view.now<85000 && trEconBudget(view)>=600 &&
        view.structs.some(s=>s.stattype===FACTORY && s.status===BUILT);
    if (fac === 0 || nextLine) add("A0LightFactory",0.97);
    if (lab === 0 && fac>0) add("A0ResearchFacility",0.94);
    if (TR_ECON_GROWTH && lab===1 && view.now<110000 && fac>=2 && trEconBudget(view)>=350)
        add("A0ResearchFacility",0.975);
    if (TR_ECON_GROWTH && lab>=2 && hq===0 && derricks>0) add("A0CommandCentre",0.935);
    if (gen < Math.ceil(derricks/4)) add("A0PowerGenerator",gen===0 ? 0.98 : 0.91);
    if (hq === 0 && fac>0) add("A0CommandCentre",0.90);
    const oil = trEconOil(view,truck);
    for (const o of oil) add("A0ResourceExtractor", derricks===0 ? 0.93 :
        (hq===0 ? 0.84 : 0.82 + 0.10*(needs.expand || 0) - 0.08*(needs.defense || 0)),o);
    const funds=trEconBudget(view);
    const caps=Math.min(5,1+Math.floor(derricks/2));
    const busy = view.structs.some(s => {
        const samples=trLedger.factoryUse[s.id];
        return samples && samples.length>=25 && samples.filter(Boolean).length / samples.length >= 0.8;
    });
    const nextTopics = new Set(plans.reduce((items,p) => items.concat(p.next.map(t=>t.id)),[]));
    const armed = view.droids.filter(trEconArmed).length;
    const activeLine=armed>0 || (fac===1 && hq>0 && view.droids.filter(trEconTruck).length>=3 &&
        trHasResearch("R-Wpn-MG1Mk1") && funds>=350);
    // Two vehicle lines can consume more than the starting generators earn.
    // Fund the second lab ahead of a third line while income is constrained.
    const growing = hq>0 && gen>0 && derricks>=3 && (needs.defense || 0)<0.48;
    const waitForPower = growing && fac>=2 && derricks<8 && !trHasResearch("R-Struc-PowerModuleMk1");
    if (fac<caps && busy && funds>=220 && activeLine && !waitForPower) add("A0LightFactory",0.86);
    const catchUp=armed>=10 && fac>=2 && gen>0 && derricks>=6 && lab>0 && lab<4 &&
        nextTopics.size>=2 && funds>=180 && (needs.defense || 0)<0.65;
    const thirdLab=fac>=2 && lab===2 && derricks>=7 && funds>=175 && armed>=4 && growing;
    const secondLab = growing && lab===1 && funds>=240;
    const regularLab=fac>0 && lab<Math.min(4,caps) && nextTopics.size>=2 && funds>=220 &&
            (lab===0 || (needs.defense || 0)<0.48) &&
            (lab===0 || armed>=4 || secondLab || (lab===1 && fac>=2 && hq>0 && derricks>=5 && funds>=350));
    // A foundation is not a productive line. Let the third factory start
    // while the second is still being built, then catch up on research.
    const twoLines=view.structs.filter(s=>s.stattype===FACTORY && s.status===BUILT).length>=2;
    if (regularLab && secondLab && twoLines) add("A0ResearchFacility",0.88);
    else if (catchUp || thirdLab) add("A0ResearchFacility",0.872);
    else if (regularLab) add("A0ResearchFacility",secondLab ? 0.855 : 0.80);
    for (const s of view.structs.filter(s=>s.status===BUILT)) {
        if (s.stattype===POWER_GEN && s.modules===0 && derricks>=3) add("A0PowMod1",0.89,s,true);
        if (s.stattype===FACTORY && s.modules<2 && derricks>=4 && funds>=190) add("A0FacMod1",0.81,s,true);
        if (s.stattype===RESEARCH_LAB && s.modules===0 && derricks>=5 && funds>=220) add("A0ResearchModule1",0.78,s,true);
    }
    if ((view.droids.filter(d=>d.health<75).length>=2 || derricks>=6) && count("A0RepairCentre3")===0 && funds>=160)
        add("A0RepairCentre3",0.81);
    const defenses=view.structs.filter(s=>s.stattype===DEFENSE);
    const homeThreat=view.contacts.some(c=>c.role!=="truck" && trEconDistance(c,view.home)<=13) ||
        (view.alarms || []).some(a=>view.now-a.time<=20000 && trEconDistance(a,view.home)<=11);
    if (homeThreat && needs.defense>0.5 && !defenses.some(s=>s.canHitGround!==false && trEconDistance(s,view.home)<10) &&
            !trEconOrders().some(o=>o.stat==="GuardTower1" && trEconDistance(o,view.home)<10)) {
        if (trHasStructure("GuardTower1")) jobs.push({stat:"GuardTower1",priority:0.87+0.07*needs.defense,anchor:view.home,radius:8});
    }
    if (armed>=8) jobs.push(...trEconOutposts(view,truck));
    if (needs.antiAir>0.5 && !defenses.some(s=>s.canHitAir && !s.canHitGround) && !trEconOrders().some(o=>o.stat==="AASite-QuadMg1"))
        add("AASite-QuadMg1",0.88);
    if (derricks>=5 && funds>=230 && !count("A0CyborgFactory") && needs.antiTank>=0.55 &&
            trHasComponent("CyborgRocket")) add("A0CyborgFactory",0.85);
    if (derricks>=8 && funds>=290 && (needs.siege>=0.5 || needs.mobility>=0.6 || derricks>=12)) {
        if (!count("A0VTolFactory1")) add("A0VTolFactory1",0.77);
        if (count("A0VTolFactory1") && count("A0VtolPad")<Math.max(1,Math.ceil(view.droids.filter(d=>d.isVTOL).length/3))) add("A0VtolPad",0.83);
    }
    if (TR_ECON_GROWTH && lab>=2 && armed<6 && view.now<330000)
        return jobs.filter(j=>j.stat!=="A0ResearchFacility").sort((a,b)=>b.priority-a.priority);
    return jobs.sort((a,b)=>b.priority-a.priority);
}
function trEconBuild(view, truck, job) {
    const stat=job.stat;
    // A job that cannot be submitted this tick needs no site search.
    if (TR_ECON_BUILD_POWER[stat]>trEconBudget(view)) return false;
    const offsets = job.point ? [[0,0]] : [[0,0],[4,0],[0,4],[-4,0],[0,-4],[-4,-4],[4,4]];
    const anchor=job.anchor || (trEconDistance(truck,view.home)<14 ? truck : view.home);
    for (const offset of offsets) {
        const point = job.point || trSite(view,stat,anchor.x+offset[0],anchor.y+offset[1]);
        if (!point || (job.anchor && trEconDistance(job.anchor,point)>job.radius)) continue;
        if (stat!=="A0ResourceExtractor" && !trEconRouteOpen(view,truck,point,true)) continue;
        const clash=trEconOrders().some(o => o.kind==="build" &&
            (job.point ? (o.x===point.x && o.y===point.y) : (Math.abs(o.x-point.x)<3 && Math.abs(o.y-point.y)<3)));
        if (clash) continue;
        const key="economy/build/"+stat+"/"+point.x+"/"+point.y;
        if (trEconSubmit(view,{key:key,kind:"build",stat:stat,x:point.x,y:point.y,priority:job.priority},truck,
                TR_ECON_BUILD_POWER[stat],{module:!!job.module,modulesBefore:job.module ? point.modules : 0})) return true;
    }
    return false;
}
// Remember travel by our own units, independently of camera focus.
// This is a route history only. It never certifies terrain or a resource.
function trEconTrail(view) {
    const seen=trLedger.trail || (trLedger.trail={});
    for (const d of view.droids) {
        const x=Math.round(d.x/6), y=Math.round(d.y/6);
        seen[x+","+y]=view.now;
    }
}

function trEconSweep(view,truck) {
    // Six-tile cells overlap the adjacent routes. Prefer a fresh corridor
    // but fall back to the radial survey if every approach is unsafe.
    const seen=trLedger.trail || {};
    const column=Math.round(truck.x/6), row=Math.round(truck.y/6);
    const previous=trEconOrders().filter(o=>o.outward);
    const danger=(view.alarms || []).filter(a=>view.now-a.time<30000).concat(view.blips || []);
    const limit=Math.max(46,Math.hypot(view.width,view.height)*0.46);
    const departing=TR_ECON_GROWTH && view.now<330000 && trEconDistance(view.home,truck)<14;
    const center={x:view.width/2,y:view.height/2};
    let best=null, cheapest=Infinity;
    for (let dy=-5;dy<=5;++dy) for (let dx=-5;dx<=5;++dx) {
        const col=column+dx, line=row+dy;
        const p={x:col*6,y:line*6}, key=p.x+","+p.y;
        if (p.x<3 || p.x>=view.width-3 || p.y<3 || p.y>=view.height-3 ||
                trLedger.explored[key]>view.now-120000 || trKnownTile(p.x,p.y)) continue;
        const d=trEconDistance(truck,p), depth=trEconDistance(view.home,p);
        if (d<10 || d>31 || depth>limit) continue;
        let score=d*0.68+depth*0.21+trEconDistance(center,p)*0.36;
        // Cross the already busy yard in one trip when there is a safe
        // alternative. A newly discovered well can still interrupt the trip.
        if (departing) score+=Math.max(0,20-d)+Math.max(0,22-depth);
        if (score>=cheapest) continue;
        for (let i=-1;i<=1;++i) for (let j=-1;j<=1;++j) {
            if (seen[(col+i)+","+(line+j)]>view.now-180000) score+=7;
        }
        if (score>=cheapest || previous.some(o=>trEconDistance(o,p)<16) || !trEconRouteOpen(view,truck,p)) continue;
        const vx=p.x-truck.x,vy=p.y-truck.y;
        if (danger.some(a=>{
            const t=Math.min(1,((a.x-truck.x)*vx+(a.y-truck.y)*vy)/(d*d));
            return t>0 && trEconDistance(a,{x:truck.x+t*vx,y:truck.y+t*vy})<10;
        })) continue;
        best=p;cheapest=score;
    }
    if (!best) return false;
    return trEconSubmit(view,{key:"economy/scout/"+truck.id+"/"+best.x+"/"+best.y,kind:"move",
        x:best.x,y:best.y,priority:0.72},truck,0,{survey:true,outward:true});
}
// Use separate early lanes before falling back to short surveys. Their
// endpoints are guesses from the public bounds and our own start alone.
function trEconLongSurvey(view,truck) {
    if (view.now>225000 || trEconDistance(truck,view.home)>26) return false;
    const w=view.width-1, h=view.height-1;
    const goals=[{x:Math.round(w/2),y:Math.round(h*(view.home.y<h/2 ? 0.9 : 0.1))},
        {x:Math.round(w*(view.home.x<w/2 ? 0.9 : 0.1)),y:Math.round(h/2)},
        {x:Math.round(w/2),y:Math.round(h/2)}];
    for (const p of goals) {
        const key=p.x+","+p.y;
        if (trLedger.explored[key]!=null || trKnownTile(p.x,p.y) ||
            trEconOrders().some(o=>o.survey && o.x===p.x && o.y===p.y) ||
            trEconDistance(truck,p)<20 || !trEconRouteOpen(view,truck,p)) continue;
        if (trEconSubmit(view,{key:"economy/long/"+truck.id+"/"+key,kind:"move",
                x:p.x,y:p.y,priority:0.73},truck,0,{survey:true,expedition:true})) return true;
    }
    return false;
}

function trEconScout(view, truck, outward) {
    if (outward && trLedger.trail && view.now<600000 && trEconSweep(view,truck)) return true;
    // Alternate small surveys around the base and longer radial trips. The directions
    // are relative to our own start, independent of the map name and enemy layout.
    const dirs=[[1,0],[0,1],[-1,0],[0,-1],[1,1],[-1,1],[-1,-1],[1,-1]];
    if (outward) {
        const vx=(view.width-1)/2-view.home.x, vy=(view.height-1)/2-view.home.y;
        const length=Math.hypot(vx,vy) || 1;
        // Center corridor and two edge corridors toward hypothesized rotated/reflected starts.
        // These are waypoints for scouting, never locations of a known enemy.
        dirs.splice(0,dirs.length,[vx/length,vy/length],[Math.sign(vx)||1,0],[0,Math.sign(vy)||1],
            [0.85*vx/length-0.45*vy/length,0.85*vy/length+0.45*vx/length],
            [0.85*vx/length+0.45*vy/length,0.85*vy/length-0.45*vx/length],
            [0.35*vx/length-0.94*vy/length,0.35*vy/length+0.94*vx/length],
            [0.35*vx/length+0.94*vy/length,0.35*vy/length-0.94*vx/length]);
    }
    const sequence=trLedger.scouts[truck.id] || 0;
    const options=[];
    const large=view.structs.some(s=>s.stattype===FACTORY);
    const radii=outward ? [18,26,36,48] : (large ? [4,8,13,18,26,36] : [2,4,6]);
    const hazards=(view.alarms || []).filter(a=>view.now-a.time<=25000 && trEconDistance(a,view.home)>=10);
    // Sample the area around a waypoint from the existing terrain memory so
    // adjacent radial destinations do not repeatedly survey the same ground.
    const surveyOffsets=[[5,0],[-5,0],[0,5],[0,-5]];
    for (let i=0;i<dirs.length*radii.length;i++) {
        const index=(sequence+i)% (dirs.length*radii.length);
        const radius=radii[Math.floor(index/dirs.length)], dir=dirs[index%dirs.length];
        const x=Math.round(view.home.x+dir[0]*radius), y=Math.round(view.home.y+dir[1]*radius);
        if (x<1 || y<1 || x>=view.width-1 || y>=view.height-1 || (x===truck.x && y===truck.y)) continue;
        const key=x+","+y;
        if (trLedger.explored[key]>view.now-240000 || trEconOrders().some(o=>o.survey && o.x===x && o.y===y)) continue;
        const point={x:x,y:y};
        const dx=x-truck.x, dy=y-truck.y, lengthSquared=dx*dx+dy*dy;
        const crossesRecentFire=hazards.some(a=>{
            const projection=((a.x-truck.x)*dx+(a.y-truck.y)*dy)/lengthSquared;
            if (projection<=0) return false;
            const t=Math.min(1,projection);
            return trEconDistance(a,{x:truck.x+t*dx,y:truck.y+t*dy})<7;
        });
        if (crossesRecentFire || !trEconRouteOpen(view,truck,point)) continue;
        const inward=trEconDistance(point,{x:view.width/2,y:view.height/2});
        let score=trEconDistance(truck,point)+radius*0.25+inward*(outward?0.28:0.1);
        if (outward) {
            for (const [ox,oy] of surveyOffsets) {
                const tx=x+ox, ty=y+oy;
                if (tx<1 || ty<1 || tx>=view.width-1 || ty>=view.height-1 || trKnownTile(tx,ty)) score+=4;
            }
            for (const blip of view.blips || []) score+=Math.max(0,12-trEconDistance(point,blip))*2;
            for (const other of trEconOrders().filter(o=>o.outward)) score+=Math.max(0,16-trEconDistance(point,other))*2;
        }
        options.push({x:x,y:y,index:index,known:trKnownTile(x,y),distance:score});
    }
    options.sort((a,b)=>Number(a.known)-Number(b.known) || a.distance-b.distance);
    if (!options.length) return false;
    const target=options[0];
    if (!trEconSubmit(view,{key:"economy/scout/"+truck.id+"/"+target.x+"/"+target.y,kind:"move",
            x:target.x,y:target.y,priority:outward?0.72:(large?0.34:0.61)},truck,0,{survey:true,outward:!!outward})) return false;
    trLedger.scouts[truck.id]=target.index+1;
    return true;
}
function trEconSurveyWing(view,truck) {
    // Expose an independent building wing. A truck following cherries of local
    // oil only sees a very narrow strip of tiles suitable for HQ and lab sites.
    const sx=view.home.x<view.width/2 ? 1 : -1;
    const sy=view.home.y<view.height/2 ? 1 : -1;
    const offsets=[[4,4],[7,2],[2,7],[7,6],[-4,4],[4,-4],[-3,7],[8,-3]];
    for (const pair of offsets) {
        const x=view.home.x+sx*pair[0], y=view.home.y+sy*pair[1];
        const key=x+","+y;
        if (x<2 || y<2 || x>=view.width-2 || y>=view.height-2 || trKnownTile(x,y)
                || trLedger.explored[key]>view.now-90000 || trEconOrders().some(o=>o.survey && o.x===x && o.y===y)) continue;
        if (!trEconRouteOpen(view,truck,{x:x,y:y},true)) continue;
        if (trEconSubmit(view,{key:"economy/wing/"+truck.id+"/"+key,kind:"move",x:x,y:y,priority:0.92},
                truck,0,{survey:true,wing:true})) return true;
    }
    return false;
}
function trEconSurveyYard(view, truck, avoid) {
    // Choose a compact 3x3 workshop site from our own explored terrain.
    // Aim the truck at one missing corner, allowing its next footprint to join
    // the known patch instead of repeatedly surveying unrelated, isolated cells.
    let best = null, bestScore = -Infinity;
    const center = view.home;
    for (let dy=-6;dy<=6;++dy) for (let dx=-6;dx<=6;++dx) {
        const x=center.x+dx, y=center.y+dy;
        if (x<3 || y<3 || x>=view.width-3 || y>=view.height-3) continue;
        // For a single change of area, seek an unexplored center with a 3x3
        // footprint separate from recent attempts. Placement still needs sight.
        if (avoid && (trKnownTile(x,y) || avoid.some(p=>Math.abs(p.x-x)<3 && Math.abs(p.y-y)<3))) continue;
        if (view.structs.some(s=>Math.abs(s.x-x)<3 && Math.abs(s.y-y)<3) ||
            trEconOrders().some(o=>o.kind==="build" && Math.abs(o.x-x)<3 && Math.abs(o.y-y)<3)) continue;
        const missing=[];
        let unusable=false;
        for (let yy=y-1;yy<=y+1;++yy) for (let xx=x-1;xx<=x+1;++xx) {
            if (!trKnownTile(xx,yy)) missing.push({x:xx,y:yy});
            else if ([TER_WATER,TER_CLIFFFACE].includes(trTerrainAt(xx,yy))) unusable=true;
        }
        if (unusable || !missing.length || view.oil.some(o=>Math.abs(o.x-x)<=1 && Math.abs(o.y-y)<=1)) continue;
        missing.sort((a,b)=>trEconDistance(truck,a)-trEconDistance(truck,b));
        const next=missing.find(p=>(!avoid || (p.x===x && p.y===y)) &&
            (trLedger.explored[p.x+","+p.y]===undefined || view.now-trLedger.explored[p.x+","+p.y]>10000)
            && trEconRouteOpen(view,truck,p,true));
        if (!next) continue;
        // A second builder already surveys toward the middle. Once many
        // different footprints have failed, try a fresh patch behind home.
        const score=avoid ? -Math.hypot(dx-4*Math.sign(center.x-view.width/2),
            dy-4*Math.sign(center.y-view.height/2))-0.2*trEconDistance(truck,next) :
            (9-missing.length)*5-trEconDistance(truck,next)-Math.hypot(dx,dy)*0.3;
        if (score>bestScore) {bestScore=score;best=next;}
    }
    if (!best) return false;
    return trEconSubmit(view,{key:"economy/yard/"+truck.id+"/"+best.x+"/"+best.y,kind:"move",
        x:best.x,y:best.y,priority:0.93},truck,0,{survey:true,yard:true});
}
const TR_ECON_COVER = {
    antiAir: {goal:"R-Wpn-AAGun03", turrets:["QuadMg1AAGun","MG3Mk1","MG2Mk1","MG1Mk1","Rocket-Pod"]},
    antiTank: {goal:"R-Wpn-Rocket01-LtAT", turrets:["Rocket-HvyA-T","Rocket-LtA-T","Rocket-Pod"]},
    antiCyborg: {goal:"R-Wpn-MG3Mk1", turrets:["MG5TWINROTARY","MG4ROTARYMk1","MG3Mk1","MG2Mk1","MG1Mk1"]},
    siege: {goal:"R-Wpn-Mortar01Lt", turrets:["Mortar3ROTARYMk1","Mortar1Mk1"]},
    mobility: {goal:"R-Vehicle-Prop-Hover", turrets:["Rocket-LtA-T","MG2Mk1","MG1Mk1"]},
    defense: {goal:"R-Wpn-MG2Mk1", turrets:["MG3Mk1","MG2Mk1","MG1Mk1","Rocket-Pod"]},
    expand: {goal:"R-Struc-PowerModuleMk1", turrets:["Spade1Mk1"]},
    scout: {goal:"R-Sys-Sensor-Turret01", turrets:["SensorTurret1Mk1","MG1Mk1"]}
};
function trEconCovers(unit, ability, cover) {
    if (ability==="expand") return trEconTruck(unit);
    if (ability==="scout") return unit.droidType===DROID_SENSOR || trEconArmed(unit);
    if (ability==="mobility") return unit.propulsion==="hover01" && trEconArmed(unit);
    if (ability==="antiAir") return !!unit.canHitAir;
    if (ability==="defense") return !!unit.canHitGround;
    return trEconWeapons(unit).some(w=>cover.turrets.includes(w));
}
function trEconOffers(view, strategy, paths) {
    const offers=[], candidates={}, resource=trEconBudget(view);
    const labs=view.structs.filter(s=>s.stattype===RESEARCH_LAB && s.status===BUILT);
    const factories=view.structs.filter(s=>s.stattype===FACTORY && s.status===BUILT);
    const hasSensor=view.droids.some(d=>d.droidType===DROID_SENSOR);
    for (const front of strategy.fronts || []) {
        for (const demand of front.demands || []) {
            const ability=demand.ability, cover=TR_ECON_COVER[ability];
            if (!cover) continue;
            const responders=view.droids.filter(d=>d.health>=50 && trEconCovers(d,ability,cover));
            const observerNeeded=ability==="siege" && !hasSensor;
            const existing=responders.sort((a,b)=>trEconDistance(a,front)-trEconDistance(b,front))[0];
            const immediate=existing && !observerNeeded ?
                {actor:existing.id,eta:view.now+Math.ceil(1000*trEconDistance(existing,front)/1.2)} : null;
            if (!(ability in candidates)) {
                candidates[ability]=[];
                const prop=ability==="mobility" ? "hover01" : "wheeled01";
                for (const factory of factories) {
                    if (!trIdle(factory) || trEconHeld(factory.id)) continue;
                    const turrets=observerNeeded ? ["SensorTurret1Mk1"] : cover.turrets;
                    for (const turret of turrets) {
                        const model=trEconTemplate(view,factory,"Body1REC",prop,turret);
                        if (!model || model.cost>resource) continue;
                        const points=Math.floor(TR_ECON_BUILD_POINTS.Body1REC*(1+TR_ECON_BUILD_POINTS[prop]/100))+
                            TR_ECON_BUILD_POINTS[turret];
                        const buildSeconds=points/(10+10*(factory.modules || 0));
                        candidates[ability].push({factory:factory,design:model.design,cost:model.cost,seconds:buildSeconds});
                        break;
                    }
                }
            }
            let production=null;
            for (const c of candidates[ability]) {
                // Include one illustrative second of UI service; congestion and combat can extend this.
                const eta=view.now+Math.ceil(1000*(1+c.seconds+trEconDistance(c.factory,front)/1.2));
                if (!production || eta<production.eta) production={actor:c.factory.id,design:c.design,cost:c.cost,eta:eta};
            }
            const path=paths.find(p=>p.goal===cover.goal);
            const labRate=labs.reduce((best,l)=>Math.max(best,14+7*(l.modules || 0)),0);
            const research=path ? {goal:path.goal,power:path.power,next:path.next.length ? path.next[0].id : null,
                earliestFinish:labRate ? view.now+Math.ceil(1000*path.criticalPoints/labRate) : null} : null;
            const eta=immediate ? immediate.eta : (production && !observerNeeded ? production.eta : null);
            offers.push({front:front.id,ability:ability,deadline:demand.deadline,immediate:immediate,production:production,
                research:research,observerNeeded:observerNeeded,onTime:eta!==null && eta<=demand.deadline});
        }
    }
    return offers;
}
// A single click cannot distinguish builders sharing a tile. Reserve no
// construction site for them. Move a free stack with one paid group order.
function trEconStacked(view, truck) {
    if (typeof trMotor === "undefined") return false;
    const stack = view.droids.filter(d => d.x===truck.x && d.y===truck.y);
    if (stack.length < 2) return false;
    if (trMotor.selection.length === 1 && stack.some(d => d.id===trMotor.selection[0]))
        return truck.id !== trMotor.selection[0];
    const ids = stack.map(d => d.id).sort((a,b)=>a-b);
    if (truck.id===ids[0] && stack.every(d => trEconTruck(d) && !trEconHeld(d.id) && d.health>=55)) {
        const key="economy/spread/"+ids.join("-");
        if (trLedger.retry[key]>view.now) return true;
        const failed=trLedger.failures[key];
        const recent=failed && view.now-failed.time<120000 ? failed.targets || [] : [];
        const options = [[4,0],[0,4],[-4,0],[0,-4],[3,3],[3,-3],[-3,3],[-3,-3]]
            .map(([dx,dy])=>({x:truck.x+dx,y:truck.y+dy}))
            .filter(p=>p.x>0 && p.y>0 && p.x<view.width-1 && p.y<view.height-1 &&
                !view.structs.some(s=>trEconDistance(s,p)<2) && !view.droids.some(d=>trEconDistance(d,p)<2) &&
                trEconRouteOpen(view,truck,p))
            .sort((a,b)=>trEconDistance(a,view.home)-trEconDistance(b,view.home));
        const fresh=options.filter(p=>!recent.some(q=>p.x===q.x && p.y===q.y));
        const point = trSafeWaypoint(view,truck,fresh) || trSafeWaypoint(view,truck,options);
        if (point) trEconSubmit(view,{key:key,kind:"move",
            x:point.x,y:point.y,priority:0.72},truck,0,{spread:ids});
    }
    return true;
}
// Two constructors can start a second production line much sooner by
// alternating paid building and assistance orders. Only a friendly
// foundation can be helped. A deadline bounds the wait after a rejection.
function trEconCrew(view,truck,trucks) {
    if (!TR_ECON_GROWTH || view.now>=138000 || trucks.length<2 ||
            !trucks.slice(0,2).includes(truck) || trEconDistance(truck,view.home)>19) return false;
    const labs=view.structs.filter(s=>s.stattype===RESEARCH_LAB && s.status===BUILT).length;
    const factories=view.structs.filter(s=>s.stattype===FACTORY && s.status===BUILT).length;
    const stage=factories<2 && view.now<85000 ? "A0LightFactory" :
        factories>=1 && (labs<1 || labs<2 && view.now<120000 && trEconBudget(view)>=280) ? "A0ResearchFacility" : null;
    if (!stage || !trHasStructure(stage)) return false;
    // After both lines open, break up the building pair. Two independent
    // labs can work on different dependencies a full build cycle sooner.
    // If the second site is unavailable, the original helper can still
    // finish the first active foundation.
    if (factories>=2 && view.now<110000 && stage==="A0ResearchFacility" &&
            trEconCount(view,stage)<2 && trEconBudget(view)>=290 &&
            trEconBuild(view,truck,{stat:stage,priority:0.956})) return true;
    const live=view.structs.find(s=>s.stattype===trEconBuildingKind(stage) && s.status!==BUILT &&
        trEconDistance(truck,s)<14 && trEconRouteOpen(view,truck,s,true));
    if (live && !trEconOrders().some(o=>o.kind==="help" && o.target===live.id))
        return trEconSubmit(view,{key:"economy/help/"+live.id,kind:"help",
            target:live.id,x:live.x,y:live.y,priority:0.94},truck,0);
    const queued=trEconOrders().find(o=>o.stat===stage);
    if (queued) return view.now-queued.created<13000;
    if (trEconBudget(view)<TR_ECON_BUILD_POWER[stage]) return false;
    const nearby=Object.values(trLedger.yardMisses || {}).filter(p=>
        view.now-p.time<14000 && trEconDistance(truck,p)<6);
    if (factories===0 && nearby.length>=1 && !trLedger.yardDone &&
            trEconSurveyYard(view,truck,nearby)) {
        trLedger.yardDone=true;
        return true;
    }
    if (trEconBuild(view,truck,{stat:stage,priority:0.96})) return true;
    return trEconSurveyWing(view,truck) || trEconSurveyYard(view,truck);
}

function trEconomy(view, strategy) {
    trEconReconcile(view);
    if (view.now<600000) trEconTrail(view);
    if (!trLedger.oilDiscovery || trLedger.oilDiscovery.count!==view.oil.length) {
        trLedger.oilDiscovery={count:view.oil.length,time:view.now};
    }
    const frontierThreat=Object.values(trLedger.lostOil).some(lost=>view.now-lost<120000) ||
        (view.alarms || []).some(alarm=>view.now-alarm.time<30000 && trEconDistance(alarm,view.home)>=10);
    const saturated=frontierThreat && view.now>=180000 && view.now-trLedger.oilDiscovery.time>=45000;
    for (const s of view.structs.filter(s=>s.stattype===FACTORY && s.status===BUILT)) {
        const samples = trLedger.factoryUse[s.id] || (trLedger.factoryUse[s.id]=[]);
        samples.push(!trIdle(s));
        if (samples.length>30) samples.shift();
    }
    const goals=trEconTargets(view,strategy), plans=trEconPaths(view,goals);
    const offers=trEconOffers(view,strategy,plans);
    const trucks=view.droids.filter(trEconTruck).sort((a,b)=>a.id-b.id);
    for (const truck of trucks) {
        if (trEconHeld(truck.id) || (truck.health<55 && view.contacts.some(c=>trEconDistance(c,truck)<10))) continue;
        if (trEconStacked(view,truck)) continue;
        const jobs=trEconBuildingList(view,strategy,truck,plans);
        if (TR_ECON_GROWTH && view.now<133000 && trucks.indexOf(truck)>=2) {
            const local=jobs.filter(j=>j.stat==="A0PowerGenerator" ||
                j.stat==="A0ResourceExtractor" && trEconDistance(j.point,truck)<13);
            if (local.some(j=>trEconBuild(view,truck,j))) continue;
        }
        if (trEconCrew(view,truck,trucks)) continue;
        if (truck.id===trucks[0].id && trEconCount(view,"A0LightFactory")===0 && trHasStructure("A0LightFactory")) {
            const factory = jobs.find(job=>job.stat==="A0LightFactory");
            // Only switch after exhausting several different nearby sites.
            if ((TR_ECON_YARD || TR_ECON_GROWTH) && !trLedger.yardDone && view.now<60000 && truck.health>=55) {
                const nearby=Object.values(trLedger.yardMisses || {}).filter(p=>
                    view.now-p.time<20000 && trEconDistance(truck,p)<=5);
                if (nearby.length>=(TR_ECON_GROWTH?3:9) && trEconSurveyYard(view,truck,nearby)) {
                    trLedger.yardDone=true;
                    continue;
                }
            }
            if (factory && trEconBuild(view,truck,factory)) continue;
            if (trEconSurveyYard(view,truck)) continue;
        }
        // A free surveyor begins the distant routes after a home
        // generator and a pair of capture orders are under way.
        if (TR_ECON_GROWTH && trucks.indexOf(truck)>=3 && trEconCount(view,"A0PowerGenerator") &&
                trEconCount(view,"A0ResourceExtractor")>=2 && (strategy.needs.defense || 0)<0.6 &&
                trEconLongSurvey(view,truck)) continue;
        // One independent builder surveys for a missing lab or HQ. The rest can
        // exploit the first known oil instead of leaving all trucks in the same patch.
        if (!trEconCount(view,"A0ResearchFacility") || (!trEconCount(view,"A0CommandCentre")
                && trEconCount(view,"A0PowerGenerator")>0)) {
            const core=jobs.filter(j=>["A0LightFactory","A0ResearchFacility","A0CommandCentre"].includes(j.stat));
            if (core.some(job=>trEconBuild(view,truck,job))) continue;
            if (!trEconOrders().some(o=>o.wing) && trEconSurveyWing(view,truck)) continue;
        }
        const coreReady=trEconCount(view,"A0CommandCentre")>0 && trEconCount(view,"A0PowerGenerator")>0;
        const expansion=(strategy.needs || {}).expand || 0, pressure=(strategy.needs || {}).defense || 0;
        let explorerCount=!saturated && coreReady && trucks.length>=4 && pressure<0.60 ?
            (expansion>0.55 && trucks.length>=6 ? 3 : 2) : 1;
        if (TR_ECON_GROWTH && !saturated && trucks.length>=5 && view.now<300000 && pressure<0.60)
            explorerCount=trucks.length-2;
        const explorer=trucks.length>=3 && trucks.indexOf(truck)>=trucks.length-explorerCount &&
            trEconCount(view,"A0ResourceExtractor")>=3;
        if (explorer) {
            // During early expansion let a surveyor finish its local search
            // before crossing the map. If no safe survey is available the
            // ordinary job list below still includes distant wells.
            const local = TR_ECON_GROWTH && trucks.length>=4 && view.now<480000;
            const outerJobs=jobs.filter(j=>{
                if (j.stat==="A0ResourceExtractor") return !local || trEconDistance(truck,j.point)<=24;
                return j.anchor && j.stat==="GuardTower1";
            });
            if (outerJobs.some(j=>trEconBuild(view,truck,j)) || trEconScout(view,truck,true)) continue;
        }
        if (jobs.some(job=>trEconBuild(view,truck,job))) continue;
        const unfinished=view.structs.filter(s => s.status!==BUILT && trEconDistance(s,truck)<8
            && trEconRouteOpen(view,truck,s,true)
            && !trEconOrders().some(o=>o.kind==="help" && o.target===s.id));
        if (unfinished.length) {
            const s=unfinished.sort((a,b)=>trEconDistance(a,truck)-trEconDistance(b,truck))[0];
            if (trEconSubmit(view,{key:"economy/help/"+s.id,kind:"help",target:s.id,x:s.x,y:s.y,priority:0.59},truck,0)) continue;
        }
        if (!saturated || explorer) {
            trEconScout(view,truck);
        } else if (trEconDistance(truck,view.home)>14 && trEconRouteOpen(view,truck,view.home)) {
            const assembly=trSafeWaypoint(view,truck,[view.home]);
            if (assembly) trEconSubmit(view,{key:"economy/standby/"+truck.id,kind:"move",
                x:assembly.x,y:assembly.y,priority:0.56},truck,0,{survey:true,standby:true});
        }
    }
    const ready=view.droids.filter(trEconArmed).length;
    // Give critical upgrades a chance before a factory consumes the next
    // power increment. Keep early production first during a defense alarm.
    const canInvest=ready>=6 && ((strategy.needs || {}).defense || 0)<0.6;
    if (!trEconNextUpgrade(view,strategy)) {
        if (canInvest) trEconResearch(view,ready>=12 ? plans : plans.filter(p=>p.priority>=0.9));
        trEconProduce(view,strategy);
        if (!canInvest || ready<12) trEconResearch(view,plans);
    }
    return {budget:trEconBudget(view),fronts:offers,capabilities:plans.slice(0,5).map(p=>({
        goal:p.goal, power:p.power, criticalPoints:p.criticalPoints, next:p.next[0] && p.next[0].id}))};
}

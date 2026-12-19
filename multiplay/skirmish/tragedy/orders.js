// The dispatcher calls this adapter once per paid final gesture.
function trActors(intent, view) {
    const own = view.droids.concat(view.structs);
    return intent.actors.map(id => own.find(o => o.id === id && o.player === me));
}
function trOwnTarget(intent, view) {
    if (typeof intent.target !== "number") return null;
    return view.droids.concat(view.structs).find(o => o.player === me && o.id === intent.target);
}
function trDesignKey(d) { return d.body + "/" + d.prop + "/" + d.turret; }
function trKnownDesign(intent, view) {
    const d = intent.design;
    if (!d) return false;
    if (trMotor.designs[trDesignKey(d)]) return true;
    return view.templates.some(t => t.body === d.body && t.propulsion === d.prop &&
        ((t.weapons && t.weapons.length === 1 && t.weapons[0] === d.turret) || t.construct === d.turret ||
            t.repair === d.turret || t.sensor === d.turret));
}
function trIsModule(stat) { return stat === "A0FacMod1" || stat === "A0PowMod1" || stat === "A0ResearchModule1"; }
function trCanIssue(intent, view) {
    if (intent.expires <= view.now) return false;
    if (typeof trPlannerPermit === "function" && !trPlannerPermit(intent, view.now)) return false;
    if (typeof trReconPermit === "function" && !trReconPermit(intent, view.now, view)) return false;
    if (typeof trTacticsCanIssue === "function" && !trTacticsCanIssue(intent, view.now)) return false;
    const actors = trActors(intent, view);
    if (intent.kind === "look") return trInside(intent.x, intent.y);
    if (!actors.length || actors.some(o => !o)) return false;
    const a = actors[0];
    if (intent.kind === "produce") {
        const d = intent.design;
        if (actors.length !== 1 || !d || !trIdle(a) || ![FACTORY, CYBORG_FACTORY, VTOL_FACTORY].includes(a.stattype)) return false;
        return [d.body,d.prop,d.turret].every(trHasComponent) &&
            (trKnownDesign(intent, view) || view.structs.some(s => s.stattype === HQ && s.status === BUILT));
    }
    if (intent.kind === "research") {
        return actors.length === 1 && a.stattype === RESEARCH_LAB && trIdle(a) && view.techs.some(t => t.id === intent.stat);
    }
    if (!actors.every(o => o.type === DROID)) return false;
    // A route may have become unsafe during selection or a camera gesture.
    if (view.risks && view.risks.length && intent.key.startsWith("economy/") &&
            ["move","build","help"].includes(intent.kind)) {
        const coreWork=intent.kind==="help" || (intent.kind==="build" && intent.stat!=="A0ResourceExtractor") ||
            intent.key.startsWith("economy/wing/") || intent.key.startsWith("economy/yard/");
        if (actors.some(d=>!trEconRouteOpen(view,d,intent,coreWork))) {
            dump("TRRISK "+JSON.stringify({t:view.now,event:"blocked",key:intent.key}));
            return false;
        }
    }
    // A fresh alert while assembling a selection invalidates a long march.
    // Leave the choice of a new order and its full input cost to the planner.
    if (intent.advance && intent.kind==="move" && trMarchAlert(view,actors)) return false;
    if (intent.kind === "hold") return true;
    if (intent.kind === "build") {
        if (actors.length !== 1 || a.droidType !== DROID_CONSTRUCT || !trInside(intent.x, intent.y) || !trHasStructure(intent.stat)) return false;
        if (trIsModule(intent.stat)) return view.structs.some(s => s.x === intent.x && s.y === intent.y && s.status === BUILT);
        if (intent.stat === "A0ResourceExtractor") return view.oil.some(p => p.x === intent.x && p.y === intent.y) && !trOilOccupied(view,intent.x,intent.y);
        return trKnownTile(intent.x, intent.y);
    }
    if (intent.kind === "scout" || intent.kind === "move") return trInside(intent.x, intent.y);
    if (intent.kind === "attack") return !!trContactObject(intent.target, view);
    if (intent.kind === "repair") {
        if (intent.target == null) return true;
        const target = trOwnTarget(intent,view);
        if (!target) return false;
        if (target.type === DROID) return actors.every(d => d.droidType === DROID_REPAIR && d.id !== target.id);
        return target.type === STRUCTURE && actors.every(d => d.droidType === DROID_CONSTRUCT);
    }
    if (intent.kind === "rearm") return actors.every(o => o.isVTOL) && (intent.target == null ||
        (!!trOwnTarget(intent,view) && trOwnTarget(intent,view).stattype === REARM_PAD));
    if (intent.kind === "help") {
        const s = trOwnTarget(intent,view);
        return s && s.type === STRUCTURE && s.status !== BUILT && actors.every(o => o.droidType === DROID_CONSTRUCT);
    }
    if (intent.kind === "support") return !!trOwnTarget(intent,view);
    return false;
}
function trSendGesture(intent, view) {
    if (!trCanIssue(intent, view)) return false;
    const actors = trActors(intent, view);
    const a = actors[0];
    if (intent.kind === "look") { trSetCamera(intent.x, intent.y); return true; }
    if (intent.kind === "research") {
        return enumResearch().some(r=>r.id===intent.stat) && pursueResearch(a,intent.stat);
    }
    if (intent.kind === "produce") {
        const d = intent.design;
        // The native API may remove a same-named template from production.
        // Factory-scoped backend identity permits parallel builds of an identical design.
        return buildDroid(a, [d.body,d.prop,d.turret,a.id].join(" "), d.body, d.prop, "", "", d.turret);
    }
    if (intent.kind === "build") {
        if (!trIsModule(intent.stat) && !structureCanFit(intent.stat, intent.x, intent.y)) {
            intent.placementRejected=true;
            trBlockSite(intent.stat,intent.x,intent.y);
            return false;
        }
        return orderDroidBuild(a,DORDER_BUILD,intent.stat,intent.x,intent.y);
    }
    const own = trOwnTarget(intent, view);
    const enemy = intent.kind === "attack" ? trContactObject(intent.target, view) : null;
    let success = true;
    if (actors.length>1) intent.applied=[];
    for (const actor of actors) {
        let accepted = false;
        switch (intent.kind) {
        case "hold": accepted = orderDroid(actor,DORDER_STOP); break;
        case "move": accepted = orderDroidLoc(actor,DORDER_MOVE,intent.x,intent.y); break;
        // A single Alt-click is a patrol for VTOLs and a scout order
        // for ground units. The whole selection shares the destination.
        case "scout": accepted = orderDroidLoc(actor,actor.isVTOL ? DORDER_PATROL : DORDER_SCOUT,intent.x,intent.y); break;
        case "attack": accepted = orderDroidObj(actor,DORDER_ATTACK,enemy); break;
        case "repair":
            // Stock 4.7.0 orderdef.h: DORDER_DROIDREPAIR = 26. The JS backend
            // omits its symbolic name; validOrderForObj accepts the same UI order.
            accepted = own ? orderDroidObj(actor,own.type === DROID ? 26 : DORDER_REPAIR,own) : orderDroid(actor,DORDER_RTR);
            break;
        case "rearm": accepted = own ? orderDroidObj(actor,DORDER_REARM,own) : orderDroid(actor,DORDER_REARM); break;
        case "help": accepted = orderDroidObj(actor,DORDER_HELPBUILD,own); break;
        case "support": accepted = orderDroidObj(actor,DORDER_FIRESUPPORT,own); break;
        }
        if (!accepted) success = false;
        else if (intent.applied) intent.applied.push(actor.id);
    }
    return success;
}

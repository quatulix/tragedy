// Isolated test context in slot 1. This file is excluded from TRAGEDY.wz.
include("/multiplay/skirmish/tragedy/observe.js");

function trAuditSight(raw, ticket, witness) {
    dump("ACQUIRED " + JSON.stringify({t:gameTime, id:raw.id, x:raw.x, y:raw.y, ticket:ticket}));
}
function probeTick() {
    const view = trObserve();
    dump("FRAME " + JSON.stringify({t:view.now, oil:view.oil, blips:view.blips,
        contested:view.contestedOil, free:view.freeOilNow,
        blocked:view.oil.filter(p=>trOilOccupied(view,p.x,p.y)),
        contacts:view.contacts.map(c=>({id:trContactObject(c.id,view).id, role:c.role, x:c.x, y:c.y}))}));
}
function eventGameLoaded() { setTimer("probeTick",100); }

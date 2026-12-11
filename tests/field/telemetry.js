// Test entry point. Production sources are included byte-for-byte; this namespace
// samples existing planner state and has no path back into the engine or the bot.
include("/multiplay/skirmish/tragedy.js");
namespace("field_");
function field_eventStartLevel() { setTimer("fieldRead", 200); }
function field_eventDroidBuilt(droid, factory) {
    if (droid.player === me && factory && factory.stattype === CYBORG_FACTORY && droid.droidType === DROID_CONSTRUCT)
        dump("FIELD_ENGINEER " + JSON.stringify({t:gameTime, id:droid.id, factory:factory.id,
            body:droid.body, propulsion:droid.propulsion}));
}
function field_eventStructureBuilt(structure, builder) {
    if (structure.player === me && builder)
        dump("FIELD_COMPLETION " + JSON.stringify({t:gameTime, id:structure.id, builder:builder.id,
            type:structure.stattype, x:structure.x, y:structure.y}));
}
function fieldRead() {
    const m = trTacticalMemory;
    const model = trPlanCache.strategy, profile = model && model.profiles[2];
    const airport = profile && profile.air, rush = profile && profile.rush;
    const contacts = trLens.cache ? trLens.cache.contacts : [];
    dump("FIELD_PLAN " + JSON.stringify({t:gameTime, hurt:m.hurt, parked:m.parked,
        orders:m.orders, squads:m.squads, operations:m.rendezvous,
        air:airport ? {score:airport.score,active:airport.active} : null,
        rush:rush ? {score:rush.score,active:rush.active,high:rush.high} : null,
        defense:model ? model.needs.defense : 0,
        alarms:Object.values(trAlarms).map(a=>({id:a.id,time:a.time})),
        groundOwners:contacts.filter(c=>c.role==="combat" && c.kind==="droid").map(c=>c.player),
        contacts:contacts.map(c=>c.role)}));
}

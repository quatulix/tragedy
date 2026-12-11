// The offline skirmish host occupies slot 0. Free its starting position for a bot duel.
function eventGameInit()
{
    transformPlayerToSpectator(0);
}

// Test-only, read-only observations. Nothing from this context is sent to either AI.
const oilWindowEnd = 480000;
const sampledFoundations = {};
let oilSamples = 0;

function eventStartLevel()
{
    receiveAllEvents(true);
    dump("BENCH_DERRICK_TRACE " + JSON.stringify({t: gameTime, foundationInterval: 10000}));
    setTimer("sampleDerricks", 10000);
}

function derrickEvent(event, structure)
{
    dump("BENCH_DERRICK " + JSON.stringify({t: gameTime, event: event, slot: structure.player,
        id: structure.id, x: structure.x, y: structure.y}));
}

function sampleDerricks()
{
    const players = [];
    for (let slot = 1; slot < maxPlayers; slot++) {
        let completed = 0;
        for (const structure of enumStruct(slot, RESOURCE_EXTRACTOR)) {
            if (structure.status === BUILT) completed++;
            else if (!sampledFoundations[structure.id] && gameTime < oilWindowEnd) {
                sampledFoundations[structure.id] = true;
                derrickEvent("foundation_seen", structure);
            }
        }
        players.push({slot: slot, completedOil: completed});
    }
    oilSamples++;
    if (oilSamples % 3 === 0) dump("BENCH_OIL " + JSON.stringify({t: gameTime, players: players}));
    if (gameTime >= oilWindowEnd) removeTimer("sampleDerricks");
}

function eventStructureBuilt(structure)
{
    if (gameTime < oilWindowEnd && structure.player !== 0 && structure.stattype === RESOURCE_EXTRACTOR)
        derrickEvent("completed", structure);
}

function eventDestroyed(object)
{
    if (gameTime >= oilWindowEnd) return;
    if (object.type === STRUCTURE && object.player !== 0 && object.stattype === RESOURCE_EXTRACTOR)
        derrickEvent("destroyed", object);
    if (object.type === DROID && object.droidType === DROID_CONSTRUCT) {
        dump("BENCH_CONSTRUCTOR_LOSS " + JSON.stringify({t: gameTime, slot: object.player, id: object.id,
            x: object.x, y: object.y}));
    }
}

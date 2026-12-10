// Separate observer context. Only schedules native saves and writes evidence.
var checkpointFactory = null;
var checkpointTemplate = null;
var checkpointTime = -1;
var resumedAt = -1;
var resumedSave = false;
var watched = false;
function watchFactory() {
    if (checkpointTime < 0) {
        for (const f of enumStruct(1, FACTORY)) {
            const product = getDroidProduction(f);
            if (!product) continue;
            checkpointFactory = f.id;
            checkpointTemplate = [product.body,product.propulsion,(product.weapons || []).map(w=>w.id || w)];
            checkpointTime = gameTime;
            dump("MID " + JSON.stringify({t:gameTime,f:f.id,design:checkpointTemplate}));
            if (!autoSave()) dump("SAVE_FAILED");
            break;
        }
    } else if (resumedAt >= 0 && !resumedSave && gameTime >= resumedAt + 2200) {
        resumedSave = true;
        if (!autoSave()) dump("SAVE_FAILED");
        dump("SECOND " + JSON.stringify({t:gameTime}));
    }
}
function eventGameLoaded() {
    receiveAllEvents(true);
    if (!watched) {
        setTimer("watchFactory",100);
        watched = true;
    } else if (checkpointTime >= 0) {
        resumedAt = gameTime;
        dump("RESUMED " + JSON.stringify({t:gameTime,f:checkpointFactory}));
    }
}
function eventDroidBuilt(d, f) {
    if (resumedAt >= 0 && f && f.id === checkpointFactory) {
        dump("DELIVERED " + JSON.stringify({t:gameTime,f:f.id,id:d.id,
            design:[d.body,d.propulsion,(d.weapons || []).map(w=>w.id || w)]}));
    }
}

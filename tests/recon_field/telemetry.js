include("/multiplay/skirmish/recon-audit.js");
include("/multiplay/skirmish/tragedy.js");
namespace("rf_");
function rf_eventStartLevel() { setTimer("rfRead", 100); }
function rfRead() {
    const v = trLens.cache;
    if (!v) return;
    dump("RF_VIEW " + JSON.stringify({t:v.now, camera:v.camera, radar:v.blips, contacts:v.contacts}));
}


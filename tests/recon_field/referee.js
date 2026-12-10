// Slot 0 prepares the board. It never calls into, or communicates with, slot 1.
var rfUnits = {};
function eventGameInit() { transformPlayerToSpectator(0); }
function eventStartLevel() { queue("rfPrepare", 100); }

function rfUnit(key, player, x, y, turret, propulsion) {
    const d = addDroid(player, x, y, key, "Body1REC", propulsion || "wheeled01", "", "", turret);
    if (!d) throw new Error("Cannot place " + key);
    rfUnits[key] = [player, d.id];
    return d;
}

function rfPrepare() {
    for (const o of enumDroid(1).concat(enumStruct(1))) removeObject(o, false);
    const p = startPositions[1];
    // Keep an inactive mechanic alive while the radar observation matures.
    rfUnit("mechanic", 1, p.x, p.y, "LightRepair1");
    const hq = addStructure("A0CommandCentre", 1, (p.x + 31) * 128, (p.y + 20) * 128);
    const detector = addStructure("Sys-RadarDetector01", 1, (p.x + 2) * 128, (p.y + 2) * 128);
    if (!hq || !detector) throw new Error("Cannot place radar infrastructure");
    rfUnit("emitter", 2, p.x + 16, p.y + 2, "SensorTurret1Mk1");
    setTimer("rfSample", 100);
    queue("rfDeploy", 8000);
    queue("rfFinish", 30000);
}

function rfDeploy() {
    const p = startPositions[1];
    const scout = RECON_SCENE === "air"
        ? rfUnit("scout", 1, p.x + 23, p.y + 10, "Rocket-VTOL-Sunburst", "V-Tol")
        : rfUnit("scout", 1, p.x + 3, p.y + 1, "SensorTurret1Mk1");
    const reserve = rfUnit("reserve", 1, p.x - 1, p.y, "MG1Mk1");
    dump("RF_DEPLOY " + JSON.stringify({t:gameTime, ids:rfUnits, home:[p.x,p.y],
        scout:[scout.x,scout.y,scout.health],reserve:[reserve.x,reserve.y,reserve.health]}));
}

function rfSample() {
    const emitter = getObject(DROID, 2, rfUnits.emitter[1]);
    if (!emitter) return;
    const positionIsBlip = enumBlips(1).some(b=>b.x===emitter.x && b.y===emitter.y);
    const seen = enumDroid(2, DROID_ANY, 1).some(d=>d.id===emitter.id);
    function unit(key) {
        const ids = rfUnits[key], d = ids && getObject(DROID, ids[0], ids[1]);
        return d ? [d.x,d.y,d.order,d.health] : null;
    }
    dump("RF_WORLD " + JSON.stringify({t:gameTime, emitter:[emitter.x,emitter.y],
        partial:positionIsBlip,seen:seen,scout:unit("scout"),reserve:unit("reserve")}));
}
function rfFinish() { gameOverMessage(false); }



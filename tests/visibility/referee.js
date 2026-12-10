// Test setup in slot 0, independent of the observation probe in slot 1.
var referenceActors = {};
function labTruck(player, x, y) {
    return addDroid(player, x, y, "Fixture truck", "Body1REC", "wheeled01", "", "", "Spade1Mk1");
}
function eventGameLoaded() {
    const start = startPositions[1], x=start.x, y=start.y;
    // GTYPE_SAVE_START can restore the map's original buildings before MP base cleanup.
    // Leave only the intended local witness. A distant truck keeps slot 1 in the game.
    for (const s of enumStruct(1)) removeObject(s,false);
    for (const d of enumDroid(1)) removeObject(d,false);
    labTruck(1,x+36,y+36);
    // Removal is queued in 4.7.0. Wait until the old HQ's slot becomes free.
    queue("createFixture",300);
}
function createFixture() {
    const start = startPositions[1], x=start.x, y=start.y;
    if (VIS_CASE === "derrick") {
        referenceActors.tile={x:x+1,y:y};
        const w=labTruck(1,x,y);
        referenceActors.witness=w.id;
        referenceActors.witnessType=w.type;
        addFeature("OilResource",x+1,y);
        const d=addStructure("A0ResourceExtractor",2,(x+1)*128+64,y*128+64);
        if (!d || d.x!==x+1 || d.y!==y) throw new Error("Cannot place witness-adjacent enemy derrick");
        referenceActors.near=d.id;
        referenceActors.withdrawAt=gameTime+3000;
        referenceActors.destroyAt=gameTime+5200;
        referenceActors.returnAt=gameTime+7100;
        dump("OBJECTS " + JSON.stringify(referenceActors));
        setTimer("labSave",2200);
        queue("withdrawWitness",3000);
        queue("destroyDerrick",5200);
        queue("returnWitness",7100);
        return;
    }
    let witness;
    if (VIS_CASE === "vtol") {
        witness=addDroid(1,x-1,y,"VTOL witness","Body1REC","V-Tol","","","Rocket-VTOL-Sunburst");
    } else if (VIS_CASE === "satellite") {
        witness=addStructure("A0Sat-linkCentre",1,(x+28)*128,(y+20)*128);
    } else if (VIS_CASE === "blip" || VIS_CASE === "ecm") {
        const hq=addStructure("A0CommandCentre",1,(x+31)*128,(y+20)*128);
        if (!hq) throw new Error("Cannot place distant minimap HQ");
        witness=VIS_CASE === "blip"
            ? addDroid(1,x+15,y,"Detector","Body1REC","wheeled01","","","RadarDetector")
            : addDroid(1,x+7,y,"Ordinary sensor","Body1REC","wheeled01","","","SensorTurret1Mk1");
    } else {
        witness=labTruck(1,x,y);
    }
    referenceActors.witness=witness.id;
    referenceActors.witnessType=witness.type;
    if (VIS_CASE === "blip") {
        referenceActors.near=addDroid(2,x+1,y,"Active sensor","Body1REC","wheeled01","","","SensorTurret1Mk1").id;
    } else if (VIS_CASE === "ecm") {
        referenceActors.near=addDroid(2,x+1,y,"Enemy jammer","Body1REC","wheeled01","","","ECM1TurretMk1").id;
    } else {
        referenceActors.near=labTruck(2,x+1,y).id;
    }
    referenceActors.far=labTruck(2,x+18,y+12).id;
    referenceActors.well=addFeature("OilResource",x,y+1).id;
    referenceActors.withdrawAt=gameTime+5200;
    dump("OBJECTS " + JSON.stringify(referenceActors));
    setTimer("labSave",2200);
    queue("withdrawWitness",5200);
}
function labSave() {
    if (!autoSave()) dump("SAVE_FAILED");
}
function withdrawWitness() {
    const ownWitness = getObject(referenceActors.witnessType,1,referenceActors.witness);
    if (ownWitness) removeObject(ownWitness,false);
}
function destroyDerrick() {
    const derrick=getObject(STRUCTURE,2,referenceActors.near);
    if (!derrick) throw new Error("Expected existing enemy derrick");
    removeObject(derrick,false);
}
function returnWitness() {
    const start=startPositions[1];
    labTruck(1,start.x,start.y);
}

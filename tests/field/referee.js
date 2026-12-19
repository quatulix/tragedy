// Slot 0 owns the initial fixtures and the independent engine oracle.
var fieldIDs = {};
function eventGameInit() { transformPlayerToSpectator(0); }
function eventStartLevel() { queue("fieldStart", 100); }

function fieldUnit(key, player, x, y, prop, turret) {
    const obj = addDroid(player, x, y, key, "Body1REC", prop, "", "", turret);
    if (!obj) throw new Error("Cannot place " + key);
    fieldIDs[key] = [DROID, player, obj.id];
    return obj;
}
function fieldBuilding(key, player, x, y, stat) {
    const obj = addStructure(stat, player, x * 128, y * 128);
    if (!obj) throw new Error("Cannot place " + key);
    fieldIDs[key] = [STRUCTURE, player, obj.id];
    return obj;
}
function fieldStart() {
    const p = startPositions[1], x = p.x, y = p.y;
    for (const o of enumDroid(1).concat(enumStruct(1))) removeObject(o, false);
    if (FIELD_CASE === "service") {
        fieldBuilding("shop", 1, x - 3, y, "A0RepairCentre3");
        fieldBuilding("pad", 1, x + 3, y, "A0VtolPad");
        const tank = fieldUnit("patient", 1, x - 6, y + 3, "wheeled01", "MG1Mk1");
        const plane = fieldUnit("aircraft", 1, x + 6, y + 3, "V-Tol", "MG1-VTOL");
        // Only wound each fixture once. All subsequent recovery is native.
        setHealth(tank, 30);
        setHealth(plane, 40);
    } else if (FIELD_CASE === "traffic") {
        // Simulate production congestion. The player gets no assembly
        // point, target or assistance in leaving the starting tile.
        for (let i = 0; i < 12; i++)
            fieldUnit("unit" + i, 1, x + 2, y + 2, "wheeled01", "MG1Mk1");
    } else if (FIELD_CASE === "coordination") {
        fieldBuilding("uplink", 1, x - 2, y - 3, "A0Sat-linkCentre");
        fieldBuilding("target", 2, x + 5, y, "A0LightFactory");
        fieldUnit("mechanic", 1, x + 1, y + 1, "wheeled01", "LightRepair1");
        // Give the normal player camera and uplink time to establish a genuine
        // ticket before either new squad needs a movement order.
        queue("fieldDeploy", 3500);
    } else if (FIELD_CASE === "recovery") {
        fieldBuilding("cyborgFactory", 1, x + 1, y + 1, "A0CyborgFactory");
        const designs = enumTemplates(1).filter(t => t.id === "Cyb-ComEng" || t.construct === "CyborgSpade");
        const buildings = enumStruct(1);
        dump("FIELD_RECOVERY_SETUP " + JSON.stringify({t:gameTime, droids:enumDroid(1).length,
            structures:buildings.length, trackedFactories:buildings.filter(s=>s.stattype === FACTORY).length,
            readyCyborgFactories:buildings.filter(s=>s.stattype === CYBORG_FACTORY && s.status === BUILT).length,
            templates:designs.map(t=>({id:t.id, body:t.body, propulsion:t.propulsion, construct:t.construct})),
            power:playerPower(1), tech:getMultiTechLevel()}));
    } else if (FIELD_CASE === "ground-pressure") {
        fieldBuilding("uplink", 1, x - 2, y - 3, "A0Sat-linkCentre");
        fieldBuilding("target", 1, x + 2, y + 2, "A0PowerGenerator");
        fieldUnit("mechanic", 1, x - 2, y + 1, "wheeled01", "LightRepair1");
        queue("fieldGround", 12000);
    } else {
        fieldBuilding("uplink", 1, x - 2, y - 3, "A0Sat-linkCentre");
        fieldUnit("mechanic", 1, x + 1, y + 1, "wheeled01", "LightRepair1");
        queue("fieldAir", 12000);
    }
    dump("FIELD_FIXTURE " + JSON.stringify(fieldIDs));
    const anchors = {};
    for (const key of Object.keys(fieldIDs)) {
        const id = fieldIDs[key], obj = getObject(id[0], id[1], id[2]);
        anchors[key] = {x:obj.x, y:obj.y, health:obj.health};
    }
    dump("FIELD_ANCHORS " + JSON.stringify(anchors));
    setTimer("fieldSample", 500);
    const duration = {"ground-pressure": 35000, traffic: 32000};
    queue("fieldFinish", duration[FIELD_CASE] || 120000);
}
function fieldAir() {
    const p = startPositions[1];
    fieldBuilding("enemyPad", 2, p.x + 5, p.y, "A0VtolPad");
    fieldUnit("enemyAir1", 2, p.x + 4, p.y - 2, "V-Tol", "MG1-VTOL");
    fieldUnit("enemyAir2", 2, p.x + 5, p.y - 2, "V-Tol", "MG1-VTOL");
    dump("FIELD_DEPLOY " + JSON.stringify(fieldIDs));
}
function fieldGround() {
    const p = startPositions[1], ref = fieldIDs.target;
    const target = getObject(ref[0], ref[1], ref[2]);
    const first = fieldUnit("enemyGround1", 2, p.x + 4, p.y - 2, "wheeled01", "MG1Mk1");
    const second = fieldUnit("enemyGround2", 2, p.x + 5, p.y - 2, "wheeled01", "MG1Mk1");
    if (!orderDroidObj(first, DORDER_ATTACK, target) || !orderDroidObj(second, DORDER_ATTACK, target)) {
        throw new Error("Ground pressure could not target the generator");
    }
    dump("FIELD_DEPLOY " + JSON.stringify(fieldIDs));
    queue("fieldGroundClear", 5000);
}
function fieldGroundClear() {
    for (const key of ["enemyGround1", "enemyGround2"]) {
        const [type, player, id] = fieldIDs[key], droid = getObject(type, player, id);
        if (droid) removeObject(droid, false);
    }
}
function fieldDeploy() {
    const p = startPositions[1];
    for (let i = 0; i < 3; i++) {
        fieldUnit("near" + i, 1, p.x + 14, p.y + 3 + i, "hover01", "MG1Mk1");
        fieldUnit("far" + i, 1, p.x + 22, p.y + 3 + i, "wheeled01", "MG1Mk1");
    }
    dump("FIELD_DEPLOY " + JSON.stringify(fieldIDs));
}
function fieldSample() {
    const units = {};
    for (const key of Object.keys(fieldIDs)) {
        const id = fieldIDs[key], obj = getObject(id[0], id[1], id[2]);
        if (obj && obj.type === DROID) units[key] = [obj.x, obj.y, obj.health, obj.order,
            obj.weapons.length ? obj.weapons[0].armed : null,
            obj.weapons.length ? obj.weapons[0].lastFired : null];
    }
    const ref = fieldIDs.target, target = ref ? getObject(ref[0],ref[1],ref[2]) : null;
    const sample = {t:gameTime, units:units, targetHealth:target ? target.health : null};
    if (FIELD_CASE === "recovery") {
        sample.constructors = enumDroid(1,DROID_CONSTRUCT).map(d=>({id:d.id, x:d.x, y:d.y,
            building:d.order===DORDER_BUILD || d.order===DORDER_HELPBUILD, body:d.body, prop:d.propulsion}));
    }
    dump("FIELD_WORLD " + JSON.stringify(sample));
}
function fieldFinish() { gameOverMessage(false); }

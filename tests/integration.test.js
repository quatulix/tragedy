const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.join(__dirname, "..", "multiplay", "skirmish");

function runtime(extra = {}) {
    const calls = [];
    const s = Object.assign({gameTime: 102, me: 1, maxPlayers: 4, mapWidth: 80, mapHeight: 80,
        ALLIES: -3, allianceExistsBetween: (a,b) => a===b || b===2, dump: line => calls.push(line)}, extra);
    vm.createContext(s);
    for (const file of ["world","opponents","tactics","planner"]) {
        vm.runInContext(fs.readFileSync(path.join(root,"tragedy",file+".js"),"utf8"),s);
    }
    return {s,calls};
}

test("accepted rescue temporarily supersedes queued economic orders for exactly its actors",()=>{
    const {s} = runtime({trEconomyOrder:()=>{}});
    s.trOnOrder({key:"tac/unit/41",actors:[41],kind:"move",priority:1},true);
    assert.equal(s.trPlannerPermit({key:"economy/oil",actors:[41]},5000),false);
    assert.equal(s.trPlannerPermit({key:"economy/oil",actors:[42]},5000),true);
    assert.equal(s.trPlannerPermit({key:"economy/oil",actors:[41]},5102),true);
});

test("a confirmed opponent profile translates to investment and logs only transitions",()=>{
    const {s,calls}=runtime();
    const model={profiles:{3:{air:{active:true,score:0.91}}},fronts:[{enemies:{3:true}}],needs:{defense:0.8},reserve:0.2};
    assert.equal(s.trPolicy(model).needs.antiAir,0.91);
    s.trPolicy(model);
    assert.equal(calls.length,1);
    model.profiles[3].air.active=false;
    assert.equal(s.trPolicy(model).needs.antiAir,undefined);
    assert.equal(calls.length,2);
});

test("a team beacon is a short-lived area request, never a contact or a pledge of troops",()=>{
    const {s}=runtime();
    s.trTeamBeacon(10,12,3,1);
    s.trTeamBeacon(20,30,2,1);
    const view=s.trUpdateWorld({now:200});
    assert.equal(view.allyObjectives.length,1);
    assert.equal(view.allyObjectives[0].from,2);
    assert.equal(view.allyObjectives[0].id,undefined);
    assert.equal(s.trUpdateWorld({now:30200}).allyObjectives.length,0);
});

test("release entry resolves its dependencies; prohibited engine powers are absent in every production module",()=>{
    const entry=fs.readFileSync(path.join(root,"tragedy.js"),"utf8");
    const files=[...entry.matchAll(/include\("\/multiplay\/skirmish\/(.*?)"\)/g)].map(m=>m[1]);
    assert.deepEqual(files.map(f=>path.basename(f)).sort(),
        ["economy.js","motor.js","observe.js","opponents.js","orders.js","planner.js","recon.js","rules.js","tactics.js","world.js"]);
    const grants=/\b(?:setPower|setPowerModifier|setPowerStorageMaximum|addDroid|addStructure|addFeature|completeResearch|completeAllResearch|enableResearch|enableStructure|makeComponentAvailable|setHealth|removeObject|donateObject|setDroidLimit|setStructureLimits|setAlliance|addSpotter|setRevealStatus|setReveal|safeDest|derrickPositions|receiveAllEvents|selectedPlayer|hackNetOff|fireWeaponAtLoc|fireWeaponAtObj|Upgrades|eval|Function)\b/;
    const writes=/\b(?:buildDroid|orderDroid\w*|pursueResearch|activateStructure|setAssemblyPoint)\s*\(/;
    for (const name of ["tragedy.js",...files]) {
        const code=fs.readFileSync(path.join(root,name),"utf8").replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g,"");
        assert.doesNotMatch(code,grants,name);
        if (name!=="tragedy/orders.js") assert.doesNotMatch(code,writes,name);
        new vm.Script(code,{filename:name});
    }
});

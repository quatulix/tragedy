const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function scene() {
    const intents = [];
    const scout = {id:7,role:"combat",health:100,x:20,y:20,weapons:[{id:"MG1Mk1"}]};
    const guard = {id:9,role:"combat",health:100,x:11,y:10,weapons:[{id:"MG1Mk1"}]};
    const view = {now:0,width:72,height:72,home:{x:10,y:10},camera:{x:10,y:10},
        structs:[],contacts:[],blips:[{x:26,y:22}],droids:[scout,guard],freeOilNow:[],contestedOil:[]};
    const engine = {trSubmit:i=>{intents.push(i);return true;},trWitnesses:units=>units,
        trTerrainAt:()=>null,dump:()=>{}};
    vm.createContext(engine);
    for (const name of ["opponents","tactics","recon"]) {
        vm.runInContext(fs.readFileSync(path.join(__dirname,"../multiplay/skirmish/tragedy",name+".js"),"utf8"),engine);
    }
    function tick(t) {view.now=t;engine.trRecon(view,{fronts:[]});}
    function repeatRadar() {for(let t=0;t<=5000;t+=500) tick(t);}
    return {engine,view,scout,guard,intents,tick,repeatRadar};
}

test("radar requires persistence, a live witness and a spare defender",()=>{
    const f=scene();
    for(let t=0;t<5000;t+=500) f.tick(t);
    assert.equal(f.intents.length,0);
    f.view.droids=[f.scout];f.tick(5000);
    assert.equal(f.intents.length,0);
    f.view.droids.push(f.guard);f.tick(5500);
    assert.equal(f.intents[0].kind,"move");
    assert.deepEqual(Array.from(f.intents[0].actors),[7]);
    assert.equal(f.intents[0].target,undefined);
    assert.equal(f.engine.trReconPermit({key:"tac/group",kind:"attack",actors:[7]},5500,f.view),false);
    assert.equal(f.engine.trReconPermit({key:"tac/unit/7",kind:"repair",actors:[7]},5500,f.view),true);
});

test("a real arrival, hold and camera gesture precede reporting newly visible free oil",()=>{
    const f=scene();f.repeatRadar();
    const drive=f.intents.at(-1);f.engine.trReconOrder(drive,true);
    f.scout.x=drive.x;f.scout.y=drive.y;f.tick(5500);
    assert.equal(f.intents.at(-1).kind,"hold");
    f.engine.trReconOrder(f.intents.at(-1),true);f.tick(6000);
    assert.equal(f.intents.at(-1).kind,"look");
    f.engine.trReconOrder(f.intents.at(-1),true);f.view.camera={x:f.scout.x,y:f.scout.y};
    f.view.freeOilNow=[{x:25,y:21}];f.tick(7500);
    assert.equal(f.engine.trReconState.last.status,"free-oil");
    assert.equal(f.engine.trReconFreeOil(7500).x,25);
    assert.equal(f.engine.trReconFreeOil(28000),null);
});

test("a fading radar signal cannot become a guessed structure or target handle",()=>{
    const f=scene();f.view.blips=[{x:34,y:22}];f.repeatRadar();
    assert.equal(f.intents.length,1);f.engine.trReconOrder(f.intents[0],true);
    f.view.blips=[];f.tick(7800);
    assert.equal(f.engine.trReconState.last.status,"radar-faded");
    assert.equal(f.engine.trReconFreeOil(7800),null);
    assert.equal(f.engine.trReconAssigned(7),false);
    assert.ok(f.intents.every(i=>i.target===undefined));
});

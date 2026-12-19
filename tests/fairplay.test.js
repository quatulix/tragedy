// Run with node --test tests/fairplay.test.js. No engine or game state is changed.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function stock() {
    const calls = [], logs = [], own = [], buildings = [], abroad = [], blips = [], completed = [], audits = [];
    const engine = {gameTime:0,me:0,maxPlayers:3,alliancesType:0,startPositions:[{x:15,y:15}],mapWidth:50,mapHeight:40,
        MapTiles:Array.from({length:40},()=>Array.from({length:50},()=>({height:0,terrainType:0}))),
        enumDroid:()=>own, enumStruct:()=>buildings, enumBlips:()=>blips, enumResearch:()=>[{id:"R-A"}],
        enumFeature:(viewer,name)=>{assert.equal(viewer,0);assert.equal(name,"OilResource");return abroad.filter(o=>o.stattype===engine.OIL_RESOURCE);},
        getScrollLimits:()=>({x:0,y:0,x2:50,y2:40}),
        enumArea:(x,y,x2,y2,filter,seen)=>{assert.equal(seen,true);return abroad.filter(o=>o.type!==engine.FEATURE && o.player!==0 && (filter===engine.ENEMIES ? !engine.allianceExistsBetween(0,o.player) : filter===o.player));},
        enumTemplates:()=>[], playerPower:()=>1000, queuedPower:()=>10, structureIdle:()=>true,
        allianceExistsBetween:(a,b)=>a===b,componentAvailable:()=>true,isStructureAvailable:()=>true,
        structureCanFit:()=>true,enumRange:(x,y,r,p,seen)=>{assert.equal(seen,true);return abroad.filter(o=>Math.hypot(o.x-x,o.y-y)<=r);},
        trOnOrder:(i,ok)=>completed.push([i.key,ok]),trAuditSight:(o,id,w)=>audits.push([o.id,id,w&&w.id]),
        dump:s=>logs.push(s),getResearch:()=>({done:false}),makeTemplate:()=>({cost:60})};
    for (const [j,key] of ("FEATURE STRUCTURE DROID DROID_CONSTRUCT DROID_WEAPON DROID_CYBORG DROID_SENSOR HQ FACTORY " +
        "CYBORG_FACTORY VTOL_FACTORY RESOURCE_EXTRACTOR REARM_PAD DEFENSE POWER_GEN RESEARCH_LAB SAT_UPLINK BUILT "+
        "TER_WATER TER_CLIFFFACE OIL_RESOURCE DORDER_MOVE DORDER_SCOUT DORDER_ATTACK DORDER_RTR DORDER_REPAIR "+
        "DORDER_REARM DORDER_HELPBUILD DORDER_FIRESUPPORT DORDER_BUILD ALL_PLAYERS ENEMIES ALLIANCES_TEAMS ALLIANCES_UNSHARED").split(" ").entries()) engine[key]=j+1;
    for (const fn of ["orderDroidLoc","orderDroidObj","orderDroid","orderDroidBuild","buildDroid","pursueResearch"]) {
        engine[fn]=(...args)=>{calls.push([engine.gameTime,fn,...args]);return true;};
    }
    vm.createContext(engine);
    for (const name of ["observe","orders","motor"]) {
        vm.runInContext(fs.readFileSync(path.join(__dirname,"..","multiplay","skirmish","tragedy",name+".js"),"utf8"),engine);
    }
    const unit=(id,x=15,y=15)=>({id,x,y,player:0,type:engine.DROID,droidType:engine.DROID_CONSTRUCT,
        body:"Body1REC",propulsion:"wheeled01",weapons:[],health:100});
    const building=(id,type,x=15,y=15)=>({id,player:0,type:engine.STRUCTURE,stattype:type,status:engine.BUILT,x,y});
    function tick(t,drive=false){engine.gameTime=t;const view=engine.trObserve();if(drive)engine.trMotorTick(view);return view;}
    const intent=(key,kind,actors,extra={})=>({key,kind,actors,x:16,y:15,priority:0.5,expires:100000,...extra});
    const gestures=()=>logs.filter(s=>s.startsWith("TRGEST ")).map(s=>JSON.parse(s.slice(7)));
    return {engine,own,buildings,abroad,blips,completed,audits,calls,logs,unit,building,tick,intent,gestures};
}

function unleashed() {
    const s=stock();
    s.engine.REPAIR_FACILITY=100;
    for (const name of ["world","opponents","economy","tactics","planner"]) {
        vm.runInContext(fs.readFileSync(path.join(__dirname,"../multiplay/skirmish/tragedy",name+".js"),"utf8"),s.engine);
    }
    // Keep the mock's completion journal. The live planner owns this hook in game.
    s.engine.trOnOrder=(i,ok)=>s.completed.push([i.key,ok]);
    vm.runInContext(fs.readFileSync(path.join(__dirname,"../variants/unleashed.js"),"utf8"),s.engine);
    return s;
}

test("UNLEASHED can dispatch across a stack and exceed the human input budget",()=>{
    const s=unleashed(), a=s.engine;
    for(let id=1;id<=12;++id) s.own.push(s.unit(id));
    assert.equal(a.trEconStacked(s.tick(0),s.own[0]),false);
    for(let t=0;t<3000;t+=100){
        a.gameTime=t;
        for(const actor of s.own) a.trSubmit(s.intent("go-"+actor.id,"move",[actor.id],{x:42,y:33}));
        s.tick(t,true);
    }
    assert.equal(s.calls.length,360);
    assert.equal(s.calls.filter(c=>c[0]===0).length,12);
    assert.equal(s.gestures().length,0);
    assert.equal(s.completed.length,360);
});

test("UNLEASHED resolves conflicting orders once, then accepts new orders after load",()=>{
    const s=unleashed(), a=s.engine;
    s.own.push(s.unit(10));
    a.trSubmit(s.intent("march","move",[10]));
    a.trSubmit(s.intent("rescue","move",[10],{priority:1,x:4}));
    s.tick(0,true);
    assert.deepEqual(s.completed,[["rescue",true],["march",false]]);
    assert.equal(s.calls.length,1);
    a.trMotorLoad();
    a.trSubmit(s.intent("next","move",[10]));
    s.tick(100,true);
    assert.equal(s.calls.length,2);
});

test("UNLEASHED uses current seen-only contacts anywhere and revokes lost targets",()=>{
    const s=unleashed(), a=s.engine;
    s.own.push(s.unit(1,39,30));
    const enemy={...s.unit(2,40,30),player:1};
    s.abroad.push(enemy);
    const view=s.tick(0), ticket=view.contacts[0].id;
    assert.equal(a.trContactObject(ticket,view),enemy);
    assert.ok(a.trKnownTile(39,30));
    s.abroad.length=0;
    a.trSubmit(s.intent("obsolete","attack",[1],{target:ticket}));
    assert.equal(s.tick(100,true).contacts.length,0);
    assert.equal(a.trContactObject(ticket,view),null);
    assert.equal(s.calls.length,0);
    s.abroad.push(enemy);
    assert.notEqual(s.tick(200).contacts[0].id,ticket);
    const normal=stock();
    normal.own.push(normal.unit(1,39,30));
    normal.abroad.push(enemy);
    assert.equal(normal.tick(0).contacts.length,0);
});

test("UNLEASHED focuses wounded nearby threats, keeps an attack and ignores distant oil",()=>{
    const s=unleashed(), a=s.engine;
    const tank=(id,x,health)=>({...s.unit(id,x,15),health,droidType:a.DROID_WEAPON,
        weapons:[{name:"MG1Mk1"}],range:768,player:id>1?1:0});
    s.own.push(tank(1,15,100));
    s.abroad.push(tank(2,18,100),tank(3,19,25),{...s.building(4,a.RESOURCE_EXTRACTOR,44,30),player:1});
    for (const t of [0,500]) {
        const view=s.tick(t);
        a.trTacticalMemory.now=t;
        const groups=a.trFormGroups(view,s.own);
        assert.deepEqual(Object.keys(groups),[]);
        if (t===0) {
            const intent=a.trMotor.queue[0].intent;
            assert.equal(a.trContactObject(intent.target,view).id,3);
            a.trTacticsOrder(intent,true);
            a.trMotorTick(view);
        }
    }
    assert.equal(s.calls.length,1);
    assert.equal(a.trMotor.queue.length,0);
    s.abroad.splice(0,2);
    assert.ok(Object.keys(a.trFormGroups(s.tick(1000),s.own)).length>0);
});

test("UNLEASHED preserves a scout trip but can respond immediately to a home alarm",()=>{
    const s=unleashed(), a=s.engine;
    const d={...s.unit(10,36,32),order:a.DORDER_SCOUT};
    s.own.push(d);
    const view=s.tick(5100), m=a.trTacticalMemory;
    Object.assign(view,{alarms:[],maxPlayers:3,blips:[{x:29,y:28}]});
    m.orders["tac/unit/10"]={time:4000,signature:"scout|10|25,25",cooldown:12000};
    a.trUnleashedAdvance(view,[d]);
    assert.equal(a.trMotor.queue.length,0);
    view.contacts.push({role:"combat",kind:"droid",x:14,y:16});
    a.trUnleashedAdvance(view,[d]);
    assert.equal(a.trMotor.queue.length,1);
    const intent=a.trMotor.queue[0].intent;
    assert.deepEqual([intent.kind,intent.x,intent.y],["scout",14,16]);
});

test("UNLEASHED never searches unknown terrain when a placement fails",()=>{
    const s=unleashed(),a=s.engine;
    s.own.push(s.unit(10,14,15),s.unit(11,17,15));
    const view=s.tick(100),checked=[];
    a.structureCanFit=(name,x,y)=>{
        assert.ok(a.trKnownTile(x,y));
        checked.push([x,y]);
        return checked.length===2;
    };
    const choice=a.trSite(view,"A0LightFactory",14,15);
    assert.equal(checked.length,2);
    assert.notDeepEqual(checked[0],checked[1]);
    assert.deepEqual([choice.x,choice.y],checked[1]);
});

test("UNLEASHED reserves a single long survey and remembers visited locations",()=>{
    const s=unleashed(),a=s.engine;
    for(let i=1;i<=4;i++) {
        s.own.push(s.unit(i,15+i,15));
        s.buildings.push(s.building(10+i,a.RESOURCE_EXTRACTOR,10+i,14));
    }
    const view=s.tick(60000);
    view.alarms=[];
    a.trEconScout(view,s.own[0],false);
    a.trEconScout(view,s.own[1],false);
    const expeditions=a.trEconOrders().filter(o=>o.expedition);
    assert.equal(expeditions.length,1);
    const first=expeditions[0];
    a.trEconomyOrder(first,true);
    assert.equal(a.trLedger.explored[a.trTileKey(first)],view.now);
    a.trEconRelease(first,view.now,false);
    a.trEconScout(view,s.own[0],false);
    assert.notEqual(a.trTileKey(a.trEconOrders().find(o=>o.expedition)),a.trTileKey(first));
});

test("an identified foreign derrick teaches its location, not remote ownership changes",()=>{
    const s=stock(); s.own.push(s.unit(10));
    s.abroad.push({...s.building(22,s.engine.RESOURCE_EXTRACTOR,16,15),player:1});
    for(let t=0;t<=1000;t+=100) s.tick(t);
    let view=s.tick(1100);
    assert.ok(view.oil.some(p=>p.x===16&&p.y===15));
    assert.ok(s.engine.trOilOccupied(view,16,15));
    s.engine.trSetCamera(36,30); s.abroad.length=0;
    s.abroad.push({id:23,type:s.engine.FEATURE,stattype:s.engine.OIL_RESOURCE,x:16,y:15});
    view=s.tick(1200);
    assert.ok(s.engine.trOilOccupied(view,16,15));
    s.engine.trSetCamera(15,15);
    for(let t=1300;t<=2300;t+=100) view=s.tick(t);
    assert.equal(s.engine.trOilOccupied(view,16,15),false);
});

test("one global stream, short fatigue, rolling windows and independent wall clock",()=>{
    const s=stock(); s.buildings.push(s.building(11,s.engine.HQ));
    for(let t=0;t<=65500;t+=100){
        s.engine.gameTime=t;
        s.engine.trSubmit(s.intent("look-"+t,"look",[],{x:15,y:15,expires:t+250}));
        s.tick(t,true);
    }
    const g=s.gestures();
    assert.deepEqual(g.slice(0,12).map(e=>e.t),[0,100,200,300,400,500,600,700,800,900,1300,1700]);
    assert.ok(g.length>=300);
    g.forEach((v,i)=>{
        assert.ok(g.filter(a=>a.t<=v.t && a.t>v.t-1000).length<=10);
        assert.ok(g.filter(a=>a.t<=v.t && a.t>v.t-60000).length<=300);
        if(i)assert.ok(v.t-g[i-1].t>=100);
    });
});

test("fifteen inputs in two seconds also trigger immediate fatigue",()=>{
    const s=stock();
    for(const t of [0,100,200,300,400,500,600,700,800,1100,1200,1300,1400,1500,1600,1700,2000]){
        s.engine.gameTime=t;s.engine.trSubmit(s.intent("l"+t,"look",[],{x:15,y:15}));s.tick(t,true);
    }
    assert.deepEqual(s.gestures().slice(-2).map(g=>g.t),[1600,2000]);
});

test("T1 witness requires 1000ms of proof, remembers oil, revokes enemy handles",()=>{
    const s=stock();
    s.own.push(s.unit(12));
    s.abroad.push({...s.unit(40,16,15),player:1}, {id:60,player:12,type:s.engine.FEATURE,stattype:s.engine.OIL_RESOURCE,x:16,y:16});
    for(let t=0;t<1000;t+=100)assert.equal(s.tick(t).contacts.length,0);
    const v=s.tick(1000);
    assert.equal(v.contacts[0].role,"truck");assert.equal(typeof v.contacts[0].id,"string");
    const handle=v.contacts[0].id;assert.equal(v.oil.length,1);assert.equal(s.audits.length,2);
    assert.equal(s.engine.trContactObject(handle,v).id,40);
    s.abroad.splice(0);const next=s.tick(1100);
    assert.equal(next.contacts.length,0);assert.equal(s.engine.trContactObject(handle,next),undefined);
    assert.equal(next.oil.length,1);
});

test("remote unseen/blip-only world variations have no effect on planning view",()=>{
    function scenario(type){
        const s=stock();s.own.push(s.unit(1));s.buildings.push(s.building(20,s.engine.HQ));
        s.abroad.push({id:53,player:1,type,x:20,y:14,droidType:s.engine.DROID_CONSTRUCT});
        s.blips.push({x:20,y:14},{x:21,y:15});
        let v;for(let t=0;t<=2000;t+=100)v=s.tick(t);
        return JSON.stringify([v.contacts,v.blips,v.oil]);
    }
    assert.equal(scenario(2),scenario(3));
    assert.deepEqual(JSON.parse(scenario(2)),[[],[{x:22,y:14}],[]]);
});

test("loaded budget, broken histories and stale proofs fail closed",()=>{
    const s=stock();s.own.push(s.unit(1));
    for(let t=0;t<=900;t+=100){s.engine.gameTime=t;s.engine.trSubmit(s.intent("s"+t,"look",[],{x:15,y:15}));s.tick(t,true);}
    s.engine.trMotorLoad();s.engine.trSubmit(s.intent("next","look",[],{x:15,y:15}));
    s.tick(1000,true);s.tick(1200,true);assert.equal(s.gestures().length,10);
    s.tick(1300,true);assert.equal(s.gestures().length,11);
    s.engine.trMotor.times=[6000];s.engine.trMotorLoad();s.engine.trSubmit(s.intent("blocked","look",[]));
    s.tick(1400,true);assert.equal(s.gestures().length,11);
});

test("group movement costs selection and one homogeneous command",()=>{
    const s=stock();s.own.push(s.unit(1),s.unit(2,16,15));
    s.engine.trSubmit(s.intent("group","move",[1,2],{x:17,y:15}));
    for(let t=0;t<1800;t+=100)s.tick(t,true);
    assert.deepEqual(s.gestures().map(x=>x.step),["box-start","box-end","ctrl","bind","command"]);
    assert.equal(s.calls.length,2);assert.equal(s.calls[0][0],s.calls[1][0]);
    assert.deepEqual(s.calls.map(c=>c.slice(3)),[[s.engine.DORDER_MOVE,17,15],[s.engine.DORDER_MOVE,17,15]]);
    assert.deepEqual(s.completed,[["group",true]]);
});

test("an on-screen drag can absorb one tile of motion without another input",()=>{
    const s=stock();s.own.push(s.unit(1),s.unit(2,16,15));
    s.engine.trSubmit(s.intent("moving-group","move",[1,2],{x:17,y:15}));
    s.tick(0,true);
    s.own[1].x=17;
    for(let t=100;t<=500;t+=100)s.tick(t,true);
    assert.deepEqual(s.gestures().map(g=>g.step),["box-start","box-end","ctrl","bind","command"]);
    assert.deepEqual(s.calls.map(c=>[c[0],c[2].id]),[[400,1],[400,2]]);
});

test("drag padding cannot select a neighboring truck and an off-screen drag pays for focus",()=>{
    const s=stock();s.own.push(s.unit(1,25,15),s.unit(2,26,15),s.unit(3,27,15));
    s.engine.trSubmit(s.intent("distant-group","move",[1,2],{x:26,y:17}));
    for(let t=0;t<=1000;t+=100)s.tick(t,true);
    assert.deepEqual(s.gestures().map(g=>g.step),["camera","box-start","box-end","ctrl","bind","command"]);
    assert.deepEqual(s.calls.map(c=>c[2].id),[1,2]);
});

test("individual target and research availability checked again before dispatch",()=>{
    const s=stock();s.own.push(s.unit(1,13,15));s.buildings.push(s.building(11,s.engine.RESEARCH_LAB));
    s.engine.trSubmit(s.intent("bad","research",[11],{stat:"R-Locked"}));
    s.engine.trSubmit(s.intent("good","research",[11],{stat:"R-A"}));
    s.engine.trSubmit(s.intent("fog","attack",[1],{target:51}));
    for(let t=0;t<=1000;t+=100)s.tick(t,true);
    assert.deepEqual(s.calls.map(c=>[c[1],c[3]]),[["pursueResearch","R-A"]]);
    assert.equal(s.gestures().filter(g=>g.key==="good").length,4);
    assert.deepEqual(s.completed.sort(),[["bad",false],["fog",false],["good",true]]);
});

test("public oil marker appears once, including off-screen only with HQ radar",()=>{
    const s=stock();
    s.abroad.push({id:53,player:10,type:s.engine.FEATURE,stattype:s.engine.OIL_RESOURCE,x:30,y:31});
    assert.equal(s.tick(0).oil.length,0);
    s.buildings.push(s.building(22,s.engine.HQ));
    assert.deepEqual(JSON.parse(JSON.stringify(s.tick(400).oil)),[{x:30,y:31}]);
    assert.equal(s.audits[0][1],"oil-proximity");
    s.abroad.length=0;s.tick(800);
    assert.deepEqual(JSON.parse(JSON.stringify(s.tick(1200).oil)),[{x:30,y:31}]);
    assert.equal(s.audits.length,1);
});

test("minute cap expires only on its exact left-open boundary",()=>{
    const s=stock();
    for(let i=0;i<300;i++){
        const t=200*i;s.engine.gameTime=t;s.engine.trSubmit(s.intent("l"+t,"look",[],{x:15,y:15}));s.tick(t,true);
    }
    s.engine.trSubmit(s.intent("boundary","look",[],{x:15,y:15}));
    s.tick(59900,true);assert.equal(s.gestures().length,300);
    s.tick(60000,true);assert.equal(s.gestures().length,301);assert.equal(s.gestures().at(-1).n60,300);
});

test("new designs pay four tab choices and the global filter before separate factory orders",()=>{
    const s=stock();s.buildings.push(s.building(10,s.engine.HQ),s.building(11,s.engine.FACTORY),s.building(12,s.engine.FACTORY));
    const design={body:"Body1REC",prop:"wheeled01",turret:"MG1Mk1",name:"MG"};
    s.engine.trSubmit(s.intent("a","produce",[11],{design}));
    s.engine.trSubmit(s.intent("b","produce",[12],{design}));
    for(let t=0;t<=6500;t+=100)s.tick(t,true);
    assert.deepEqual(s.calls.map(c=>c[1]),["buildDroid","buildDroid"]);
    assert.notEqual(s.calls[0][3],s.calls[1][3]);
    assert.equal(s.gestures().filter(g=>g.key==="a").length,17);
    assert.equal(s.gestures().filter(g=>g.key==="b").length,4);
});

test("failed issued command remains paid and old uninitialized saves wait",()=>{
    const s=stock();s.own.push(s.unit(10));s.engine.orderDroidLoc=()=>false;
    s.engine.trSubmit(s.intent("blocked","move",[10]));
    s.tick(0,true);s.tick(100,true);
    assert.deepEqual(s.completed,[["blocked",false]]);
    assert.equal(s.gestures().at(-1).n1,2);
    const legacy=stock();legacy.engine.trMotorLoad();legacy.engine.trSubmit(legacy.intent("saved","look",[],{x:15,y:15}));
    assert.equal(legacy.tick(59900,true).now,59900);assert.equal(legacy.gestures().length,0);
    legacy.tick(60000,true);assert.equal(legacy.gestures().length,1);
});

test("known center permits a single paid factory attempt without scanning unknown neighbors",()=>{
    const s=stock();s.own.push(s.unit(10));
    const view=s.tick(0);
    s.engine.trSurvey.terrain={"15,15":0};
    let queries=0;
    s.engine.structureCanFit=(stat,x,y)=>{assert.deepEqual([stat,x,y],["A0LightFactory",15,15]);queries++;return false;};
    const site=s.engine.trSite(view,"A0LightFactory",15,15);
    assert.deepEqual(JSON.parse(JSON.stringify(site)),{x:15,y:15});
    assert.equal(queries,0);
    const finish=s.engine.trOnOrder;
    s.engine.trOnOrder=(intent,ok)=>{
        assert.equal(intent.placementRejected,true);
        finish(intent,ok);
    };
    s.engine.trSubmit(s.intent("site","build",[10],{...site,stat:"A0LightFactory"}));
    for(let t=0;t<=500;t+=100)s.tick(t,true);
    assert.equal(queries,1);assert.equal(s.calls.length,0);
    assert.deepEqual(s.completed,[["site",false]]);
});

test("placement choices for the current view are invalidated by a paid rejection",()=>{
    const s=stock(), stat="A0LightFactory";
    const view=s.tick(0);
    s.engine.trSurvey.terrain={"15,15":0,"18,15":0};
    const original=s.engine.trSite(view,stat,15,15);
    assert.equal(original.x,15);
    assert.equal(s.engine.trSite(view,stat,15,15),original);
    s.engine.trBlockSite(stat,15,15);
    assert.equal(s.engine.trSite(view,stat,15,15).x,18);
    assert.equal(s.engine.trSite(s.tick(30000),stat,15,15).x,15);
});

test("HQ radar returns anonymous deduplicated cells, suppresses overlaps, never resolves a target",()=>{
    const s=stock();s.buildings.push(s.building(10,s.engine.HQ));
    s.abroad.push({...s.unit(30,15,16),player:1}, {...s.unit(31,35,19),player:1}, {...s.unit(32,34,17),player:2});
    const v=s.tick(0);
    assert.deepEqual(JSON.parse(JSON.stringify(v.blips)),[{x:34,y:18}]);
    assert.equal(v.contacts.length,0);
    assert.equal(s.engine.trContactObject("s31",v),undefined);
    s.buildings.length=0;assert.equal(s.tick(100).blips.length,0);
});

test("team radar uses an ally's unconditional overlay only to mask ambiguous cells",()=>{
    const s=stock();
    const friend=s.unit(19,35,19);friend.player=2;
    s.buildings.push(s.building(10,s.engine.HQ));
    s.engine.alliancesType=s.engine.ALLIANCES_TEAMS;
    s.engine.allianceExistsBetween=(a,b)=>a===b || (a===0 && b===2);
    s.engine.enumDroid=owner=>{assert.notEqual(owner,1);return owner===2?[friend]:s.own;};
    s.engine.enumStruct=owner=>{assert.notEqual(owner,1);return owner===2?[]:s.buildings;};
    s.abroad.push({...s.unit(30,34,18),player:1},{...s.unit(31,28,17),player:1});
    assert.deepEqual(JSON.parse(JSON.stringify(s.tick(0).blips)),[{x:30,y:18}]);
});

test("terrain outside explored core is neither read nor able to change recognition",()=>{
    function scene(change) {
        const s=stock();s.own.push(s.unit(1));s.abroad.push({...s.unit(3,14,15),player:1});
        // The former +/-4 scan would read this never explored cell.
        Object.defineProperty(s.engine.MapTiles[11][11],"height",{get(){ if(change)throw Error("hidden slope read");return 0; }});
        let view;
        for(let t=0;t<=1500;t+=100)view=s.tick(t);
        return JSON.stringify([view.contacts,s.engine.trSurvey.terrain,s.engine.trSurvey.heights]);
    }
    assert.equal(scene(true),scene(false));
    const [contacts,terrain]=JSON.parse(scene(true));
    assert.deepEqual(contacts,[]);assert.deepEqual(Object.keys(terrain).sort(),["15,15","15,16","16,15","16,16"]);
});

test("legitimately explored flat ring unlocks ground expansion; known slope does not",()=>{
    for (const [height,expected] of [[0,true],[1,false]]) {
        const s=stock();s.own.push(s.unit(1));
        s.engine.MapTiles[11][11].height=height;
        let t=0;
        for(let y=11;y<=19;y++)for(let x=11;x<=19;x++) {
            Object.assign(s.own[0],{x,y});
            s.tick(t);t+=100;
        }
        Object.assign(s.own[0],{x:15,y:15});
        s.abroad.push({...s.unit(3,14,15),player:1});
        let v;for(let i=0;i<13;i++,t+=100)v=s.tick(t);
        assert.equal(v.contacts.length>0,expected);
    }
});

for(const change of ["intruder","escape"]) {
    test("cancel paid drag when rectangle changes: "+change,()=>{
        const s=stock();s.own.push(s.unit(1),s.unit(2,17,15));
        s.engine.trSubmit(s.intent("box","move",[1,2]));
        s.tick(0,true);
        if(change==="intruder")s.own.push(s.unit(3,16,15));
        else s.own[1].y=19;
        s.tick(100,true);s.tick(200,true);
        assert.deepEqual(s.gestures().map(g=>g.step),["box-start","cancel-drag"]);
        assert.equal(s.calls.length,0);assert.deepEqual(s.completed,[["box",false]]);
        assert.equal(s.engine.trMotor.selection.length,0);assert.equal(s.engine.trMotor.groups.length,0);
    });
}

test("single selection and final own-object click require current on-screen hit targets",()=>{
    const s=stock();s.own.push(s.unit(1,32,15),s.unit(2,15,16));s.buildings.push(s.building(22,s.engine.HQ));
    s.engine.trSubmit(s.intent("single","move",[1]));s.tick(0,true);
    s.own[0].x=48;s.tick(100,true);
    assert.equal(s.calls.length,0);assert.deepEqual(s.completed,[["single",false]]);
    s.own[0].x=32;s.own[1].x=33;
    s.engine.trSubmit(s.intent("support","support",[1],{target:2}));s.tick(200,true);
    s.own[1].x=46;s.tick(300,true);
    assert.equal(s.calls.length,0);assert.deepEqual(s.completed.at(-1),["support",false]);
});

test("rebinding a stock group removes overlapping members from its previous digit",()=>{
    const s=stock();s.own.push(s.unit(1),s.unit(2,16,15),s.unit(3,19,15));
    s.engine.trMotor.groups=[[1,3]];s.engine.trMotor.nextSlot=1;
    s.engine.trSubmit(s.intent("bind","move",[1,2]));for(let t=0;t<=700;t+=100)s.tick(t,true);
    assert.deepEqual(JSON.parse(JSON.stringify(s.engine.trMotor.groups)),[[3],[1,2]]);
});

test("recalled real group plus Shift-click creates the exact sorted union and rebinds its digit",()=>{
    const s=stock();s.own.push(s.unit(20,14,15),s.unit(40,16,15),s.unit(99,17,15));
    function run(key,ids,t,duration) {
        s.engine.trSubmit(s.intent(key,"move",ids,{x:16,y:18}));
        for(let dt=0;dt<duration;dt+=100)s.tick(t+dt,true);
    }
    run("initial",[20,40],0,1600);  // Actual paid box, bind and command.
    run("other",[99],2300,1300);
    s.own.push(s.unit(10,18,15));
    run("extend",[10,20,40],4300,1800); // 99 lies inside the prospective box.
    const g=s.gestures().filter(g=>g.key==="extend");
    assert.deepEqual(g.map(row=>row.step),["recall","shift","select","ctrl","bind","command"]);
    assert.deepEqual(g.filter(row=>row.extendedSelection).map(row=>row.extendedSelection),[[20,40],[10,20,40]]);
    assert.deepEqual(JSON.parse(JSON.stringify(s.engine.trMotor.groups)),[[10,20,40]]);
    assert.deepEqual(s.calls.filter(c=>c[0]===g.at(-1).t).map(c=>c[2].id),[10,20,40]);
    assert.deepEqual(s.completed.at(-1),["extend",true]);
});

test("death and transfer shrink the selected group without selecting replacements",()=>{
    const s=stock();s.own.push(s.unit(1),s.unit(2,16,15),s.unit(3,17,15));
    s.engine.trSubmit(s.intent("first","move",[1,2,3],{x:16,y:18}));
    for(let t=0;t<=1000;t+=100)s.tick(t,true);
    s.own.splice(1,1);s.own[1].player=2;
    s.tick(1100,true);
    assert.deepEqual(JSON.parse(JSON.stringify(s.engine.trMotor.selection)),[1]);
    assert.deepEqual(JSON.parse(JSON.stringify(s.engine.trMotor.groups)),[[1]]);
});

test("subset selection fails when an extra actor moves outside the camera before its paid click",()=>{
    const s=stock();s.own.push(s.unit(1,14,15),s.unit(2,16,15),s.unit(3,18,15),s.unit(4,17,15));
    s.engine.trMotor.groups=[[1,2]];s.engine.trMotor.nextSlot=1;
    s.engine.trSubmit(s.intent("extend","move",[1,2,3]));s.tick(0,true);s.tick(100,true);
    s.own[2].x=40;s.tick(200,true);
    assert.equal(s.calls.length,0);
    assert.deepEqual(s.completed,[["extend",false]]);
    assert.deepEqual(JSON.parse(JSON.stringify(s.engine.trMotor.groups)),[[1,2]]);
});

test("two failed reinforcement clicks leave the established squad able to move with paid inputs",()=>{
    const s=stock(), a=s.engine;
    for (const name of ["opponents","tactics"]) {
        vm.runInContext(fs.readFileSync(path.join(__dirname,"..","multiplay","skirmish","tragedy",name+".js"),"utf8"),a);
    }
    const finish=a.trOnOrder;
    a.trOnOrder=(intent,ok)=>{finish(intent,ok);a.trTacticsOrder(intent,ok);};
    const fighter=(id,x)=>({...s.unit(id,x),droidType:a.DROID_WEAPON,weapons:[{id:"MG1Mk1"}]});
    s.own.push(fighter(1,13),fighter(2,14),fighter(3,15),fighter(4,16),s.unit(99,18));
    function move(now,x) {
        const view=s.tick(now);
        a.trTacticalMemory.now=now;
        const groups=a.trFormGroups(view,s.own.filter(d=>d.id!==99));
        assert.ok(a.trTacticalIntent(view,"group1","scout",groups.group1,{x,y:17},null,0.5,9000));
        for(let t=now;t<now+1200;t+=100)s.tick(t,true);
    }
    move(0,16);
    s.own.push(fighter(5,18));  // Shares a tile with the truck. No legal single click.
    move(2100,17);
    move(4200,18);
    move(6300,19);
    assert.deepEqual(s.completed.map(c=>c[1]),[true,false,false,true]);
    assert.deepEqual(s.calls.map(c=>c[2].id),[1,2,3,4,1,2,3,4]);
    assert.deepEqual(s.gestures().map(g=>g.step),["box-start","box-end","ctrl","bind","alt","command","shift","shift","alt","command"]);
});

test("overlapping builders leave a known well for a selectable truck and split through paid group input",()=>{
    const s=stock(), a=s.engine;
    for (const name of ["rules","economy","opponents","tactics"]) {
        vm.runInContext(fs.readFileSync(path.join(__dirname,"..","multiplay","skirmish","tragedy",name+".js"),"utf8"),a);
    }
    a.trOnOrder=a.trEconomyOrder;
    a.isStructureAvailable=stat=>stat==="A0ResourceExtractor";
    a.REPAIR_FACILITY=300;
    s.buildings.push(s.building(6,a.RESEARCH_LAB,17,17));
    s.own.push(s.unit(1),s.unit(2),s.unit(3,14,15));
    s.abroad.push({id:9,type:a.FEATURE,stattype:a.OIL_RESOURCE,x:13,y:14});
    a.trEconomy(s.tick(0),{needs:{}});
    assert.ok([1,2,3].every(id=>a.trEconHeld(id)));
    for(let t=0;t<=1300;t+=100)s.tick(t,true);
    assert.deepEqual(s.calls.map(c=>[c[1],c[2].id]),[["orderDroidBuild",3],["orderDroidLoc",1],["orderDroidLoc",2]]);
    assert.deepEqual(s.gestures().filter(g=>g.key.startsWith("economy/spread/")).map(g=>g.step),
        ["box-start","box-end","ctrl","bind","command"]);
    assert.deepEqual(s.calls[1].slice(3),s.calls[2].slice(3));
    s.own[1].x++;
    a.trEconReconcile(s.tick(1400));
    assert.ok(!a.trEconHeld(1) && !a.trEconHeld(2) && a.trEconHeld(3));
    assert.equal(Object.keys(a.trLedger.retry).length,0);
});

test("stack recovery preserves work, individual selection and bystanders",()=>{
    const s=stock(), a=s.engine;
    vm.runInContext(fs.readFileSync(path.join(__dirname,"..","multiplay","skirmish","tragedy","economy.js"),"utf8"),a);
    s.own.push(s.unit(1),s.unit(2));
    const view=s.tick(0);
    a.trMotor.selection=[2];
    assert.ok(a.trEconStacked(view,s.own[0]));
    assert.ok(!a.trEconStacked(view,s.own[1]));
    a.trMotor.selection=[];
    a.trLedger.orders.work={actor:2};
    assert.ok(a.trEconStacked(view,s.own[0]));
    delete a.trLedger.orders.work;
    s.own[1].droidType=a.DROID_WEAPON;
    assert.ok(a.trEconStacked(view,s.own[0]));
    assert.equal(a.trMotor.queue.length,0);
});

test("a waiting lab gets a paid turn under sustained traffic after an urgent withdrawal",()=>{
    const s=stock(), a=s.engine;
    s.own.push(s.unit(10,14,15));
    s.buildings.push(s.building(11,a.RESEARCH_LAB));
    a.trSubmit(s.intent("study","research",[11],{stat:"R-A",priority:0.75,expires:8000}));
    for (let t=0;t<=8000;t+=100) {
        a.gameTime=t;
        if (t===1800) a.trSubmit(s.intent("withdraw","move",[10],{priority:0.97,expires:t+5000}));
        a.trSubmit(s.intent("look","look",[],{x:15,y:15,priority:0.81,expires:t+500}));
        s.tick(t,true);
    }
    assert.deepEqual(s.calls.map(c=>c[1]),["orderDroidLoc","pursueResearch"]);
    const gestures=s.gestures().filter(g=>g.key==="study");
    assert.deepEqual(gestures.map(g=>g.step),["select","panel","page","command"]);
    assert.ok(gestures[0].t>=2000 && gestures.at(-1).t<8000);
});

test("a march keeps its departure constraint through selection and a late change cancels dispatch",()=>{
    const s=stock(), a=s.engine;
    vm.runInContext(fs.readFileSync(path.join(__dirname,"..","multiplay","skirmish","tragedy","tactics.js"),"utf8"),a);
    s.own.push(s.unit(10,14,15));
    a.trSubmit(s.intent("tac/group1","move",[10],{advance:true,priority:0.76}));
    s.tick(0,true);
    a.trTacticalMemory.launchAfter[10]=900;
    s.tick(100,true);
    assert.deepEqual(s.gestures().map(g=>g.step),["select"]);
    assert.deepEqual(s.completed,[["tac/group1",false]]);
    assert.equal(s.calls.length,0);
});

test("an alarm during selection cancels only an advance and preserves its paid inputs",()=>{
    for (const alert of ["radar","member","expired","withdraw"]) {
        const s=stock();
        s.engine.TR_STYLE="growth";s.engine.TR_FIXED=false;
        s.engine.trDistance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
        const file=path.join(__dirname,"../multiplay/skirmish/tragedy/tactics.js");
        vm.runInContext(fs.readFileSync(file,"utf8"),s.engine);
        s.own.push({...s.unit(10),droidType:s.engine.DROID_WEAPON});
        s.engine.trSubmit(s.intent("tac/group1","move",[10],{x:32,y:15,advance:alert!=="withdraw"}));
        s.tick(0,true);
        assert.equal(s.gestures()[0].step,"select");
        for(let t=100;t<=1500;t+=100) {
            const view=s.tick(t);
            view.blips=alert==="radar"?[{x:21,y:15}]:[];
            view.alarms=alert==="radar"?[]:[{id:10,x:15,y:15,time:alert==="expired"?t-6000:0}];
            s.engine.trMotorTick(view);
        }
        const allowed=alert==="expired" || alert==="withdraw";
        assert.equal(s.calls.length,allowed?1:0,alert);
        if (!allowed) {
            assert.equal(s.gestures().length,1);
            assert.equal(s.engine.trMotor.times[0],0);
        }
    }
});
test("an even-sized foundation uses the correct asymmetric gap next to an existing factory",()=>{
    const s=stock(), a=s.engine;
    s.buildings.push(s.building(11,a.FACTORY,15,15));
    const view=s.tick(0);
    // The factory occupies 14..16. An east lab at x=18 would occupy 17..18,
    // a west lab at x=12 occupies 11..12 and leaves the required gap.
    a.trSurvey.terrain={"18,15":0,"19,15":0,"12,15":0};
    a.structureCanFit=()=>assert.fail("no placement probes while scoring");
    assert.equal(a.trSite(view,"A0ResearchFacility",18,15).x,19);
    assert.equal(a.trSite(view,"A0ResearchFacility",12,15).x,12);
    assert.equal(a.trSite(view,"A0LightFactory",18,15).x,19);
});

test("a known oil marker rules out a touching factory even before a derrick exists",()=>{
    const s=stock(), a=s.engine;
    const view=s.tick(0);
    a.trSurvey.terrain={"15,15":0,"16,15":0};
    view.oil=[{x:13,y:15}];
    assert.equal(a.trSite(view,"A0LightFactory",15,15).x,16);
});

test("site searches follow newly surveyed ground and a restored survey with the same size",()=>{
    const s=stock(), a=s.engine;
    s.own.push(s.unit(10,11,11));
    const first=s.tick(0);
    const before=a.trSite(first,"A0ResearchFacility",19,18);
    assert.deepEqual([before.x,before.y],[12,12]);
    s.own[0].x=18;s.own[0].y=17;
    const later=s.tick(100);
    const after=a.trSite(later,"A0ResearchFacility",19,18);
    assert.deepEqual([after.x,after.y],[19,18]);
    a.trSurvey.terrain={"6,7":0,"8,7":0,"6,8":0,"8,8":0,"6,9":0,"8,9":0,"6,10":0,"8,10":0};
    s.own.length=0;
    const restored=a.trSite(s.tick(200),"A0ResearchFacility",7,8);
    assert.deepEqual([restored.x,restored.y],[6,8]);
    assert.equal(s.calls.length,0);
});

test("every purchase pays a new menu step even with a retained selection, including rejected placements",()=>{
    for (const [kind,panel,fresh] of [["build","construction",["panel","page","building-symbol","command"]],
            ["research","research",["panel","page","command"]],["produce","production",["panel","page","command"]]]) {
        const s=stock(), a=s.engine;
        if (kind==="build") s.own.push(s.unit(10));
        else s.buildings.push(s.building(10,kind==="research"?a.RESEARCH_LAB:a.FACTORY));
        s.tick(0);a.trSurvey.terrain={"15,15":0,"16,15":0};
        const design={name:"Test",body:"Body1REC",prop:"wheeled01",turret:"MG1Mk1"};
        a.trMotor.designs[a.trDesignKey(design)]=true;
        let probes=0;
        a.structureCanFit=()=>++probes>1;
        for (let attempt=0;attempt<2;attempt++) {
            const work=s.intent("repeat",kind,[10],{x:15+attempt,y:15,
                stat:kind==="build"?"A0LightFactory":"R-A",design:kind==="produce"?design:undefined});
            assert.equal(a.trSubmit(work),true);
            for (let t=1000*attempt;t<1000*(attempt+1);t+=100) s.tick(t,true);
        }
        const events=s.gestures();
        assert.deepEqual(events.filter(g=>g.action===1).map(g=>g.step),["select","panel",...(kind==="research"?[]:["show-all"]),...fresh.slice(1)]);
        assert.deepEqual(events.filter(g=>g.action===2).map(g=>g.step),fresh);
        assert.deepEqual(events.filter(g=>g.step==="panel").map(g=>g.panel),[panel,panel]);
        assert.equal(events.at(-1).result,true);
        if (kind==="build") {
            assert.equal(probes,2);
            assert.equal(s.calls.length,1);
            assert.equal(events.find(g=>g.step==="command").result,false);
        }
    }
});

test("every scout destination pays Alt and a click, even with the same selection",()=>{
    const s=stock(), a=s.engine;
    s.own.push(s.unit(10));
    for (const [k,t] of [["first",0],["retry",500]]) {
        a.trSubmit(s.intent(k,"scout",[10]));
        for (let at=t;at<=t+400;at+=100) s.tick(at,true);
    }
    assert.deepEqual(s.gestures().map(g=>g.step),["select","alt","command","alt","command"]);
    assert.ok(s.gestures().every(g=>g.controls===3));
    assert.deepEqual(s.calls.map(c=>[c[0],c[3]]),[[200,a.DORDER_SCOUT],[600,a.DORDER_SCOUT]]);
    a.trSubmit(s.intent("normal","move",[10]));
    s.tick(1000,true);
    assert.deepEqual(s.gestures().slice(-1).map(g=>g.step),["command"]);
    assert.equal(s.calls.at(-1)[3],a.DORDER_MOVE);
});

test("interruption after Alt cannot pay the next scout action",()=>{
    const s=stock(), a=s.engine;
    s.own.push(s.unit(10));
    a.trSubmit(s.intent("a","scout",[10],{expires:200}));
    s.tick(0,true);s.tick(100,true);
    a.trSubmit(s.intent("b","scout",[10]));
    s.tick(200,true);s.tick(300,true);
    assert.deepEqual(s.gestures().map(g=>[g.action,g.step]),[[1,"select"],[1,"alt"],[2,"alt"],[2,"command"]]);
    assert.deepEqual(s.completed,[["a",false],["b",true]]);
    assert.equal(s.calls.length,1);
});

test("an Alt-click on a mixed group pays once and reports each accepted recipient",()=>{
    const s=stock(), a=s.engine, received=[];
    a.DORDER_PATROL=101;
    s.own.push(s.unit(10),{...s.unit(11,17,15),isVTOL:true},s.unit(12,18,15));
    a.orderDroidLoc=(d,order,x,y)=>{received.push([d.id,order,x,y]);return d.id!==11;};
    a.trSubmit(s.intent("team","scout",[12,10,11]));
    for (let t=0;t<=1000;t+=100) s.tick(t,true);
    assert.deepEqual(received,[[10,a.DORDER_SCOUT,16,15],[11,a.DORDER_PATROL,16,15],[12,a.DORDER_SCOUT,16,15]]);
    const gestures=s.gestures();
    assert.deepEqual(gestures.slice(-2).map(g=>g.step),["alt","command"]);
    assert.equal(gestures.at(-1).result,false);
    assert.deepEqual(gestures.at(-1).applied,[10,12]);
});

test("equal priority respects submission time and sequence even if a later order expires first",()=>{
    const s=stock(), a=s.engine;
    s.own.push(s.unit(10));
    a.trSubmit(s.intent("first","move",[10],{expires:5000}));
    s.tick(100);
    a.trSubmit(s.intent("second","move",[10],{expires:3000}));
    a.trSubmit(s.intent("third","move",[10],{expires:2000}));
    for (let t=100;t<=1000;t+=100) s.tick(t,true);
    assert.deepEqual(s.completed,[["first",true],["second",true],["third",true]]);
});
test("a paid page is local to the current transaction and the shared filter resets on load",()=>{
    const s=stock(), a=s.engine;
    s.own.push(s.unit(10));
    const i=s.intent("house","build",[10],{x:15,y:15,stat:"A0LightFactory"});
    a.trSubmit(i); s.tick(0,true);
    a.trSurvey.terrain={"15,15":0};
    for (let t=100;t<=700;t+=100) s.tick(t,true);
    assert.deepEqual(s.gestures().map(v=>v.step),["select","panel","show-all","page","building-symbol","command"]);
    const m=a.trMotor;
    assert.equal(m.allItems,true);
    assert.equal(m.pageAction,m.action);
    m.action++;
    assert.equal(a.trExecutableStep({name:"building-symbol"},i,{}),false);
    assert.equal(a.trExecutableStep({name:"command"},i,{}),false);
    a.trMotorLoad();
    assert.equal(a.trMotor.allItems,false);
    assert.equal(a.trMotor.pageAction,null);
});
test("an unknown design pays a tab on each list before choosing a component",()=>{
    const s=stock(), a=s.engine;
    s.buildings.push(s.building(10,a.HQ),s.building(11,a.FACTORY));
    const design={body:"Body1REC",prop:"wheeled01",turret:"MG1Mk1",name:"MG"};
    a.trSubmit(s.intent("first","produce",[11],{design,expires:13000}));
    for(let t=0;t<=6600;t+=100)s.tick(t,true);
    assert.deepEqual(s.gestures().map(v=>v.step),["select","design","show-all","template-page","new-design",
        "body-page","body","propulsion-page","propulsion","turret-class","turret-page","turret",
        "confirm-design","close-design","panel","page","command"]);
    assert.equal(s.calls.length,1);
});

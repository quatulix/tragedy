const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function simulation() {
    const intents = [];
    const cells = new Map();
    const api = vm.createContext({
        trSubmit(intent) { intents.push(intent); return true; },
        trTerrainAt(x, y) { return cells.get(x + "," + y) || null; }
    });
    for (const name of ["opponents", "tactics"]) {
        const file = path.join(__dirname, "../multiplay/skirmish/tragedy", name + ".js");
        vm.runInContext(fs.readFileSync(file, "utf8"), api, { filename: file });
    }
    const view = { now:0, home:{x:10,y:10}, width:100,height:90,
        droids:[],structs:[],contacts:[],blips:[],oil:[],alarms:[],camera:{x:10,y:10} };
    function advance(now) {
        view.now=now;
        const strategy=api.trStrategy(view);
        api.trTactics(view,strategy);
        return strategy;
    }
    return {api,view,advance,intents,cells};
}
function unit(id, role, x=10, y=10, health=100) {
    return { id,role,x,y,health,weapons:["combat","heavy"].includes(role)?[{id:"MG1Mk1"}]:[] };
}
function contact(id, role, x=20, y=20, player=1) {
    const structure=["hq","factory","vtolfactory","derrick","pad","defense"].includes(role);
    return {id:"c"+id,role,x,y,player,kind:structure?"structure":"droid"};
}

test("unidentified radar neither reveals a class nor permits an object attack",()=>{
    const s=simulation();
    s.view.blips=[{x:80,y:80}];
    s.view.droids=[unit(7,"combat")];
    const model=s.advance(10000);
    assert.equal(Object.keys(model.profiles).length,0);
    assert.equal(model.needs.antiAir,0);
    assert.ok(s.intents.some(i=>i.kind==="scout" && i.x===80));
    assert.ok(!s.intents.some(i=>i.kind==="attack"));
});

test("a stranded group does not report its geometric center as an explored location",()=>{
    const s=simulation();
    const group=[unit(1,"combat",20,42),unit(2,"combat",60,42)];
    const goal={x:40,y:42,start:0,progress:0,best:20};
    s.api.trTacticalMemory.probes.g=goal;
    s.view.now=21000;
    s.api.trProbeGoal(s.view,"g",group);
    assert.equal(s.api.trTacticalMemory.probeVisits["40,42"],undefined);
    assert.ok(s.api.trTacticalMemory.failedProbes["40,42"]>s.view.now);
});

test("ground-only cannon may engage a positively seen landed VTOL but not an airborne one",()=>{
    const s=simulation(), cannon=unit(4,"combat");
    cannon.weapons=[{id:"Cannon1Mk1"}];
    assert.equal(s.api.trCanHit(cannon,{role:"vtol",flying:true}),false);
    assert.equal(s.api.trCanHit(cannon,{role:"vtol",flying:false}),true);
});

test("a ground group explores public map bounds even in a completely quiet game",()=>{
    const s=simulation(); s.view.droids=[unit(10,"combat"),unit(11,"combat"),unit(12,"combat")];
    s.advance(2000);
    const scout=s.intents.find(i=>i.kind==="scout");
    assert.deepEqual(Array.from(scout.actors),[10,11,12]);
    assert.equal(scout.target,undefined); assert.ok(scout.x>=0 && scout.x<100);
    s.api.trTacticsOrder(scout,true);
    s.advance(2500);
    assert.equal(s.intents.filter(i=>i.kind==="scout").length,1);
});

test("independent hybrid profiles, two high buckets and three low buckets",()=>{
    const s=simulation();
    s.view.contacts=[contact(1,"vtol"),contact(2,"vtol"),contact(3,"pad"),
        contact(4,"sensor"),contact(5,"indirect"),contact(6,"indirect")];
    assert.equal(s.advance(0).profiles[1].air.active,false);
    for (let t=500;t<10000;t+=500) assert.equal(s.advance(t).profiles[1].air.active,false);
    const m=s.advance(10000);
    assert.equal(m.profiles[1].air.active,true);assert.equal(m.profiles[1].artillery.active,true);
    assert.ok(m.needs.antiAir>0 && m.needs.siege>0);
    s.view.contacts=[];
    assert.equal(s.advance(800000).profiles[1].air.active,true);
    s.advance(810000);
    assert.equal(s.advance(820000).profiles[1].air.active,false);
});

test("cyborg and attack capabilities stay attributable to their individual opponents",()=>{
    const s=simulation();
    s.view.contacts=Array.from({length:6},(_,i)=>contact(i,"cyborg",21+i,21));
    s.view.contacts.push(contact(15,"vtol",28,25,2));
    s.advance(0);const m=s.advance(10000);
    assert.equal(m.profiles[1].cyborg.active,true);
    assert.equal(m.profiles[2].air.active,false);
    assert.equal(m.profiles[2].cyborg.score,0);
    assert.ok(m.needs.antiCyborg>0);
});

test("sight-derived construction and fortification, no knowledge from stationary old buildings",()=>{
    const s=simulation();
    s.view.contacts=[contact(1,"hq",2,2),contact(2,"derrick",30,10),contact(3,"derrick",41,10),
        contact(4,"truck",30,10),contact(5,"truck",41,10),contact(6,"defense",18,16),contact(7,"defense",16,15),contact(8,"defense",18,21)];
    assert.equal(s.advance(0).profiles[1].oil.score,0);
    s.view.contacts[1].building=true;s.view.contacts[2].building=true;
    s.advance(10000);const m=s.advance(20000);
    assert.equal(m.profiles[1].oil.active,true);
    assert.equal(m.profiles[1].fortified.active,true);
});

test("a confirmed approaching force affects both pressure and armor, not an anonymous alarm",()=>{
    const s=simulation();
    s.view.structs=[unit(90,"factory",10,10)];
    s.view.contacts=[contact(1,"heavy",37,10),contact(2,"heavy",38,10),contact(3,"heavy",39,10)];
    let m;
    for (let t=0;t<=40000;t+=1000) {
        s.view.contacts.forEach((c,i)=>{c.x=Math.max(11,37-t/1000*0.7)+i;});
        s.view.alarms=t>=30000?[{id:90,x:10,y:10,time:t}]:[];
        m=s.advance(t);
    }
    assert.equal(m.profiles[1].armor.active,true);
    assert.equal(m.profiles[1].rush.active,true);
});

test("a short sighting of two ground threats at damaged core assets can confirm a rush",()=>{
    const s=simulation();
    s.view.structs=[unit(90,"factory",13,13)];
    s.view.contacts=[contact(1,"combat",18,16),contact(2,"combat",18,17)];
    const before=s.advance(99500);
    assert.ok(before.needs.defense<0.35);
    assert.equal(before.profiles[1].rush.score,0);

    s.view.alarms=[{id:90,x:13,y:13,time:100000}];
    const pressure=s.advance(100000);
    assert.equal(pressure.fronts[0].deadline,100000);
    assert.ok(pressure.needs.defense>=0.65);
    assert.equal(pressure.profiles[1].rush.active,false);
    s.advance(100500);
    assert.equal(pressure.profiles[1].rush.obs[1],100000);

    s.view.contacts=[];
    assert.ok(s.advance(101000).needs.defense<0.35);
    assert.equal(s.advance(110000).profiles[1].rush.active,true);
});

test("coincident damage and two visible owners prompt local protection without attributing a rush",()=>{
    const s=simulation();
    s.view.structs=[unit(90,"factory",13,13)];
    s.view.contacts=[contact(1,"combat",18,16),contact(2,"combat",18,17,2)];
    s.view.alarms=[{id:90,x:13,y:13,time:100000}];
    const model=s.advance(100000);
    assert.ok(model.needs.defense>=0.65);
    assert.equal(model.profiles[1].rush.score,0);
    assert.equal(model.profiles[2].rush.score,0);
});

test("one hostile cannot allocate its full strength twice; ground on water cannot supply air cover",()=>{
    const s=simulation();s.view.structs=[unit(91,"derrick",28,10)];
    s.view.contacts=[contact(1,"heavy",19,10)];
    let m=s.advance(0);
    assert.ok(m.fronts.reduce((sum,f)=>sum+(f.gaps.antiTank || 0),0)<=190.00001);
    assert.ok(Math.abs(m.fronts.reduce((sum,f)=>sum+f.share,0)-0.8)<1e-8);
    for(let y=0;y<90;y++) s.cells.set("16,"+y,"water");
    m=s.advance(500);
    assert.equal(m.fronts[0].gaps.antiTank || 0,0);
    s.view.contacts=[contact(2,"vtol",20,10)];
    s.view.droids=Array.from({length:10},(_,i)=>Object.assign(unit(i,"heavy"),{weapons:[{id:"Rocket-LtA-T"}]}));
    assert.ok(s.advance(1000).needs.antiAir>0);
});

test("wounded ground droid requests repair, empty VTOL reserves an own pad",()=>{
    const s=simulation();
    s.view.droids=[unit(1,"combat",13,10,35),Object.assign(unit(2,"vtol",20,10,100),{weapons:[{id:"Bomb1-VTOL-LtHE",armed:0}]})];
    s.view.structs=[unit(10,"repair",12,10),unit(12,"pad",20,12)];
    s.advance(10000);
    assert.ok(s.intents.some(i=>i.kind==="repair" && i.actors[0]===1));
    assert.ok(s.intents.some(i=>i.kind==="rearm" && i.target===12));
    assert.ok(!s.intents.some(i=>i.kind==="attack" || i.kind==="scout"));
});

test("direct fire uses a live ticket, indirect fire seeks a friendly sensor",()=>{
    const s=simulation();
    s.view.droids=[unit(11,"indirect"),unit(12,"sensor"),unit(13,"combat")];
    s.view.contacts=[contact(1,"truck",14,12)];
    s.advance(0);
    assert.ok(s.intents.some(i=>i.kind==="support" && i.target===12));
    assert.ok(s.intents.some(i=>i.kind==="attack" && i.target==="c1"));
    s.view.contacts=[];s.intents.length=0;s.advance(500);
    assert.ok(!s.intents.some(i=>i.kind==="attack"));
});

test("hover crossing uses known water and the same continuously observed hover trucks",()=>{
    const s=simulation();
    s.cells.set("22,20","water");s.cells.set("22,21","water");
    s.cells.set("23,20","land");s.cells.set("23,21","land");
    const trucks=[contact(1,"truck",22,20),contact(2,"truck",22,21)];
    trucks.forEach(t=>{t.prop="hover";});
    s.view.contacts=trucks.concat([Object.assign(contact(3,"derrick",24,20),{built:false})]);
    s.advance(0);trucks.forEach(t=>{t.x=23;});
    let m;
    for (let t=1000;t<=20000;t+=1000) m=s.advance(t);
    assert.equal(m.profiles[1].hover.active,true);
});

test("successive local damage at different outside oils triggers raids without assigning an unseen attacker",()=>{
    const s=simulation();
    s.view.structs=[unit(90,"derrick",37,10),unit(91,"derrick",65,10)];
    s.view.contacts=[contact(1,"combat",37,10),contact(2,"combat",38,10)];
    let m;
    for (let t=0;t<=40000;t+=1000) {
        s.view.contacts.forEach((c,i)=>{c.x=37+Math.min(28,t/1000)+i;});
        if(t===0 || t>=27000) s.view.alarms=[{id:t===0?90:91,x:t===0?37:65,y:10,time:t}];
        m=s.advance(t);
    }
    assert.ok(m.profiles[1].raid.active);
});

test("forces can wait for a slower squad at the same target",()=>{
    const s=simulation(), enemy=contact(10,"factory",48,10);
    s.view.contacts=[enemy];
    const a=Array.from({length:3},(_,i)=>unit(i+1,"combat",16,10));
    const b=Array.from({length:3},(_,i)=>unit(i+4,"combat",37,10));
    const op=s.api.trCoordinate(s.view,{a:a,b:b},{});
    assert.equal(op.wait.a,undefined);assert.equal(op.wait.b,true);
    s.view.now=5100;
    assert.equal(s.api.trCoordinate(s.view,{a:a,b:b},{}).wait.b,undefined);
});

test("routing picks a local detour around known water and honors its shared search budget",()=>{
    const s=simulation();
    for(let y=8;y<=12;y++) s.cells.set("14,"+y,"water");
    const goal={x:22,y:10}, group=[unit(1,"combat",10,10)];
    s.api.trTacticalPathBudget=64;
    const next=s.api.trLocalStep(s.view,"g",group,goal);
    assert.ok(next && next.y!==10);
    assert.notEqual(s.cells.get(next.x+","+next.y),"water");
    assert.ok(s.api.trTacticalPathBudget>=0 && s.api.trTacticalPathBudget<64);
});

test("a fresh ticket for a reappearing enemy cannot double the remembered front strength",()=>{
    const s=simulation();
    s.view.contacts=[contact(1,"heavy",13,10)];
    const before=s.advance(0).fronts[0].risk;
    s.view.contacts=[];const stale=s.advance(1000).fronts[0].risk;
    assert.ok(stale>0 && stale<before);
    s.view.contacts=[contact(2,"heavy",13,10)];
    assert.equal(s.advance(2000).fronts[0].risk,before);
});

test("a repair order remains in effect until three stable seconds after recovery",()=>{
    const s=simulation();
    s.view.droids=[unit(1,"combat",13,10,35)];
    s.view.structs=[unit(2,"repair",12,10)];
    s.advance(0);
    s.view.droids[0].health=87;
    s.advance(1000);s.advance(3000);
    assert.ok(!s.intents.some(i=>i.kind==="scout"));
    s.advance(4000);
    assert.ok(s.intents.some(i=>i.kind==="scout"));
});

test("a delayed squad cannot bypass its appointment by scouting after the optical ticket vanishes",()=>{
    const s=simulation();
    const a=Array.from({length:3},(_,i)=>unit(i+1,"combat",13,10));
    const b=Array.from({length:3},(_,i)=>unit(i+4,"combat",43,10));
    s.view.droids=a.concat(b);
    s.view.contacts=[contact(1,"factory",55,10)];
    s.advance(1000);
    const lock=s.api.trTacticalMemory.launchAfter[4];
    assert.ok(lock>1000);
    s.intents.length=0;s.view.contacts=[];
    s.advance(1500);
    assert.ok(!s.intents.some(i=>["attack","scout"].includes(i.kind) && i.actors.includes(4)));
    const stale={key:"tac/group2",kind:"scout",actors:[4,5,6]};
    assert.equal(s.api.trTacticsCanIssue(stale,lock-1),false);
    assert.equal(s.api.trTacticsCanIssue(stale,lock),true);
    assert.equal(s.api.trTacticsCanIssue({...stale,kind:"repair"},lock-1),true);
    s.intents.length=0;s.advance(lock+1000);
    assert.ok(s.intents.some(i=>i.kind==="scout" && i.actors.includes(4)));
});

test("geometric probes reach beyond the home area and retire inspected hypotheses",()=>{
    const s=simulation();s.view.maxPlayers=3;
    const g=[unit(1,"combat"),unit(2,"combat"),unit(3,"combat")];
    const first=s.api.trProbeGoal(s.view,"group",g);
    assert.ok(s.api.trDistance(first,s.view.home)>40);
    const other=s.api.trProbeGoal(s.view,"wing",g);
    assert.ok(s.api.trDistance(first,other)>12);
    g.forEach(u=>{u.x=first.x;u.y=first.y;});
    s.view.now=5000;s.api.trProbeGoal(s.view,"group",g);
    s.view.now=8000;
    const next=s.api.trProbeGoal(s.view,"group",g);
    assert.ok(next && s.api.trDistance(first,next)>12);
    assert.equal(s.api.trTacticalMemory.probeVisits[first.x+","+first.y],8000);
});

test("a nearby alarm on an own oil attracts a response even if the aggressor was never identified",()=>{
    const s=simulation();s.view.structs=[unit(91,"derrick",32,10)];s.view.droids=[unit(1,"combat",15,10)];
    s.view.alarms=[{id:91,time:2000,x:32,y:10}];
    const m=s.advance(9000);
    assert.equal(Object.keys(m.profiles).length,0);
    assert.ok(s.intents.some(i=>i.kind==="scout" && i.x===32 && i.y===10 && !i.target && i.priority>=0.7));
});

test("a cheap raider prefers an exposed remembered oil, preserving uncertain sites as positions only",()=>{
    const s=simulation(), m=s.api.trTacticalMemory;
    const g=[unit(1,"combat",14,12)];
    m.observedSites={
        near:{x:23,y:12,role:"factory",last:1000},
        fort:{x:22,y:13,role:"defense",last:1000},
        out:{x:12,y:32,role:"derrick",last:1000}
    };
    s.view.now=2000;
    const goal=s.api.trMemoryObjective(s.view,g);
    assert.equal(goal.role,"derrick");assert.equal(goal.id,undefined);
    assert.equal(s.api.trFlankStep(s.view,g,m.observedSites.near),null);
});

test("an unrepaired survivor does not cycle back into retreat just for its unchanged hit points",()=>{
    const s=simulation(),d=unit(11,"combat",10,10,40);
    s.view.droids=[d];s.advance(0);s.advance(19000);
    assert.equal(s.api.trTacticalMemory.hurt[11],undefined);
    s.advance(19500);
    assert.equal(s.api.trTacticalMemory.hurt[11],undefined);
    d.health=25;s.advance(20000);
    assert.ok(s.api.trTacticalMemory.hurt[11]);
});

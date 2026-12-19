const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.join(__dirname, "..");

function fixture(style) {
    const calls = [], completed = new Set(), allowed = new Set(["Body1REC","wheeled01","MG1Mk1","Spade1Mk1"]);
    const view = {droids:[],structs:[],contacts:[],oil:[],techs:[],templates:[],now:1000,width:72,height:72,
        home:{x:12,y:12},power:1300,queued:0};
    const api = {trSubmit:i => {calls.push(i);return true;},trHasResearch:id=>completed.has(id),
        trHasStructure:()=>true,trHasComponent:id=>allowed.has(id),trIdle:s=>s.status==="BUILT" && !s.busy,
        trDroidLimit:()=>100,trKnownTile:()=>true,trSite:(v,stat,x,y)=>({x,y}),
        trOilOccupied:(v,x,y)=>v.structs.some(s=>s.x===x && s.y===y),trTemplateCost:()=>60};
    for (const id of ["FACTORY","RESEARCH_LAB","HQ","POWER_GEN","RESOURCE_EXTRACTOR","VTOL_FACTORY",
        "REPAIR_FACILITY","REARM_PAD","DEFENSE","CYBORG_FACTORY","DROID_CONSTRUCT","DROID_SENSOR",
        "DORDER_BUILD","BUILT"]) api[id]=id;
    if (style) Object.assign(api,{TR_STYLE:style,TR_FIXED:false});
    const context = vm.createContext(api);
    for (const name of ["rules","economy"]) {
        vm.runInContext(fs.readFileSync(path.join(root,"multiplay/skirmish/tragedy",name+".js"),"utf8"),context);
    }
    const truck = (id,x=10,y=12)=>({id,x,y,health:100,droidType:"DROID_CONSTRUCT",weapons:[]});
    const struct = (id,type,x,y,ready=true)=>({id,x,y,stattype:type,status:ready?"BUILT":"BEING_BUILT",health:100,modules:0});
    return {api:context,view,calls,completed,allowed,truck,struct};
}

test("the remaining cyborg factory can rebuild a constructor without a new HQ design",()=>{
    const {api,view,calls,struct,allowed}=fixture();
    view.structs=[struct(4,"CYBORG_FACTORY",12,12)];
    for (const id of ["CyborgLightBody","CyborgLegs","CyborgSpade"]) allowed.add(id);
    view.templates=[{name:"Combat Engineer",body:"CyborgLightBody",propulsion:"CyborgLegs",construct:"CyborgSpade",weapons:[]}];
    api.trEconProduce(view,{needs:{}});
    assert.ok(calls.some(i=>i.kind==="produce" && i.design.turret==="CyborgSpade"));
});

test("start separates factory and lab, accepts equal prices and frees each promise at its own completion",()=>{
    const {api,view,calls,truck,struct}=fixture();
    view.droids=[truck(5),truck(12)];
    api.trEconomy(view,{needs:{}});
    assert.deepEqual(calls.map(i=>i.stat),["A0LightFactory","A0ResearchFacility"]);
    assert.notEqual(calls[0].x+","+calls[0].y,calls[1].x+","+calls[1].y);
    for (const i of calls) api.trEconomyOrder(i,true);
    assert.equal(api.trEconBudget(view),1100);
    const lab=calls[1], factory=calls[0];
    view.structs.push(struct(23,"RESEARCH_LAB",lab.x,lab.y));
    view.now+=1000;view.power+=10;
    api.trEconReconcile(view);
    assert.equal(api.trEconBudget(view),1210);
    view.structs.push(struct(24,"FACTORY",factory.x,factory.y));
    api.trEconReconcile(view);
    assert.equal(api.trEconBudget(view),1310);
});

test("the first queue request takes over a factory's price without unlocking its production slot",()=>{
    const {api,view,struct}=fixture();
    const factory=struct(1,"FACTORY",12,12);
    view.structs=[factory];
    view.power=180;
    api.trEconomyFunds(view);
    const intent={key:"p1",kind:"produce",priority:0.7};
    assert.ok(api.trEconSubmit(view,intent,factory,55));
    api.trEconomyOrder(intent,true);
    api.trEconomyFunds(view);
    assert.equal(api.trLedger.orders.p1.cost,55);
    factory.busy=true;
    view.queued=55;view.now+=100;
    api.trEconomyFunds(view);
    assert.equal(api.trLedger.orders.p1.cost,0);
    assert.ok(api.trEconHeld(factory.id));
    assert.equal(api.trEconBudget(view),125);
    view.queued=0;view.power-=55;view.now+=100;
    api.trEconomyFunds(view);
    assert.equal(api.trEconBudget(view),125);
});

test("one ambiguous debit across two equal prices frees neither; when both are proven the dollars clear together",()=>{
    const {api,view,struct}=fixture();
    view.power=220;
    const lab=struct(1,"RESEARCH_LAB",12,12),factory=struct(2,"FACTORY",15,12);
    view.structs=[lab,factory];
    api.trEconomyFunds(view);
    for (const [actor,kind] of [[lab,"research"],[factory,"produce"]]) {
        const intent={key:kind,kind:kind,priority:0.7,stat:"R-Wpn-MG2Mk1"};
        assert.ok(api.trEconSubmit(view,intent,actor,55));
        api.trEconomyOrder(intent,true);
        actor.busy=true;
    }
    view.power-=54;view.now+=100; // One 55-power job paid, plus one income.
    api.trEconomyFunds(view);
    assert.deepEqual(Array.from(api.trEconOrders(),o=>o.cost),[55,55]);
    view.power-=52;view.now+=100;
    api.trEconomyFunds(view);
    assert.deepEqual(Array.from(api.trEconOrders(),o=>o.cost),[0,0]);
    assert.ok(api.trEconHeld(lab.id) && api.trEconHeld(factory.id));
});

test("interleaved receipts and orders cannot keep already paid production reserved",()=>{
    const {api,view,struct}=fixture();
    const lines=[1,2,3].map(id=>struct(id,"FACTORY",12,12+id*4));
    view.structs=lines;
    view.power=330;
    api.trEconomyFunds(view);
    function start(line) {
        const job={key:"p"+line.id,kind:"produce",priority:0.7};
        assert.ok(api.trEconSubmit(view,job,line,55));
        api.trEconomyOrder(job,true);
        api.trEconomyOrder(job,true); // a redundant notification is not a purchase
        line.busy=true;
    }
    function change(amount) { view.power+=amount;view.now+=100;api.trEconomyFunds(view); }
    start(lines[0]);
    start(lines[1]);
    change(-54);
    change(25);
    start(lines[2]);
    change(-52);
    assert.deepEqual(Array.from(api.trEconOrders(),o=>o.cost),[55,55,55]);
    change(25);
    change(-54);
    assert.deepEqual(Array.from(api.trEconOrders(),o=>o.cost),[0,0,0]);
    assert.ok(lines.every(line=>api.trEconHeld(line.id)));
    assert.equal(api.trEconBudget(view),view.power);
});

test("unsent and affordable pending jobs survive proof that a larger price was paid",()=>{
    const {api,view,struct}=fixture();
    view.structs=[1,2,3].map(id=>struct(id,"FACTORY",12,12+id*4));
    view.power=400;
    api.trEconomyFunds(view);
    for(const line of view.structs) {
        const job={key:"p"+line.id,kind:"produce",priority:0.7};
        assert.ok(api.trEconSubmit(view,job,line,[0,100,55,55][line.id]));
        if(line.id!==3) api.trEconomyOrder(job,true);
    }
    view.queued=100;
    api.trEconomyFunds(view);
    assert.deepEqual(Array.from(api.trEconOrders(),o=>o.cost),[0,55,55]);
    view.queued=0;
    view.power-=100;
    api.trEconomyFunds(view);
    assert.equal(api.trEconBudget(view),190);
});

test("unfinished foundation with positive build progress releases price but retains truck and site",()=>{
    const {api,view,truck,struct}=fixture();
    const unit=truck(1);
    view.droids=[unit];
    const job={key:"build1",kind:"build",stat:"A0LightFactory",x:14,y:12,priority:1};
    assert.ok(api.trEconSubmit(view,job,unit,100));
    api.trEconomyOrder(job,true);
    const site=struct(20,"FACTORY",14,12,false);
    site.health=10;
    view.structs=[site];view.now+=1000;
    api.trEconReconcile(view);
    assert.equal(api.trLedger.orders.build1.cost,100);
    site.health=14;view.now+=1000;
    api.trEconReconcile(view);
    assert.equal(api.trLedger.orders.build1.cost,0);
    assert.ok(api.trEconHeld(1));
    assert.equal(api.trEconCount(view,"A0LightFactory"),1);
});

test("assistance follows progress at the selected foundation and ends when work stops",()=>{
    for (const end of ["completed", "replaced", "stalled"]) {
        const {api,view,truck,struct}=fixture();
        const helper=truck(1);
        const site=struct(20,"FACTORY",12,12,false);
        view.droids=[helper];
        view.structs=[site];
        const intent={key:"help",kind:"help",target:site.id,x:site.x,y:site.y,priority:1};
        assert.ok(api.trEconSubmit(view,intent,helper,0));
        api.trEconomyOrder(intent,true);
        for (const value of [10,30,50,70]) {
            view.now+=5000;
            site.health=value;
            api.trEconReconcile(view);
            assert.ok(api.trEconHeld(helper.id), "keep the helper while construction advances");
        }
        if (end==="completed") site.status="BUILT";
        if (end==="replaced") view.structs=[struct(21,"FACTORY",12,12,false)];
        view.now+=end==="stalled" ? 13000 : 1000;
        api.trEconReconcile(view);
        assert.equal(api.trEconHeld(helper.id),false);
        assert.equal(!!api.trLedger.failures.help,end==="stalled");
    }
});

test("two builders pay to accelerate both production lines in sequence",()=>{
    const {api,view,calls,truck,struct}=fixture("growth");
    view.droids=[truck(5,12,12),truck(12,13,13)];
    api.trSite=(view,stat,x,y)=>({x:view.structs.length ? 18 : 12,y:12});
    api.trEconomyFunds(view);
    for (let n=0;n<2;++n) {
        api.trEconomy(view,{needs:{}});
        const item=calls.find(i=>i.kind==="build" && i.x===(n===0 ? 12 : 18));
        assert.equal(item.stat,"A0LightFactory");
        api.trEconomyOrder(item,true);
        const site=struct(17+n,"FACTORY",item.x,item.y,false);
        view.structs.push(site);
        view.now+=1000;
        api.trEconomy(view,{needs:{}});
        const helper=calls.find(i=>i.kind==="help" && i.target===site.id);
        assert.ok(helper);
        assert.notEqual(helper.actors[0],item.actors[0]);
        api.trEconomyOrder(helper,true);
        view.now+=27000;
        site.status="BUILT";
        site.busy=true;
    }
    assert.equal(calls.filter(i=>i.kind==="build" && i.stat==="A0LightFactory").length,2);
});

test("factory assistance cannot permanently block work when the first placement fails",()=>{
    const {api,view,calls,truck}=fixture("growth");
    view.droids=[truck(5,12,12),truck(12,13,13)];
    api.trEconomy(view,{needs:{}});
    const first=calls[0];
    first.placementRejected=true;
    api.trEconomyOrder(first,false);
    // Only the second truck has a clear known alternative. The lead builder
    // needs to survey a new site after its failed placement.
    api.trKnownTile=(x,y)=>x===13 && y===13;
    api.trTerrainAt=()=>0;
    api.TER_WATER=1; api.TER_CLIFFFACE=2;
    api.trSite=()=>({x:13,y:13});
    view.now=9500;
    api.trEconomy(view,{needs:{}});
    assert.ok(calls.slice(1).some(i=>i.kind==="build" && i.actors[0]===12));
    assert.ok(!api.trLedger.orders[first.key]);
});

test("early survey orders reserve distinct locations but do not assume any oil",()=>{
    const {api,view,calls,truck}=fixture("growth");
    Object.assign(view,{width:132,height:118,maxPlayers:3,now:106000});
    view.droids=[truck(1),truck(2),truck(3)];
    api.trKnownTile=()=>false;
    for (const actor of view.droids) assert.ok(api.trEconLongSurvey(view,actor));
    assert.equal(new Set(calls.map(i=>i.x+","+i.y)).size,3);
    assert.ok(calls.every(i=>i.kind==="move" && i.x>=0 && i.y>=0 && i.x<view.width && i.y<view.height));
    assert.equal(view.oil.length,0);
    assert.equal(api.trEconOil(view,view.droids[0]).length,0);
});

test("expansion assigns known free oil once and commissions a generator for the pair",()=>{
    const {api,view,calls,truck,struct}=fixture();
    view.structs=[struct(21,"FACTORY",12,12),struct(22,"RESEARCH_LAB",17,12)];
    view.droids=[truck(1),truck(2)];
    view.oil=[{x:14,y:14}];
    api.trEconomy(view,{needs:{}});
    assert.deepEqual(calls.filter(i=>i.kind==="build").map(i=>i.stat),["A0ResourceExtractor","A0PowerGenerator"]);
    assert.equal(calls[0].x,14);assert.equal(calls[0].y,14);
    api.trEconomyOrder(calls[0],false);
    assert.ok(!api.trLedger.orders[calls[0].key]);
    assert.ok(api.trLedger.retry[calls[0].key] > view.now);
});

test("empty oil knowledge and unavailable construction sites result in an actual scout order",()=>{
    const {api,view,calls,truck}=fixture();
    api.trSite=()=>null;api.trKnownTile=()=>false;
    view.droids=[truck(1),truck(2)];
    api.trEconomy(view,{needs:{}});
    assert.equal(calls.length,2);
    assert.ok(calls.every(i=>i.kind==="move" && Number.isInteger(i.x) && i.x>=0 && i.y>=0));
    assert.notDeepEqual([calls[0].x,calls[0].y],[calls[1].x,calls[1].y]);
});

test("no HQ means no new design; a legal standard constructor survives loss of all builders",()=>{
    const {api,view,calls,struct}=fixture();
    view.structs=[struct(21,"FACTORY",12,12)];
    api.trEconProduce(view,{needs:{}});
    assert.equal(calls.length,0);
    view.templates=[{name:"Truck",body:"Body1REC",propulsion:"wheeled01",construct:"Spade1Mk1",weapons:[]}];
    api.trEconProduce(view,{needs:{}});
    assert.equal(calls[0].design.turret,"Spade1Mk1");
    api.trEconProduce(view,{needs:{}});
    assert.equal(calls.length,1);
    view.structs=[];
    api.trEconReconcile(view);
    assert.equal(api.trEconBudget(view),view.power);
});

test("the first factory can finance a fourth standard truck while the HQ or gun is pending",()=>{
    const {api,view,calls,truck,struct}=fixture();
    view.droids=[truck(1),truck(2),truck(3)];
    view.structs=[struct(21,"FACTORY",12,12)];
    view.templates=[{name:"Truck",body:"Body1REC",propulsion:"wheeled01",construct:"Spade1Mk1",weapons:[]}];
    api.trEconProduce(view,{needs:{}});
    assert.equal(calls.length,1);
    assert.equal(calls[0].design.turret,"Spade1Mk1");
});

test("recently lost derricks require cover before another truck returns",()=>{
    const {api,view,truck,struct}=fixture();
    const builder=truck(1);
    view.droids=[builder];
    view.oil=[{x:14,y:12}];
    view.structs=[struct(9,"RESOURCE_EXTRACTOR",14,12)];
    api.trEconReconcile(view);
    view.now+=1000;
    view.structs=[];
    api.trEconReconcile(view);
    assert.equal(api.trEconOil(view,builder).length,0);
    view.droids.push({id:3,x:14,y:13,weapons:[{id:"MG1Mk1"}]});
    assert.equal(api.trEconOil(view,builder).length,1);
});

test("construction at a threatened frontier well waits for two nearby fighters",()=>{
    const {api,view,truck}=fixture();
    const builder=truck(1), frontier={x:30,y:12}, local={x:14,y:12};
    view.now=240000;
    view.oil=[frontier,local];
    view.droids=[builder,{id:2,x:30,y:13,weapons:["MG1Mk1"]}];
    const available=well=>api.trEconOil(view,builder).some(o=>o.x===well.x && o.y===well.y);
    assert.ok(available(frontier));

    view.alarms=[{id:2,x:30,y:13,time:view.now-1000}];
    assert.equal(available(frontier),false);
    assert.ok(available(local));
    view.droids.push({id:3,x:31,y:13,weapons:["MG1Mk1"]});
    assert.ok(available(frontier));

    view.droids.pop();
    view.alarms=[];
    api.trLedger.lostOil["30,12"]=view.now-70000;
    assert.equal(available(frontier),false);
    view.now+=5001;
    assert.ok(available(frontier));
});

test("an outward scout avoids a recently hit approach and can return after the alarm ages out",()=>{
    function destination(alarmAge) {
        const {api,view,calls,truck}=fixture();
        const builder=truck(1,12,12);
        view.now=210000;
        view.droids=[builder];
        view.alarms=alarmAge===undefined ? [] : [{id:8,x:25,y:25,time:view.now-alarmAge}];
        assert.ok(api.trEconScout(view,builder,true));
        return [calls[0].x,calls[0].y];
    }
    assert.deepEqual(destination(),[25,25]);
    assert.notDeepEqual(destination(1000),[25,25]);
    assert.deepEqual(destination(26000),[25,25]);
});

test("forward tower protects a confirmed outer cluster and cannot silently move back to base",()=>{
    const {api,view,calls,truck,struct}=fixture();
    const builder=truck(1,28,30);
    view.droids=[builder];
    view.structs=[struct(4,"POWER_GEN",12,15),struct(5,"POWER_GEN",15,15)];
    for (const [i,p] of [[12,8],[13,8],[14,8],[29,30],[31,30]].entries()) {
        view.structs.push(struct(10+i,"RESOURCE_EXTRACTOR",p[0],p[1]));
    }
    const options=api.trEconOutposts(view,builder);
    assert.ok(options.length>=1);
    api.trSite=()=>({x:12,y:12});
    assert.equal(api.trEconBuild(view,builder,options[0]),false);
    assert.equal(calls.length,0);
    api.trSite=()=>({x:28,y:28});
    assert.equal(api.trEconBuild(view,builder,options[0]),true);
    assert.equal(calls[0].stat,"GuardTower1");
    assert.equal(api.trEconOutposts(view,builder).length,0);
});

test("deadline offer distinguishes existing defense, legal production and research lead time",()=>{
    const {api,view,struct}=fixture();
    view.structs=[struct(1,"FACTORY",12,12),struct(2,"HQ",12,17),struct(3,"RESEARCH_LAB",15,17)];
    view.techs=[{id:"R-Wpn-MG1Mk1",power:1}];
    const need={ability:"antiAir",deadline:2500};
    const strategy={needs:{antiAir:1},fronts:[{id:"home",x:12,y:12,demands:[need]}]};
    const plans=api.trEconPaths(view,api.trEconTargets(view,strategy));
    const first=api.trEconOffers(view,strategy,plans)[0];
    assert.equal(first.immediate,null); assert.equal(first.onTime,false);
    assert.equal(first.production.design.turret,"MG1Mk1");
    assert.equal(first.research.goal,"R-Wpn-AAGun03");
    assert.ok(first.research.earliestFinish>need.deadline);
    view.droids.push({id:42,x:12,y:12,canHitAir:true,health:100,weapons:[{id:"MG1Mk1"}]});
    const ready=api.trEconOffers(view,strategy,plans)[0];
    assert.equal(ready.immediate.actor,42);assert.equal(ready.onTime,true);
});

test("dedicated AA, sensor escort, hover and VTOL pads use different prerequisites",()=>{
    const {api,view,truck,struct}=fixture();
    const factory=struct(1,"FACTORY",12,12);
    const airFactory=struct(2,"VTOL_FACTORY",16,12);
    view.structs=[factory,airFactory,struct(3,"HQ",12,17)];
    view.droids=Array.from({length:5},(_,i)=>truck(10+i));
    for (let i=0;i<5;i++) view.droids.push({id:20+i,droidType:"DROID_WEAPON",health:100,weapons:[{id:"MG1Mk1"}]});
    const roles=needs=>Array.from(api.trEconRoles(view,{needs},factory),r=>r.role);
    assert.ok(roles({antiAir:1}).includes("aa"));
    assert.ok(!roles({}).includes("aa"));
    assert.ok(roles({siege:1}).includes("sensor"));
    assert.ok(!roles({siege:1}).includes("mortar"));
    view.droids.push({id:26,droidType:"DROID_SENSOR",health:100,weapons:[]});
    assert.ok(roles({siege:1}).includes("mortar"));
    assert.ok(api.trEconTargets(view,{needs:{mobility:1}}).some(g=>g[0]==="R-Vehicle-Prop-Hover"));
    assert.equal(api.trEconRoles(view,{needs:{}},airFactory).length,0);
    view.structs.push(struct(4,"REARM_PAD",15,16));
    assert.equal(api.trEconRoles(view,{needs:{}},airFactory)[0].role,"vtol");
});

test("research uses an immediately available prerequisite and neutral demand does not fast-track exclusive AA",()=>{
    const {api,view,calls,struct}=fixture();
    view.structs=[struct(21,"RESEARCH_LAB",12,12),struct(22,"RESEARCH_LAB",15,12)];
    view.techs=[{id:"R-Wpn-MG1Mk1",power:1}];
    const neutral=api.trEconTargets(view,{needs:{}});
    assert.ok(!neutral.some(g=>g[0]==="R-Wpn-AAGun03"));
    const air=api.trEconTargets(view,{needs:{antiAir:0.9}});
    assert.ok(air.some(g=>g[0]==="R-Wpn-AAGun03"));
    const plans=api.trEconPaths(view,air);
    assert.equal(plans.find(g=>g.goal==="R-Wpn-MG2Mk1").power,93);
    assert.equal(plans.find(g=>g.goal==="R-Wpn-AAGun03").power,859);
    api.trEconResearch(view,plans);
    assert.equal(calls.length,1);
    assert.equal(calls[0].stat,"R-Wpn-MG1Mk1");
});

test("every research predecessor, topic price and structure price agrees with the pinned game rules",()=>{
    const {api}=fixture();
    const stats=path.join(root,"research/upstream/4.7.0/data/mp/stats");
    const research=JSON.parse(fs.readFileSync(path.join(stats,"research.json")));
    const buildings=JSON.parse(fs.readFileSync(path.join(stats,"structure.json")));
    const graph=JSON.parse(vm.runInContext("JSON.stringify(TR_ECON_RESEARCH)",api));
    for(const [id,row] of Object.entries(graph)) {
        assert.deepEqual(row,[research[id].researchPower || 0,research[id].researchPoints,...research[id].requiredResearch || []]);
        for(const dependency of row.slice(2)) assert.ok(graph[dependency],dependency);
    }
    for(const [id,price] of Object.entries(vm.runInContext("TR_ECON_BUILD_POWER",api))) {
        assert.equal(price,buildings[id].buildPower || 0,id);
    }
});
test("an early gun enables production while engineering and damage use separate labs",()=>{
    const {api,view,struct,calls,completed}=fixture("growth");
    view.structs=[struct(8,"RESEARCH_LAB",13,13)];
    view.techs=[{id:"R-Sys-Engineering01",power:37},{id:"R-Wpn-MG1Mk1",power:1}];
    const plan=()=>api.trEconPaths(view,api.trEconTargets(view,{needs:{}}));
    api.trEconResearch(view,plan());
    assert.equal(calls[0].stat,"R-Wpn-MG1Mk1");
    api.trEconomyOrder(calls[0],true);
    completed.add(calls[0].stat);
    view.now+=5000;
    view.structs.push(struct(9,"RESEARCH_LAB",16,13));
    view.techs[1]={id:"R-Wpn-MG-Damage01",power:18};
    api.trEconReconcile(view);
    api.trEconResearch(view,plan());
    assert.deepEqual(calls.slice(1).map(o=>o.stat),["R-Sys-Engineering01","R-Wpn-MG-Damage01"]);
    assert.notEqual(calls[1].actors[0],calls[2].actors[0]);
});
test("an idle lab waits briefly for half-tracks but never delays emergency spending",()=>{
    const {api,view,struct,calls}=fixture("growth");
    view.structs=[struct(8,"RESEARCH_LAB",13,13),struct(2,"POWER_GEN",9,20),
        ...[1,2,3].map(i=>struct(10+i,"RESOURCE_EXTRACTOR",18,16+2*i))];
    view.techs=[{id:"R-Sys-Sensor-Turret01",power:28},{id:"R-Vehicle-Prop-Halftracks",power:37}];
    view.power=30;
    view.now=192000;
    const wait=(defense=0)=>api.trEconNextUpgrade(view,{needs:{defense}});
    assert.equal(wait(),true);
    assert.equal(wait(0.9),false);
    assert.equal(calls.length,0);
    view.now+=8000;
    assert.equal(wait(),false);
    view.power=40;
    assert.equal(wait(),false);
    assert.equal(calls.length,1);
    assert.equal(calls[0].stat,"R-Vehicle-Prop-Halftracks");
    assert.equal(api.trEconBudget(view),3);
});
test("two builders start separate laboratories once both factories are finished",()=>{
    const {api,view,truck,struct,calls}=fixture("growth");
    view.now=65000;
    view.droids=[truck(5,12,12),truck(6,19,15)];
    view.structs=[struct(21,"FACTORY",8,15),struct(22,"FACTORY",17,10)];
    assert.equal(api.trEconCrew(view,view.droids[0],view.droids),true);
    assert.equal(api.trEconCrew(view,view.droids[1],view.droids),true);
    assert.equal(calls.length,2);
    assert.ok(calls.every(o=>o.kind==="build" && o.stat==="A0ResearchFacility"));
    assert.notEqual(calls[0].actors[0],calls[1].actors[0]);
    assert.ok(Math.hypot(calls[0].x-calls[1].x,calls[0].y-calls[1].y)>3);
    assert.equal(api.trEconBudget(view),1100);
});

test("an unaffordable building waits before the site search, a zero-cost well still proceeds",()=>{
    const {api,view,truck,calls}=fixture("growth");
    view.power=40;
    const worker=truck(5);
    view.droids=[worker];view.oil=[{x:14,y:12}];
    api.trSite=()=>assert.fail("no site search");
    assert.equal(api.trEconBuild(view,worker,{stat:"A0LightFactory",priority:0.9}),false);
    assert.ok(api.trEconBuild(view,worker,{stat:"A0ResourceExtractor",priority:0.9,point:view.oil[0]}));
    assert.equal(calls[0].stat,"A0ResourceExtractor");
});

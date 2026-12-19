const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function lab(style = "growth", fixed = false) {
    const first = "R-Wpn-MG-Damage01";
    const next = "R-Wpn-MG-Damage02";
    const filler = {id:"R-Sys-Sensor-Turret01", power:30};
    const orders = [];
    const api = vm.createContext({
        TR_STYLE:style, TR_FIXED:fixed, BUILT:1, RESEARCH_LAB:4, RESOURCE_EXTRACTOR:6,
        trHasResearch:id=>id===first, trIdle:()=>true, trSubmit:i=>orders.push(i)
    });
    vm.runInContext(fs.readFileSync(path.join(__dirname, "../multiplay/skirmish/tragedy/economy.js"),"utf8"),api);
    const view = {droids:[],structs:[{id:7,stattype:4,status:1}],now:148000,power:200,queued:0,techs:[filler]};
    api.trLedger.orders.done = {key:"done",stat:first,kind:"research",actor:7,sent:true,cost:0};
    const run = () => api.trEconResearch(view,[{priority:1,next:view.techs}]);
    return {api,view,orders,next,run};
}

test("a completed gun upgrade leaves the lab free for the next capability refresh",()=>{
    const {api,view,orders,next,run} = lab();
    api.trEconReconcile(view);
    run();
    assert.equal(orders.length,0);
    view.now+=100;
    view.techs.unshift({id:next,power:37});
    run();
    assert.deepEqual(orders.map(o=>o.stat),[next]);
    assert.equal(api.trEconBudget(view),163);
});

test("an unavailable upgrade holds the lab for at most one half second",()=>{
    const {api,view,orders,run} = lab();
    api.trEconReconcile(view);
    view.now+=499;
    run();
    assert.equal(orders.length,0);
    view.now++;
    run();
    assert.equal(orders.length,1);
});

test("both free labs can take distinct topics at the next one-second economy tick",()=>{
    const {api,view,orders,next,run} = lab();
    view.structs.push({id:9,stattype:4,status:1});
    const engineering = {id:"R-Sys-Engineering01",power:37};
    view.techs=[engineering];
    api.trEconReconcile(view);
    run();
    assert.equal(orders.length,0);
    view.now+=1000;
    view.techs=[engineering,{id:next,power:37}];
    api.trEconReconcile(view);
    run();
    assert.deepEqual(orders.map(o=>o.stat),[engineering.id,next]);
    assert.deepEqual(orders.map(o=>o.actors[0]),[7,9]);
    assert.equal(api.trEconBudget(view),126);
});

test("the lab stays available for other policies and after the opening",()=>{
    for (const [style,fixed,now] of [["growth",true,148000],["late",false,148000],["growth",false,230000]]) {
        const {api,view,orders,run} = lab(style,fixed);
        view.now=now;
        api.trEconReconcile(view);
        run();
        assert.equal(orders.length,1);
    }
});

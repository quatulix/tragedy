// One serial input stream per script/player, including all virtual UI gestures.
var trMotor = {version: 1, initialized: false, times: [], last: -100000, fatigueUntil: 0, lockUntil: 0,
    selection: [], panel: "", drag: null, groups: [], nextSlot: 0, designs: {}, queue: [], current: null, serial: 0};

function trSubmit(intent) {
    if (!intent || typeof intent.key !== "string" || !Array.isArray(intent.actors) ||
        !Number.isFinite(intent.priority) || !(intent.expires > gameTime)) return false;
    if (trMotor.current && trMotor.current.intent.key === intent.key) return true;
    const distinct = Array.from(new Set(intent.actors));
    if (distinct.length !== intent.actors.length || !distinct.every(Number.isInteger)) return false;
    // Whitelist primitive fields; do not persist a caller's snapshots or live handle objects.
    const proposal = {key: intent.key, kind: intent.kind, actors: distinct.slice().sort((a,b) => a-b),
        priority: Math.min(1,Math.max(0,intent.priority)), expires: intent.expires,
        x: intent.x, y: intent.y, stat: intent.stat, target: intent.target};
    if (intent.design) {
        const d = intent.design;
        if (![d.body,d.prop,d.turret].every(s => typeof s === "string")) return false;
        proposal.design = {body:d.body, prop:d.prop, turret:d.turret, name:d.name || ""};
    }
    const previous = trMotor.queue.find(e => e.intent.key === proposal.key);
    if (previous) { previous.intent = proposal; return true; }
    if (trMotor.queue.length >= 128) return false;
    trMotor.queue.push({seq: ++trMotor.serial, since: gameTime, intent: proposal});
    return true;
}
function trSameIds(a,b) { return a.length === b.length && a.every((id,i) => id === b[i]); }
function trPruneControlState(view) {
    const mobile=new Set(view.droids.filter(d=>d.player===me).map(d=>d.id));
    const present=new Set([...mobile,...view.structs.filter(s=>s.player===me).map(s=>s.id)]);
    trMotor.selection=trMotor.selection.filter(id=>present.has(id));
    trMotor.groups=trMotor.groups.map(members=>members.filter(id=>mobile.has(id)));
}
function trInBox(d, box) {
    return d.x>=box.left && d.x<=box.right && d.y>=box.top && d.y<=box.bottom;
}
function trBoxIds(view, box) {
    return view.droids.filter(d=>trInBox(d,box)).map(d=>d.id).sort((a,b)=>a-b);
}
function trFinish(i, ok) {
    if (typeof trOnOrder === "function") trOnOrder(i,ok);
}
function trPlanInputs(intent, view) {
    const steps = [];
    let camera = {x:view.camera.x,y:view.camera.y};
    const radar = view.structs.some(s => s.stattype === HQ && s.status === BUILT);
    function gesture(name, data) { steps.push(Object.assign({name:name},data || {})); }
    function focus(obj, force) {
        if (!obj || (!force && trVisibleOnScreen(camera,obj))) return;
        const dx = obj.x-camera.x, dy = obj.y-camera.y;
        const n = radar ? 1 : Math.max(1,Math.ceil(Math.abs(dx)/12),Math.ceil(Math.abs(dy)/10));
        const start = camera;
        for (let j=1; j<=n; ++j) {
            gesture("camera",{x:Math.round(start.x+dx*j/n),y:Math.round(start.y+dy*j/n)});
        }
        camera = {x:obj.x,y:obj.y};
    }
    if (intent.kind === "look") {
        focus(intent,true);
        steps[steps.length-1].final = true;
        return steps;
    }
    const actors = trActors(intent,view);
    let panel = trMotor.panel;
    if (!trSameIds(trMotor.selection,intent.actors)) {
        panel = "";
        const alreadySelected=new Set(trMotor.selection);
        const slot = trMotor.groups.findIndex(g => trSameIds(g,intent.actors) && !g.some(id=>alreadySelected.has(id)));
        if (slot >= 0) {
            gesture("recall",{ids:intent.actors,slot:slot});
        } else {
            const xs=actors.map(a=>a.x), ys=actors.map(a=>a.y);
            const left=Math.min(...xs), right=Math.max(...xs), top=Math.min(...ys), bottom=Math.max(...ys);
            const box = {left:left,right:right,top:top,bottom:bottom};
            const canBox=actors.length>1 && right-left<12 && bottom-top<10 && trSameIds(trBoxIds(view,box),intent.actors);
            const wanted=new Set(intent.actors), grouped=new Set(trMotor.groups.flat());
            const bases=trMotor.groups.map((ids,index)=>({ids:ids,slot:index}));
            bases.push({ids:trMotor.selection,slot:-1});
            let best=null, bestCost=Infinity;
            if (actors.length>1 && actors.every(o=>o.type===DROID)) {
                for (const base of bases) {
                    if (!base.ids.length || base.ids.length>=actors.length || !base.ids.every(id=>wanted.has(id))) continue;
                    // Recalling a partly selected stock group also moves the
                    // real camera. Only use ordinary (non-centering) recalls.
                    if (base.slot>=0 && base.ids.some(id=>alreadySelected.has(id))) continue;
                    const included=new Set(base.ids), extras=actors.filter(o=>!included.has(o.id));
                    if (extras.some(o=>grouped.has(o.id))) continue;
                    let cost=base.slot<0 ? 0 : 1, cursor=camera;
                    for (const actor of extras) {
                        if (!trVisibleOnScreen(cursor,actor)) {
                            cost+=radar ? 1 : Math.max(Math.ceil(Math.abs(actor.x-cursor.x)/12),Math.ceil(Math.abs(actor.y-cursor.y)/10));
                            cursor=actor;
                        }
                        cost+=2;  // new Shift plus the actual extra hit target
                    }
                    if (cost<bestCost) {bestCost=cost;best={base:base,extras:extras};}
                }
            }
            // A legal drag already wins in three gestures, including a
            // one-step camera move. Prefer it on ties over complex selection.
            if (best && (!canBox || bestCost<3)) {
                let ids=best.base.ids.slice();
                if (best.base.slot>=0) gesture("recall",{ids:ids,slot:best.base.slot,extend:true});
                for (const actor of best.extras) {
                    focus(actor,false);
                    gesture("shift");
                    const oldIds=ids;
                    ids=oldIds.concat(actor.id).sort((a,b)=>a-b);
                    gesture("select",{actor:actor.id,beforeIds:oldIds,ids:ids,extend:true});
                }
            } else if (canBox) {
                focus({x:Math.floor((left+right+1)/2),y:Math.floor((top+bottom+1)/2)},true);
                gesture("box-start",{box:box}); gesture("box-end",{box:box,ids:intent.actors});
            } else {
                for (let index=0; index<actors.length; ++index) {
                    focus(actors[index],false);
                    if (index>0) gesture("shift");
                    gesture("select",{actor:actors[index].id,ids:intent.actors.slice(0,index+1)});
                }
            }
            if (actors.length>1) {
                const oldSlot=best && (!canBox || bestCost<3) ? trMotor.groups.findIndex(g=>trSameIds(g,best.base.ids)) : -1;
                gesture("ctrl"); gesture("bind",{ids:intent.actors,slot:oldSlot>=0?oldSlot:trMotor.nextSlot,rebound:oldSlot>=0});
            }
        }
    }
    function open(which) {
        if (panel!==which) { gesture("panel",{panel:which}); panel=which; }
    }
    if (intent.kind==="produce") {
        if (!trKnownDesign(intent,view)) {
            for (const stage of ["design","new-design","body","propulsion","turret-class","turret","confirm-design","close-design"]) gesture(stage);
            panel = "";
        }
        open("production");
    } else if (intent.kind==="research") {
        open("research");
    } else if (intent.kind==="build") {
        open("construction"); gesture("building-symbol"); focus(intent,false);
    } else if (intent.kind==="attack") {
        focus(view.contacts.find(c=>c.id===intent.target),false);
    } else if (typeof intent.target==="number") {
        focus(trOwnTarget(intent,view),false);
    } else if (trInside(intent.x,intent.y)) {
        focus(intent,false);
    }
    gesture("command",{final:true});
    return steps;
}
function trApplyStep(step) {
    if (step.name==="camera") trSetCamera(step.x,step.y);
    if (step.name==="panel") trMotor.panel=step.panel;
    if (step.name==="close-design") trMotor.panel="";
    if (step.name==="box-start") trMotor.drag=step.box;
    if (step.name==="box-end") trMotor.drag=null;
    if (step.name==="select" || step.name==="box-end" || step.name==="recall") {
        trMotor.selection=step.ids.slice(); trMotor.panel="";
    }
    if (step.name==="bind") {
        // A stock droid belongs to one numbered selection group at a time.
        const assigned=new Set(step.ids);
        trMotor.groups=trMotor.groups.map(group=>group.filter(id=>!assigned.has(id)));
        trMotor.groups[step.slot]=step.ids.slice();
        if (!step.rebound) trMotor.nextSlot=(step.slot+1)%10;
    }
}
function trExecutableStep(step, intent, view) {
    const m=trMotor, camera=view.camera;
    if (step.name==="camera") {
        return Math.abs(step.x-camera.x)<=12 && Math.abs(step.y-camera.y)<=10 ||
            view.structs.some(s=>s.stattype===HQ && s.status===BUILT);
    }
    if (step.name==="box-start" || step.name==="box-end") {
        const box=step.box;
        if (!trVisibleOnScreen(camera,{x:box.left,y:box.top}) ||
            !trVisibleOnScreen(camera,{x:box.right,y:box.bottom})) return false;
        if (step.name==="box-start") return trSameIds(trBoxIds(view,box),intent.actors);
        return !!m.drag && m.drag.left===box.left && m.drag.top===box.top &&
            trSameIds(trBoxIds(view,box),step.ids);
    }
    if (step.name==="select") {
        const actor=view.droids.concat(view.structs).find(o=>o.id===step.actor);
        if (!actor || !trVisibleOnScreen(camera,actor)) return false;
        if (step.ids.length>1 && !trSameIds(m.selection,step.beforeIds || step.ids.slice(0,-1))) return false;
        // Tile precision cannot discriminate two stacked mobile hit targets.
        return !view.droids.some(o=>o.id!==actor.id && o.x===actor.x && o.y===actor.y);
    }
    if (step.name==="recall") return !!m.groups[step.slot] && trSameIds(m.groups[step.slot],step.ids)
        && !m.selection.some(id=>step.ids.includes(id));
    if (step.name==="bind") return trSameIds(m.selection,step.ids);
    if (step.name!=="command") return true;
    if (!trSameIds(m.selection,intent.actors)) return false;
    if (intent.kind==="research") return m.panel==="research";
    if (intent.kind==="produce") return m.panel==="production";
    if (intent.kind==="build" && m.panel!=="construction") return false;
    if (intent.kind==="attack") {
        const contact=view.contacts.find(c=>c.id===intent.target);
        return !!contact && trVisibleOnScreen(camera,contact);
    }
    if (typeof intent.target==="number") {
        const target=trOwnTarget(intent,view);
        return !!target && trVisibleOnScreen(camera,target);
    }
    return !trInside(intent.x,intent.y) || trVisibleOnScreen(camera,intent);
}
function trMotorLoad() {
    if (!trMotor || !trMotor.initialized || trMotor.version!==1 || !Array.isArray(trMotor.times) ||
        trMotor.times.length>300 || !Array.isArray(trMotor.queue) ||
        !trMotor.times.every((t,index,list)=>Number.isFinite(t) && t<=gameTime && (index===0 || t>=list[index-1]+100)) ||
        !Number.isFinite(trMotor.last) || !Number.isFinite(trMotor.fatigueUntil)) {
        trMotor = {version:1,initialized:true,times:[],last:gameTime,fatigueUntil:0,lockUntil:gameTime+60000,
            selection:[],panel:"",groups:[],nextSlot:0,designs:{},queue:[],current:null,serial:0};
    }
    const pending = trMotor.queue.map(e=>e.intent);
    if (trMotor.current) pending.push(trMotor.current.intent);
    trMotor.current=null; trMotor.queue=[]; trMotor.selection=[]; trMotor.panel=""; trMotor.drag=null;
    trMotor.groups=[]; trMotor.nextSlot=0;
    trLens.tracks={}; trLens.live={}; trLens.cache=null; trLens.tick=-1; trLens.camera=null;
    trLens.capabilityTime=-1000; trLens.oilPoll=-1000; trLens.radarPoll=-1000; trLens.radar=[];
    trLens.flat={}; trLens.missing={}; trLens.footprints={};
    for (const i of pending) trFinish(i,false);
}
function trMotorTick(view) {
    const now=view.now, m=trMotor;
    trPruneControlState(view);
    m.initialized=true;
    if (now<m.inspectUntil) {
        const urgent=m.queue.some(e=>e.intent.priority>=0.95 &&
            ["move","repair","rearm"].includes(e.intent.kind) && trCanIssue(e.intent,view));
        if (!urgent) return;
        m.inspectUntil=0;
    }
    while (m.times.length && m.times[0]<=now-60000) m.times.shift();
    if (now<m.lockUntil || now-m.last<(now<m.fatigueUntil ? 400 : 100) || m.times.length>=300) return;
    const n1=m.times.filter(t=>t>now-1000).length;
    if (n1>=10) return;
    function rank(entry) {
        const base = entry.intent.priority;
        const age = Math.max(0, now - (entry.since == null ? now : entry.since));
        return Math.max(base, Math.min(0.85, base + 0.05 * Math.floor(age / 20000)));
    }
    m.queue.sort((a,b)=>rank(b)-rank(a) || a.intent.expires-b.intent.expires || a.seq-b.seq);
    let cancelDrag=false;
    if (m.current && (!trCanIssue(m.current.intent,view) ||
        (m.queue.length && m.queue[0].intent.priority>m.current.intent.priority+0.20 &&
         trCanIssue(m.queue[0].intent,view)))) {
        if (m.drag) cancelDrag=true;
        else { const cancelled=m.current.intent; m.current=null; trFinish(cancelled,false); }
    }
    while (!m.current && m.queue.length) {
        const next=m.queue.shift().intent;
        if (!trCanIssue(next,view)) { trFinish(next,false); continue; }
        m.current={intent:next,steps:trPlanInputs(next,view),index:0};
    }
    if (!m.current) return;
    const transaction=m.current, i=transaction.intent;
    let step=transaction.steps[transaction.index++];
    if (!cancelDrag && !trExecutableStep(step,i,view)) {
        if (m.drag) cancelDrag=true;
        else { m.current=null; trFinish(i,false); return; }
    }
    if (cancelDrag) step={name:"cancel-drag"};
    m.times.push(now); m.last=now;
    if (n1+1>=10 || m.times.filter(t=>t>now-2000).length>=15) m.fatigueUntil=Math.max(m.fatigueUntil,now+2000);
    let result=null;
    if (cancelDrag) {
        // Release/cancel the paid drag. A future selection starts afresh.
        // Never translate a changed rectangle into a hand-picked subset.
        m.drag=null; m.selection=[]; m.panel=""; m.current=null; result=false;
    } else trApplyStep(step);
    if (step.final) {
        m.current=null;
        try { result=!!trSendGesture(i,view); }
        catch (error) { dump("TRORDERERROR "+JSON.stringify({t:now,kind:i.kind,error:String(error)})); result=false; }
        if (result && i.kind==="produce") m.designs[trDesignKey(i.design)]=true;
        if (result && i.kind==="look" && i.key.startsWith("recon/look")) m.inspectUntil=now+1200;
    }
    dump("TRGEST "+JSON.stringify({t:now,time:now,player:me,key:i.key,kind:i.kind,step:step.name,
        n1:n1+1,n60:m.times.length,fatigueUntil:m.fatigueUntil,result:result,actors:i.actors,
        extendedSelection:step.extend?step.ids:undefined}));
    if (step.final || cancelDrag) trFinish(i,result);
}

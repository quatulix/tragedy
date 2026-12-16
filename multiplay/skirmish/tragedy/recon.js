// One observer and one paid camera at a time. Radar records are keyed only
// by their public 4x4 region. Only a new optical observation can name a class.
var trReconState = { regions:{}, cooldown:{}, serial:0, next:0, now:0, mission:null, last:null, vacancy:null };

function trReconCell(p) { return Math.floor(p.x/4)+","+Math.floor(p.y/4); }
function trReconDist(a,b) { return Math.hypot(a.x-b.x,a.y-b.y); }
function trReconClock() { return typeof gameTime==="number" ? gameTime : trReconState.now; }
function trReconAssigned(id) { return !!trReconState.mission && trReconState.mission.actor===id; }
function trReconWatchDue(now) {
    const mission=trReconState.mission;
    return !!mission && mission.phase==="watch" && now-mission.watchFrom>=1200;
}
function trReconFreeOil(now) {
    const p=trReconState.vacancy;
    return p && p.expires>now ? {x:p.x,y:p.y} : null;
}

function trReconLog(event,m,now) {
    if (typeof dump==="function") dump("TRRECON "+JSON.stringify({t:now,mission:m.number,source:m.source,
        phase:event,actor:m.actor,x:m.x,y:m.y,attempt:m.attempt}));
}

function trReconEnd(status,now) {
    const s=trReconState, m=s.mission;
    if (!m) return;
    s.last={status:status,time:now,actor:m.actor,source:m.source,x:m.x,y:m.y,mission:m.number};
    if (m.source==="frontier") {
        // A failed trip says nothing about oil or terrain. Only delay revisiting it.
        // A stall can be a detour or a bottleneck. Retry the sector once off
        // center, never the same failed point during the opening.
        if (status==="blocked" && typeof TR_STYLE!=="undefined" && TR_STYLE==="opening" && !m.offset) {
            s.cooldown["offset/"+m.cell]=330000;
        }
        s.cooldown["frontier/"+m.cell]=m.offset ? 330000 : now+60000;
        s.next=now;
        if (status!=="covered") s.searchAt=now+6000;
    } else {
        s.cooldown[m.cell]=now+(status==="unconfirmed"?60000:45000);
        s.next=now+8000;
    }
    trReconLog(status,m,now);
    s.mission=null;
}

function trReconMarkRegions(view) {
    const regions=trReconState.regions;
    for (const p of view.blips || []) {
        const key=trReconCell(p), old=regions[key];
        if (!old || view.now-old.last>1500) regions[key]={x:p.x,y:p.y,since:view.now,last:view.now};
        else old.last=view.now;
    }
    for (const key of Object.keys(regions)) if (view.now-regions[key].last>3000) delete regions[key];
    for (const key of Object.keys(trReconState.cooldown)) if (view.now>=trReconState.cooldown[key]) delete trReconState.cooldown[key];
}

function trReconProof(view,goal) {
    const at=p=>goal.source==="oil" ? p.x===goal.x && p.y===goal.y : trReconCell(p)===goal.cell;
    const free=(view.freeOilNow || []).find(at);
    if (free) return {status:"free-oil",site:free};
    const sight=view.contacts.find(c=>at(c) && (goal.source!=="oil" || c.kind==="structure"));
    if (sight) return {status:sight.role==="derrick"?"enemy-derrick":"optical-contact",site:sight};
    const ours=view.structs.find(s=>trStructureRole(s)==="derrick" && at(s));
    if (ours) return {status:"own-derrick",site:ours};
    return null;
}

function trReconReport(proof,now) {
    if (proof.status==="free-oil") trReconState.vacancy={x:proof.site.x,y:proof.site.y,expires:now+20000};
    trReconEnd(proof.status,now);
}

function trReconRisk(view, d, goal) {
    const air=trOwnRole(d)==="vtol";
    if (!air && view.risks && trRouteRisk(view,d,goal)>=0.5) return true;
    if (!Number.isFinite(trApproachDistance(d,goal,air,trIsHover(d)))) return true;
    if (trRouteExposure(view,d,goal)>=90) return true;
    const segment=trReconDist(d,goal), dx=goal.x-d.x,dy=goal.y-d.y;
    for (const enemy of view.contacts) {
        if (!trThreatValue(enemy)) continue;
        const k=segment?Math.max(0,Math.min(1,((enemy.x-d.x)*dx+(enemy.y-d.y)*dy)/(segment*segment))):0;
        if (trReconDist(enemy,{x:d.x+k*dx,y:d.y+k*dy})<8) return true;
    }
    return false;
}

function trReconScoutReady(view,d,strategy,frontier) {
    const role=trOwnRole(d);
    if (!d || d.health<80 || !["sensor","vtol","combat","heavy","indirect"].includes(role)) return false;
    if (role==="indirect" || (role==="sensor" && !d.isSensor)) return false;
    if (role==="vtol" && (!(d.weapons || []).length || d.weapons.some(w=>w.armed!=null && w.armed<70))) return false;
    if (!trWitnesses([d],[]).length) return false;
    if (trTacticalMemory.hurt[d.id] || trTacticalMemory.parked[d.id]!=null ||
        (trTacticalMemory.launchAfter || {})[d.id]>view.now) return false;
    if ((view.alarms || []).some(a=>view.now-a.time<=10000 && (a.id===d.id || trReconDist(a,d)<10))) return false;
    if ((strategy.fronts || []).some(f=>f.risk>=100 && f.deadline<=view.now+12000 && trReconDist(f,d)<=12)) return false;
    // The first vehicle can survey nearby before a second leaves the factory.
    // Revoke the exception on the first sign of pressure, even before dispatch.
    if (frontier && view.now<175000 && view.droids.filter(u=>trFightRole(trOwnRole(u))).length===1 &&
        !view.alarms.length && !view.contacts.length && !view.blips.length) return true;
    // At least one combat defender remains. A unit covering a recent truck or
    // base alarm cannot be loaned away merely because another scout is healthy.
    const defenders=view.droids.filter(u=>u.id!==d.id && u.health>=60 && trFightRole(trOwnRole(u)));
    if (!defenders.length) return false;
    if (trReconDist(d,view.home)<14 && !defenders.some(u=>trReconDist(u,view.home)<18)) return false;
    return true;
}

function trReconChoose(view,strategy) {
    const options=[], used=new Set();
    function add(p,source) {
        const cell=trReconCell(p);
        if (used.has(cell) || trReconState.cooldown[cell]>view.now) return;
        const goal={x:p.x,y:p.y,cell:cell,source:source};
        if (trReconProof(view,goal)) return;
        options.push(goal);used.add(cell);
    }
    for (const p of view.contestedOil || []) {
        if (view.now-p.last>=5000 && view.now-p.last<=120000) add(p,"oil");
    }
    for (const p of Object.values(trReconState.regions)) {
        if (view.now-p.last<=1000 && p.last-p.since>=5000) add(p,"radar");
    }
    if (!options.length) return null;
    let best=null, bestCost=Infinity;
    for (const d of view.droids) {
        if (!trReconScoutReady(view,d,strategy)) continue;
        const air=trOwnRole(d)==="vtol";
        for (const goal of options) {
            const distance=trReconDist(d,goal);
            if (distance>(air?54:32) || trReconRisk(view,d,goal)) continue;
            const cost=distance/(air?3:1.6)+(goal.source==="oil"?0:5)+(trOwnRole(d)==="sensor"?0:2);
            if (cost<bestCost || (cost===bestCost && d.id<best.actor)) {
                bestCost=cost;best=Object.assign({actor:d.id,air:air},goal);
            }
        }
    }
    return best;
}

// A moving friendly unit can discover public oil markers. Travel alone never
// grants a contact, an oil location or a construction order.
function trFrontierAlarm(view) {
    return (view.alarms || []).some(a=>view.now-a.time<10000 && trReconDist(a,view.home)<16);
}

function trFrontierUnsafe(view,goal) {
    const sector=goal.sector || goal;
    return trFrontierAlarm(view) || view.now>=330000 ||
        trRegions(view).some(p=>p.x===sector.x && p.y===sector.y && p.danger>0);
}

function trFrontierOffsets(view,p) {
    // Stay in the original twelve-tile sector, including partial edge sectors.
    return [[4,0],[-4,0],[0,4],[0,-4]].map(([dx,dy])=>({x:p.x+dx,y:p.y+dy}))
        .filter(q=>q.x>=2 && q.y>=2 && q.x<view.width-2 && q.y<view.height-2 &&
            Math.floor(q.x/12)===Math.floor(p.x/12) && Math.floor(q.y/12)===Math.floor(p.y/12));
}

function trFrontierChoose(view,strategy) {
    if (typeof TR_STYLE==="undefined" || TR_FIXED || view.now<120000 || view.now>=330000 ||
            strategy.consolidate || trFrontierAlarm(view)) return null;
    const s=trReconState;
    if (s.searchAt>view.now) return null;
    s.searchAt=view.now+1500;
    const last=s.last && s.last.source==="frontier" && s.last.status==="covered" ? s.last.actor : null;
    const scouts=view.droids.filter(d=>trOwnRole(d)==="combat" && trReconScoutReady(view,d,strategy,true) &&
        !view.droids.some(o=>o.id!==d.id && o.x===d.x && o.y===d.y));
    if (!scouts.length) return null;
    // Keep the first vehicle sweeping across fresh cells while builders claim
    // earlier discoveries. Prefer short trips away from the core and map edges.
    const center={x:view.width/2,y:view.height/2};
    const goals=trRegions(view).filter(p=>!p.seen && !p.danger && !p.own &&
        trReconDist(view.home,p)>=16 && !(s.cooldown["frontier/"+trReconCell(p)]>view.now));
    let best=null, cheapest=Infinity;
    for (const d of scouts) {
        for (const sector of goals) {
            const cell=trReconCell(sector);
            const offset=TR_STYLE==="opening" && s.cooldown["offset/"+cell]>view.now;
            for (const p of offset ? trFrontierOffsets(view,sector) : [sector]) {
                const distance=trReconDist(d,p);
                if (distance<6 || distance>25 || (view.now<175000 && trReconDist(view.home,p)>30)) continue;
                // Prefer a fresh sector over another trip to a stalled one.
                const cost=distance+0.72*trReconDist(center,p)+(d.id===last?-24:0)+(offset?24:0);
                if (cost>=cheapest || trReconRisk(view,d,p)) continue;
                best={x:p.x,y:p.y,cell:cell,actor:d.id,source:"frontier",offset:offset,
                    sector:{x:sector.x,y:sector.y}};
                cheapest=cost;
            }
        }
    }
    return best;
}

function trReconStance(view,m) {
    if (m.source==="frontier") return {x:m.x,y:m.y};
    // The ground witness' conservative core covers itself and tiles to its
    // east/south. Approach the remembered point from an adjacent tile. For an
    // anonymous cell, sample two separate parts of the public four-tile bin.
    const x=m.source==="oil" ? m.x-1 : Math.floor(m.x/4)*4+(m.attempt===0?1:2);
    const y=m.source==="oil" ? m.y-(m.attempt===0?1:0) : Math.floor(m.y/4)*4+(m.attempt===0?1:2);
    return {x:Math.max(1,Math.min(view.width-2,x)),y:Math.max(1,Math.min(view.height-2,y))};
}

function trReconIntent(view,m,kind,point) {
    if (m.pending || view.now<m.retryAt) return;
    const key="recon/"+kind+"/"+m.number+"/"+m.attempt;
    const intent={key:key,kind:kind,actors:[m.actor],x:Math.round(point.x),y:Math.round(point.y),
        priority:kind==="move"?0.67:0.76,expires:view.now+6000};
    m.pending=key;m.pendingUntil=intent.expires;
    if (trSubmit(intent)===false) {m.pending=null;m.retryAt=view.now+1000;}
}

function trReconPermit(intent,now,view) {
    const m=trReconState.mission;
    if (intent.key && intent.key.startsWith("recon/")) {
        if (!m || m.pending!==intent.key || intent.actors.length!==1 || intent.actors[0]!==m.actor || now>=m.until) return false;
        if (!view) return true;
        const d=view.droids.find(u=>u.id===m.actor);
        if (!d || d.health<65 || (view.alarms || []).some(a=>a.id===m.actor && now-a.time<3000)) return false;
        if (m.source==="frontier") return intent.kind==="move" && intent.x===m.x && intent.y===m.y &&
            !trFrontierUnsafe(view,m) && trReconScoutReady(view,d,{},true) && !trReconRisk(view,d,m);
        if (intent.kind==="look") return d.x===intent.x && d.y===intent.y;
        return intent.kind!=="hold" || trReconDist(d,m.stance)<=2;
    }
    if (!m || !(intent.actors || []).includes(m.actor)) return true;
    return intent.kind==="repair" || intent.kind==="rearm" || (intent.kind==="move" && intent.priority>=0.9);
}

function trReconOrder(intent,ok) {
    const m=trReconState.mission;
    if (!m || m.pending!==intent.key) return;
    const now=trReconClock();
    m.pending=null;
    if (!ok) {
        if (++m.failures>=2) trReconEnd("order-failed",now);
        else m.retryAt=now+700;
        return;
    }
    if (intent.kind==="move") {m.startedMoving=now;m.lastProgress=now;}
    if (intent.kind==="hold") {m.phase="focus";m.holdTime=now;}
    if (intent.kind==="look") {m.phase="watch";m.focus={x:intent.x,y:intent.y};m.watchFrom=now;}
    trReconLog(intent.kind,m,now);
}

function trRecon(view,strategy) {
    const s=trReconState, now=view.now;
    s.now=now;
    trReconMarkRegions(view);
    if (s.vacancy && (s.vacancy.expires<=now ||
        view.structs.some(o=>o.x===s.vacancy.x && o.y===s.vacancy.y && trStructureRole(o)==="derrick") ||
        view.contacts.some(o=>o.x===s.vacancy.x && o.y===s.vacancy.y && o.kind==="structure"))) s.vacancy=null;
    view.reconFreeOil=trReconFreeOil(now);
    // Continue without a tactics tick borrowing this scout between legs.
    if (s.mission && s.mission.source==="frontier") {
        const scout=view.droids.find(u=>u.id===s.mission.actor);
        if (strategy.consolidate || trFrontierUnsafe(view,s.mission)) {trReconEnd("recalled",now);return;}
        if (scout && trReconDist(scout,s.mission)<=3) trReconEnd("covered",now);
    }
    if (!s.mission && now>=s.next) {
        const choice=trReconChoose(view,strategy) || trFrontierChoose(view,strategy);
        if (!choice) return;
        s.mission=Object.assign(choice,{number:++s.serial,phase:"travel",attempt:0,failures:0,
            until:now+45000,retryAt:now,startedMoving:null,lastProgress:now,best:Infinity,pending:null});
        s.mission.stance=trReconStance(view,s.mission);
        trReconLog("assigned",s.mission,now);
    }
    const m=s.mission;
    if (!m) return;
    const d=view.droids.find(u=>u.id===m.actor);
    if (!d || now>=m.until) {trReconEnd(d?"expired":"scout-lost",now);return;}
    const proof=m.source==="frontier"?null:trReconProof(view,m);
    if (proof) {
        if (m.phase!=="watch") {trReconReport(proof,now);view.reconFreeOil=trReconFreeOil(now);return;}
        m.proof={status:proof.status,site:{x:proof.site.x,y:proof.site.y}};
    }
    if (!trReconScoutReady(view,d,strategy,m.source==="frontier") || trReconRisk(view,d,m.stance)) {trReconEnd("unsafe",now);return;}
    if (m.pending && now>=m.pendingUntil) {
        m.pending=null;
        if (++m.failures>=2) {trReconEnd("order-expired",now);return;}
    }
    const remaining=trReconDist(d,m.stance);
    if (m.phase==="travel") {
        if (remaining<=1.5) {m.phase="hold";m.pending=null;}
        else {
            if (m.source==="radar" && remaining>7 && (!s.regions[m.cell] || now-s.regions[m.cell].last>2500)) {
                trReconEnd("radar-faded",now);return;
            }
            if (remaining<m.best-0.8) {m.best=remaining;m.lastProgress=now;}
            if (m.startedMoving!=null && now-m.lastProgress>=9500) {trReconEnd("blocked",now);return;}
            if (m.startedMoving==null) trReconIntent(view,m,"move",m.stance);
            return;
        }
    }
    if (m.phase==="hold" || m.phase==="focus") {
        if (remaining>2) {trReconEnd("scout-displaced",now);return;}
        trReconIntent(view,m,m.phase==="hold"?"hold":"look",d);
        return;
    }
    if (trReconWatchDue(now)) {
        if (m.proof) {trReconReport(m.proof,now);view.reconFreeOil=trReconFreeOil(now);return;}
        if (trReconDist(d,m.focus)>1 || !view.camera || trReconDist(view.camera,m.focus)>2) {
            trReconEnd("focus-interrupted",now);return;
        }
        if (m.attempt===0 && m.source==="radar" && s.regions[m.cell] && now-s.regions[m.cell].last<=1000) {
            m.attempt++;m.phase="travel";m.startedMoving=null;m.lastProgress=now;
            m.best=Infinity;m.stance=trReconStance(view,m);m.retryAt=now;
        } else trReconEnd("unconfirmed",now);
    }
}

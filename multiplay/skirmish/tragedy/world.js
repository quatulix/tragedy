// Store only what an alarm about our own unit reveals.
var trAlarms = {};
var trTeamBeacons = {};

// Keep only our own losses and alarms. Their locations are route costs, never
// evidence of an enemy identity, an enemy position or an unseen resource.
var trLosses = [];
function trTruckLoss(truck) {
    if (TR_FIXED || trLosses.some(p=>p.id===truck.id)) return;
    trLosses.push({id:truck.id,x:truck.x,y:truck.y,time:gameTime});
    trSchedule.strategy=0;
    trSchedule.tactics=0;
    dump("TRRISK "+JSON.stringify({t:gameTime,event:"loss",id:truck.id,x:truck.x,y:truck.y}));
}

function trRouteRisk(view,from,to) {
    if (!view.risks || !view.risks.length) return 0;
    const dx=to.x-from.x, dy=to.y-from.y, length2=dx*dx+dy*dy;
    let risk=0;
    for (const p of view.risks) {
        const x=p.x-from.x, y=p.y-from.y;
        const dot=x*dx+y*dy;
        // A vehicle already inside may drive out. A route through the centre
        // remains risky even if its final destination is well beyond the loss.
        if (length2 && dot<=0 && Math.hypot(x-dx,y-dy)>Math.hypot(x,y)+1) continue;
        const t=length2 ? Math.min(1,Math.max(0,dot/length2)) : 0;
        const distance=Math.hypot(x-t*dx,y-t*dy);
        const age=(view.now-p.time)/(p.hit?30000:60000);
        const radius=(p.hit?9:12)*(1-0.5*age);
        if (distance<=radius) risk=Math.max(risk,1-0.5*age);
    }
    return risk;
}

// Visiting a sector is a route hint, never a proof of visibility. Store only
// friendly travel across ticks. Rebuild ownership and danger from each view.
var trTravel = {next:0, cells:{}};
function trRegionKey(p) {
    return Math.floor(p.x/12)+","+Math.floor(p.y/12);
}
function trRegions(view) {
    if (view.regions) return view.regions;
    const cells={};
    for (let y=0;y<view.height;y+=12) for (let x=0;x<view.width;x+=12) {
        const key=trRegionKey({x:x,y:y});
        cells[key]={x:Math.min(x+6,view.width-3),y:Math.min(y+6,view.height-3),
            seen:trTravel.cells[key]!=null && view.now-trTravel.cells[key]<180000,
            oil:0,own:0,danger:0,owned:null,free:null,contested:null};
    }
    const occupied=new Set();
    for (const p of view.structs) {
        occupied.add(trTileKey(p));
        if (trStructureRole(p)!=="derrick") continue;
        const r=cells[trRegionKey(p)];
        r.own++;
        r.owned={x:p.x,y:p.y};
        r.seen=true;
    }
    for (const p of view.contestedOil) {
        if (!occupied.has(trTileKey(p)) && view.now-p.last<=120000)
            cells[trRegionKey(p)].contested={x:p.x,y:p.y};
        occupied.add(trTileKey(p));
    }
    for (const p of view.oil) {
        const r=cells[trRegionKey(p)];
        r.oil++;
        if (!occupied.has(trTileKey(p))) r.free={x:p.x,y:p.y};
    }
    for (const p of view.alarms.concat(view.blips,view.contacts)) {
        const r=cells[trRegionKey(p)];
        if (r) r.danger++;
    }
    view.regions=Object.values(cells);
    return view.regions;
}

function trTeamBeacon(x, y, from, to) {
    if (from === me || from < 0 || from >= maxPlayers || !allianceExistsBetween(me, from)) return;
    if (to !== me && to !== ALLIES) return;
    if (x >= 0 && y >= 0 && x < mapWidth && y < mapHeight) {
        trTeamBeacons[from] = {x:x, y:y, from:from, time:gameTime};
    }
}

function trOwnAlarm(victim) {
    const previous = trAlarms[victim.id];
    trAlarms[victim.id] = {id: victim.id, x: victim.x, y: victim.y,
                           hit: typeof DROID!=="undefined" && victim.type===DROID &&
                                victim.droidType===DROID_CONSTRUCT && victim.health<80,
                           health: victim.health, time: gameTime, t: gameTime};
    if (!previous || gameTime-previous.time > 3000 ||
            (previous.health > 40 && victim.health <= 40) || previous.health-victim.health >= 15) {
        trSchedule.tactics = 0;
        // A hit is an immediate local alarm, not a new opponent identity.
        // Repeated damage events leave the ordinary inference tick in place.
    }
}

function trUpdateWorld(view) {
    if (typeof TR_STYLE!=="undefined" && !TR_FIXED && view.now>=trTravel.next) {
        for (const d of view.droids) trTravel.cells[trRegionKey(d)]=view.now;
        trTravel.next=view.now+1000;
    }
    view.maxPlayers = maxPlayers;
    const alarms = [];
    for (const id of Object.keys(trAlarms)) {
        const alarm = trAlarms[id];
        if (view.now - alarm.time <= 30000) alarms.push(alarm);
        else delete trAlarms[id];
    }
    view.alarms = alarms;
    if (trLosses.length) trLosses=trLosses.filter(p=>view.now-p.time<60000);
    view.truckLosses=trLosses;
    if (typeof TR_STYLE!=="undefined" && !TR_FIXED &&
            ["memory","both","finish","late","opening","growth"].includes(TR_STYLE)) {
        view.risks=trLosses.concat(alarms.filter(a=>a.hit));
    }
    view.allyObjectives = [];
    for (const sender of Object.keys(trTeamBeacons)) {
        const beacon = trTeamBeacons[sender];
        if (view.now - beacon.time <= 30000 && allianceExistsBetween(me, beacon.from)) view.allyObjectives.push(beacon);
        else delete trTeamBeacons[sender];
    }
    return view;
}

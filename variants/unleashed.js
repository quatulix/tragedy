// Loaded last, only in the UNLEASHED script context. Keep the growth planner,
// economy, order validation and callbacks shared with the regular package.
trEconStacked = function () { return false; };
trTacticalLook = function () {}; // All observed fronts are already in view.

trMotorTick = function (view) {
    trMotor.initialized = true;
    const batch = trMotor.queue;
    trMotor.queue = [];
    batch.sort((a,b) => b.intent.priority - a.intent.priority ||
        a.intent.expires - b.intent.expires || a.seq - b.seq);
    const busy = new Set();
    for (const {intent} of batch) {
        // Do not let a lower priority move cancel a rescue in the same tick.
        // Look requests from recon only acknowledge the current viewpoint.
        const look = intent.kind === "look";
        let ok = false;
        if (look || !intent.actors.some(id => busy.has(id))) {
            try {
                ok = !!trSendGesture(intent,view);
            } catch (error) {
                dump("TRORDERERROR " + JSON.stringify({t:view.now,kind:intent.kind,error:String(error)}));
            }
            if (ok && !look) {
                for (const id of intent.actors) busy.add(id);
                if (intent.kind === "produce") trMotor.designs[trDesignKey(intent.design)] = true;
            }
            if (!look) dump("TRDIRECT " + JSON.stringify({t:view.now,player:me,kind:intent.kind,
                actors:intent.actors,result:ok}));
        }
        trFinish(intent,ok);
    }
};

// Stock script visibility includes partially visible and fading contacts.
// Never request an unrestricted object list, hidden oil or another start.
trObserve = function () {
    const now = gameTime;
    if (trLens.cache && trLens.tick === now) return trLens.cache;
    const droids = enumDroid(me), structs = enumStruct(me);
    const start = startPositions[me], home = {x:start.x,y:start.y};
    // Keep terrain discovery local to friendly observers. No camera panning.
    for (const witness of trWitnesses(droids,structs)) {
        trWitnessMask([witness],witness.obj);
    }
    if (!trSurvey.contested) trSurvey.contested = {};
    const freeOilNow = [];
    for (const well of enumFeature(me,"OilResource")) {
        const cell = trCell(well.x,well.y);
        trSurvey.oil[cell] = {x:well.x,y:well.y};
        delete trSurvey.contested[cell];
        freeOilNow.push(trSurvey.oil[cell]);
    }
    const contacts = [], live = {}, tracks = {};
    const area = getScrollLimits();
    for (const obj of enumArea(area.x,area.y,area.x2,area.y2,ENEMIES,true)) {
        if (obj.type !== DROID && obj.type !== STRUCTURE) continue;
        const structure = obj.type === STRUCTURE;
        const role = structure ? trOwnStructureClass(obj) : trClassifyDroid(obj);
        const id = trLens.tracks[obj.id] || "u" + (++trSurvey.serial);
        tracks[obj.id] = id;
        live[id] = obj;
        const contact = {id,player:obj.player,x:obj.x,y:obj.y,role,kind:structure?"structure":"droid"};
        if (structure) contact.built = obj.status === BUILT;
        if (role === "vtol") contact.flying = obj.isFlying;
        if (obj.propulsion === "hover01") contact.prop = "hover";
        if (role === "indirect") contact.weaponRole = "indirect";
        contacts.push(contact);
        if (role === "derrick") {
            const cell = trCell(obj.x,obj.y);
            trSurvey.oil[cell] = {x:obj.x,y:obj.y};
            trSurvey.contested[cell] = {x:obj.x,y:obj.y,last:now};
        }
    }
    for (const s of structs) {
        if (s.stattype !== RESOURCE_EXTRACTOR) continue;
        const cell = trCell(s.x,s.y);
        trSurvey.oil[cell] = {x:s.x,y:s.y};
        delete trSurvey.contested[cell];
    }
    const radar = structs.some(s => s.stattype === HQ && s.status === BUILT);
    if (now-trLens.capabilityTime >= 500) {
        trLens.techs = enumResearch();
        trLens.templates = enumTemplates(me);
        trLens.capabilityTime = now;
    }
    trLens.tracks = tracks;
    trLens.live = live;
    trLens.tick = now;
    trLens.cache = {droids,structs,contacts,oil:Object.values(trSurvey.oil),freeOilNow,
        contestedOil:Object.values(trSurvey.contested),blips:trRadarPoints(radar,now,droids.concat(structs)),
        power:playerPower(me),queued:queuedPower(me),now,home,width:mapWidth,height:mapHeight,
        techs:trLens.techs,templates:trLens.templates,camera:trLens.camera || home};
    return trLens.cache;
};

// Re-evaluate the immediate fight before the shared planner divides the army
// into marching groups. A fresh ticket is required even for a wounded target.
const trMarchGroups = trFormGroups;
trFormGroups = function (view, army) {
    const mobile = [], contacts = view.contacts.map(c => {
        const object = trContactObject(c.id, view);
        const health = object && Number.isFinite(object.health) ? object.health : 100;
        const priority = trGun(c) ? 160 : c.role === "truck" ? 85 : c.role === "factory" ? 48 : 25;
        return {c, value:priority - health * 0.6, assigned:0};
    });
    for (const d of army) {
        if (d.isVTOL || d.hasIndirect) { mobile.push(d); continue; }
        const key = "unit/" + d.id, old = trTacticalMemory.orders["tac/" + key];
        const reach = Math.min(10, Math.max(6,(d.range || 0)/128) + 1);
        let best = null, score = -Infinity;
        for (const option of contacts) {
            const c = option.c, dist = trDistance(d,c);
            if (dist > reach || !trCanHit(d,c)) continue;
            const locked = old && old.signature === "attack|" + d.id + "|id=" + c.id;
            const value = option.value - 3*dist + (locked ? 20 : 0) -
                15*Math.max(0,option.assigned - 4);
            if (value > score) { best = option; score = value; }
        }
        if (!best) { mobile.push(d); continue; }
        best.assigned++;
        trTacticalIntent(view,key,"attack",[d],best.c,best.c.id,0.94,4000);
    }
    const ground = mobile.filter(d => !d.isVTOL && !d.hasIndirect && d.canHitGround!==false);
    if (ground.length && army.length>=4 && trUnleashedAdvance(view,ground)) {
        const assigned = new Set(ground);
        return trMarchGroups(view,mobile.filter(d=>!assigned.has(d)));
    }
    return trMarchGroups(view,mobile);
};

// Restrict emergency spending to threats near home. The shared policy also
// reacts to actual damage and builder losses.
const trBaseStyle = trSelectStyle;
trSelectStyle = function (view, strategy) {
    if (!view.contacts.some(c => trGun(c) && trDistance(c,view.home) < 20))
        strategy.needs.defense = Math.min(0.35,strategy.needs.defense);
    trBaseStyle(view,strategy);
};

// Resolve unusable locations on surveyed terrain before reserving a builder.
const trBaseSite = trSite;
trSite = function (view,stat,x,y) {
    for (let n=0; n<8; ++n) {
        const site = trBaseSite(view,stat,x,y);
        if (!site || structureCanFit(stat,site.x,site.y)) return site;
        trBlockSite(stat,site.x,site.y);
    }
    return null;
};

function trUnleashedAdvance(view, mobile) {
    const m = trTacticalMemory, now = view.now;
    const emergency = view.contacts.filter(c => trGun(c) && trDistance(c,view.home)<16);
    const relief = trNearest(emergency,view.home);
    const center = trCenter(mobile);
    if (!m.patrolUntil) m.patrolUntil = {};
    for (const tile of Object.keys(m.patrolUntil)) {
        if (m.patrolUntil[tile]<=now) delete m.patrolUntil[tile];
    }
    let goal = m.column;
    if (goal && (now>=goal.until || mobile.some(d=>trDistance(d,goal)<4))) {
        m.patrolUntil[trTileKey(goal)] = now+40000;
        goal = null;
    }
    if (!goal || now>=goal.review || relief) {
        let best = -Infinity, next = null;
        function offer(p,value) {
            if (m.patrolUntil[trTileKey(p)]>now && value<80) return;
            const score = value - trDistance(center,p) - 0.3*trDistance(view.home,p);
            if (score>best) { next=p; best=score; }
        }
        for (const c of view.contacts) {
            if (c.kind==="droid" && trFlying(c)) continue;
            const target = c.role==="factory" || c.role==="cyborgfactory" || c.role==="vtolfactory";
            offer(c,target?125:trGun(c)?95:c.role==="truck"?90:c.role==="derrick"?85:65);
        }
        for (const a of view.alarms) if (now-a.time<5000) offer(a,78);
        for (const b of view.blips) offer(b,50);
        for (const c of Object.values(m.observedSites)) {
            if (c.role==="factory" && now-c.last<60000) offer(c,72);
        }
        for (const h of trStartHypotheses(view)) offer(h,20);
        if (relief) next = relief;
        if (next) goal = {x:next.x,y:next.y,review:now+8000,until:now+35000};
    }
    m.column = goal;
    if (!goal) return false;
    for (const d of mobile) {
        const prior = m.orders["tac/unit/"+d.id];
        if (!relief && d.order===DORDER_SCOUT && prior && now-prior.time<7500) continue;
        if (trDistance(d,goal)>2)
            trTacticalIntent(view,"unit/"+d.id,"scout",[d],goal,null,0.78,12000);
    }
    return true;
}

// Keep the full set of current contacts for tactical choices. A transient
// contact should not enter the strategic threat estimate for four minutes.
const trBaseMemory = trFrontMemory;
trFrontMemory = function(view,player,identified) {
    player.sightMemory = (player.sightMemory || []).filter(c=>
        view.now-c.seen < (c.kind==="structure"?45000:7000));
    return trBaseMemory(view,player,identified).filter(c=>
        trDistance(c,view.home)<28 || c.role==="vtol" || c.role==="indirect");
};

// Dedicate one spare builder to finding the next cluster beyond our first
// string of wells. Locations are geometric guesses from the friendly start.
const trBaseScout = trEconScout;
trEconScout = function(view,truck,outward) {
    if (view.now<340000 && trEconCount(view,"A0ResourceExtractor")>=4 &&
            view.droids.filter(trEconTruck).length>=4 && !trEconOrders().some(o=>o.expedition)) {
        const {width:w,height:h,home}=view;
        const x=Math.floor(w/2),y=Math.floor(h/2);
        const farY=home.y<y ? h-1-Math.floor(h*0.06) : Math.floor(h*0.06);
        const farX=home.x<x ? w-1-Math.floor(w*0.06) : Math.floor(w*0.06);
        const legs=[{x,y:farY},{x:farX,y},{x,y}];
        for (const p of legs) {
            const tile=trTileKey(p);
            if (trLedger.explored[tile]!=null || trKnownTile(p.x,p.y) ||
                trDistance(truck,p)<12 || !trEconRouteOpen(view,truck,p)) continue;
            if (trEconSubmit(view,{key:"economy/expedition/"+truck.id+"/"+tile,kind:"move",
                    x:p.x,y:p.y,priority:0.72},truck,0,{survey:true,expedition:true})) return true;
        }
    }
    return trBaseScout(view,truck,outward);
};

// Convert spare power into throughput without waiting for the rolling factory
// usage window. Existing build reservations count towards the target.
const trBaseJobs = trEconBuildingList;
trEconBuildingList = function (view,strategy,truck,plans) {
    const jobs=trBaseJobs(view,strategy,truck,plans);
    const wells=trEconCount(view,"A0ResourceExtractor"), factories=trEconCount(view,"A0LightFactory");
    const funds=trEconBudget(view);
    if (wells>=4 && factories && trEconCount(view,"A0CommandCentre") && funds>=165 &&
            factories<Math.min(5,Math.floor(wells/3)+1) && trHasStructure("A0LightFactory") &&
            trDistance(truck,view.home)<22 && !jobs.some(j=>j.stat==="A0LightFactory"))
        jobs.push({stat:"A0LightFactory",priority:0.875});
    if (wells>=5 && trEconCount(view,"A0ResearchFacility")<3 && funds>=170 &&
            trHasStructure("A0ResearchFacility") && !jobs.some(j=>j.stat==="A0ResearchFacility"))
        jobs.push({stat:"A0ResearchFacility",priority:0.87});
    return jobs.sort((a,b)=>b.priority-a.priority);
};

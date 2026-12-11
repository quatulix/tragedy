// All foreign objects in this module are reduced, identified observations.
var trOpponentMemory = { players: {}, health: {}, hits: [], lastBucket: -1 };

var trProfileAbilities = {
    rush: "defense", raid: "mobility", cyborg: "antiCyborg", armor: "antiTank",
    oil: "expand", fortified: "siege", artillery: "siege", air: "antiAir", hover: "mobility"
};

function trDistance(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); }
function trBound(n) { return Math.max(0, Math.min(1, n)); }
function trNearest(list, from) {
    var best = null, distance = Infinity;
    for (const item of list) {
        const d = trDistance(item, from);
        if (d < distance) { best = item; distance = d; }
    }
    return best;
}

function trOwnRole(unit) {
    if (unit.role) return unit.role;
    const type = unit.droidType;
    if (typeof DROID_CONSTRUCT !== "undefined" && type === DROID_CONSTRUCT) return "truck";
    if (typeof DROID_REPAIR !== "undefined" && type === DROID_REPAIR) return "mechanic";
    if (typeof DROID_SENSOR !== "undefined" && type === DROID_SENSOR) return "sensor";
    if (unit.isVTOL || /v-tol/i.test(unit.propulsion || "")) return "vtol";
    if (typeof DROID_CYBORG !== "undefined" && type === DROID_CYBORG) return "cyborg";
    if (typeof DROID_CYBORG_SUPER !== "undefined" && type === DROID_CYBORG_SUPER) return "cyborg";
    const weapon = (unit.weapons || []).map(w => w.id || w.name || "").join(" ");
    if (/mortar|howitz|rocket-mrl|rocket-idf|missile-mdart|missile-hvyart/i.test(weapon)) return "indirect";
    if (/repair/i.test(weapon)) return "mechanic";
    if (/construct|spade/i.test(weapon)) return "truck";
    if (/sensor/i.test(weapon)) return "sensor";
    return weapon ? "combat" : "other";
}

function trStructureRole(s) {
    if (s.role) return s.role;
    const stat = s.name || "";
    if (s.stattype === (typeof RESOURCE_EXTRACTOR === "undefined" ? -1000 : RESOURCE_EXTRACTOR) || stat === "A0ResourceExtractor") return "derrick";
    if (s.stattype === (typeof REPAIR_FACILITY === "undefined" ? -1000 : REPAIR_FACILITY) || stat === "A0RepairCentre3") return "repair";
    if (s.stattype === (typeof REARM_PAD === "undefined" ? -1000 : REARM_PAD) || stat === "A0VtolPad") return "pad";
    if (s.stattype === (typeof FACTORY === "undefined" ? -1000 : FACTORY) || stat === "A0LightFactory") return "factory";
    return "structure";
}

function trBorn(s) { return typeof BUILT === "undefined" || s.status === undefined || s.status === BUILT; }
function trFightRole(role) { return ["combat", "cyborg", "heavy", "hover", "indirect", "vtol", "aa", "defense"].indexOf(role) >= 0; }
function trFlying(c) { return c.role === "vtol"; }
function trGun(c) { return trFightRole(c.role) && c.role !== "aa"; }
function trIsHover(c) { return c.role === "hover" || /hover/i.test(c.prop || c.propulsion || ""); }
function trIsHeavy(c) { return c.role === "heavy" || c.bodyClass === "heavy"; }
function trThreatValue(c) {
    const values = { cyborg: 65, combat: 105, hover: 115, heavy: 190, vtol: 160, defense: 140, indirect: 130, aa: 85 };
    return values[c.role] || 0;
}

function trFresh(now, then, half) {
    if (then == null || now < then || now - then > 4 * half) return 0;
    return Math.pow(2, -(now - then) / half);
}

function trUpdateDamage(view) {
    const current = {}, hits = trOpponentMemory.hits.filter(h => view.now - h.time <= 120000);
    for (const item of view.droids.concat(view.structs)) {
        const old = trOpponentMemory.health[item.id];
        if (old !== undefined && item.health < old) {
            hits.push({ own: item.id, x: item.x, y: item.y, time: view.now, loss: old - item.health });
        }
        if (Number.isFinite(item.health)) current[item.id] = item.health;
    }
    for (const alarm of view.alarms || []) {
        const when = alarm.time === undefined ? view.now : alarm.time;
        if (!hits.some(h => h.own === alarm.id && h.time === when)) hits.push({ own: alarm.id, x: alarm.x, y: alarm.y, time: when, loss: 0 });
    }
    trOpponentMemory.health = current;
    trOpponentMemory.hits = hits.slice(-120);
}

function trDamageEncounters(view) {
    const weapons = (view.contacts || []).filter(c => c.id != null && c.player != null && trGun(c));
    const encounters = [];
    for (const hit of trOpponentMemory.hits) {
        if (view.now - hit.time > 2000) continue;
        const nearby = weapons.filter(c => trDistance(c,hit) <= (c.role === "indirect" ? 16 : 8));
        if (nearby.length) encounters.push({h:hit, attackers:nearby});
    }
    return encounters;
}

function trTerrainClass(x, y) {
    if (typeof trTerrainAt !== "function") return "unknown";
    const t = trTerrainAt(x, y);
    if (t == null) return "unknown";
    if (t === "water" || (typeof TER_WATER !== "undefined" && t === TER_WATER)) return "water";
    if (t === "cliff" || (typeof TER_CLIFFFACE !== "undefined" && t === TER_CLIFFFACE)) return "cliff";
    return "land";
}

function trTileKey(p) { return p.x + "," + p.y; }

function trBuildTracks(view, player, cs) {
    const tracks = {}, anchors = view.structs.filter(s => trBorn(s) && ["factory","derrick"].includes(trStructureRole(s))).concat([view.home]);
    for (const c of cs) {
        const prev = player.tracks[c.id];
        const continuous = prev && view.now - prev.seen <= 2000;
        const samples = continuous ? prev.samples.filter(s => view.now - s.time <= 21000) : [];
        if (!samples.length || view.now - samples[samples.length - 1].time >= 1000)
            samples.push({ x: c.x, y: c.y, time: view.now });
        const anchor = trNearest(anchors, c);
        const delta = samples.length && view.now - samples[0].time >= 18000 ? trDistance(samples[0], anchor) - trDistance(c, anchor) : 0;
        const surface = trIsHover(c) ? trTerrainClass(c.x,c.y) : "unknown";
        const track = { samples: samples, seen: view.now, delta: delta, x: c.x, y: c.y,
            water: surface === "water" ? view.now : continuous ? prev.water : null,
            landed: continuous && prev.water != null && surface === "land" && view.now - prev.water <= 20000,
            first: continuous ? prev.first : view.now };
        tracks[c.id] = track;
    }
    // Dropping a ticket breaks identity. Only remembered locations remain eligible for scouting.
    player.tracks = tracks;
    return tracks;
}

function trUpdateProfiles(view, player, cs, tick, encounters) {
    const tracks = trBuildTracks(view, player, cs);
    const role = name => cs.filter(c => c.role === name);
    const mobile = cs.filter(c => c.kind === "droid" && trGun(c) && !trFlying(c));
    const nearby = (list, point, range) => list.filter(c => trDistance(c, point) <= range);
    const clustered = (list, n, r) => list.some(p => nearby(list,p,r).length >= n);
    const cyborgs = role("cyborg"), heavy = mobile.filter(trIsHeavy), air = role("vtol");
    const hovers = cs.filter(c => trIsHover(c));
    const forts = role("defense"), enemyBase = cs.find(c => ["hq","factory","vtolfactory"].includes(c.role));
    if (enemyBase) player.base = {x:enemyBase.x, y:enemyBase.y};
    const derricks = view.structs.filter(s => trStructureRole(s) === "derrick" && trDistance(s,view.home)>16);
    // A hit and a nearby weapon establish local pressure. Attribute a style
    // only when every plausible visible contact has the same owner.
    const coHit = encounters.filter(e => e.attackers.every(c => c.player === player.id));
    let rushHit = null;
    let corePressure = false;
    for (const {h, attackers} of coHit) {
        if (attackers.filter(c => mobile.includes(c)).length >= 2) {
            rushHit = Math.max(rushHit === null ? h.time : rushHit, h.time);
            if (trDistance(h,view.home) <= 16) corePressure = true;
        }
        const oil = trNearest(derricks,h);
        if (oil && trDistance(oil,h)<=7 && attackers.some(c => c.kind === "droid")) player.raids[trTileKey(oil)] = h.time;
    }
    for (const k of Object.keys(player.raids)) if (view.now-player.raids[k]>120000) delete player.raids[k];
    for (const c of role("derrick")) {
        const key = trTileKey(c), prior = player.oilSites[key];
        if (!prior) player.oilSites[key] = {x:c.x,y:c.y,observedConstruction:false,time:null};
        const site = player.oilSites[key];
        if (c.building === true || c.built === false || c.construction === true) {
            site.time = view.now; site.observedConstruction = true;
            const builder=trNearest(role("truck"),c);
            if (builder && trDistance(builder,c)<=4) {
                site.worker=builder.id; site.workTime=view.now;
            }
        } else if (site.observedConstruction && c.built === true) {
            site.time = view.now; site.observedConstruction = false;
        }
    }
    const outerBuilt = Object.values(player.oilSites).filter(s=>player.base && trDistance(s,player.base)>16 &&
        s.time!=null && view.now-s.time<=90000).sort((a,b)=>b.time-a.time);
    const workingSites = outerBuilt.filter(s=>s.workTime!=null && view.now-s.workTime<=60000);
    const distinctWorkers=workingSites.some((a,i)=>workingSites.slice(i+1).some(b=>a.worker!==b.worker &&
        trDistance(a,b)>8+4*Math.abs(a.workTime-b.workTime)/1000));
    const movingIn = mobile.filter(c => tracks[c.id].delta>=4);
    const leaving = mobile.filter(c => tracks[c.id].delta<=-4);
    const now = view.now, isRaid = Object.keys(player.raids).length >= 2;
    const raidMoving = mobile.filter(c => {
        const sample = tracks[c.id].samples[0];
        return derricks.some(o => trDistance(sample,o)-trDistance(c,o)>=4) && Object.keys(player.raids).length > 0;
    });
    const seenLosses = (view.confirmedLosses || []).filter(c => c.player === player.id && now-c.time<=20000);
    const stationary = mobile.filter(c => now-tracks[c.id].first>=60000 && trDistance(tracks[c.id].samples[0],c)<=2);
    const bank = hovers.filter(c => tracks[c.id].landed);
    const artillery = cs.filter(c => c.role==="indirect" || c.weaponRole==="indirect");
    const profileSignals = {
        rush: [now <= 300000 && (corePressure || clustered(movingIn,3,14)), rushHit !== null, leaving.length>=2],
        raid: [isRaid, raidMoving.length>=2, stationary.length>=2 && cs.some(c=>c.building === true && nearby(stationary,c,6).length>=2)],
        cyborg: [cyborgs.length>=4, mobile.some(p => {const g=nearby(mobile,p,12); return g.length>=6 && g.filter(c=>c.role==="cyborg").length*3>=g.length*2;}), mobile.length>=4 && cyborgs.length<=1 && mobile.length-cyborgs.length>=4],
        armor: [heavy.length>=3, heavy.filter(c => tracks[c.id].delta>=4).length>=2, leaving.filter(trIsHeavy).length + seenLosses.filter(trIsHeavy).length>=2],
        oil: [outerBuilt.length>=2, distinctWorkers, seenLosses.filter(c=>c.role==="derrick").length>=2],
        fortified: [clustered(forts,2,12), clustered(forts,3,16) || forts.some(f=>f.building === true && nearby(role("truck"),f,4).length), seenLosses.filter(c=>c.role==="defense").length>=2],
        artillery: [artillery.some(c=>nearby(role("sensor"),c,15).length>0), clustered(artillery,2,15), seenLosses.some(c=>c.role==="sensor") && seenLosses.some(c=>c.role==="indirect")],
        air: [air.length>=2, role("pad").length+role("vtolfactory").length>0, seenLosses.filter(trFlying).length>=2 || seenLosses.some(c=>c.role==="vtolfactory")],
        hover: [bank.length>=2, bank.some(c=>c.role==="truck" && nearby(role("derrick"),c,5).some(o=>o.building === true || o.built === false)) || coHit.some(p=>p.attackers.some(c=>bank.includes(c))), hovers.filter(c=>tracks[c.id].delta<=-4 && trTerrainClass(c.x,c.y)==="water").length>=2]
    };
    for (const key of Object.keys(profileSignals)) {
        const p = player.profiles[key] || { obs:[null,null,null], score:0, active:false, high:0, low:0 };
        const signals = profileSignals[key];
        for (let i=0; i<3; ++i) {
            if (!signals[i]) continue;
            if (key==="rush" && i===1) p.obs[i]=Math.max(p.obs[i] === null ? rushHit : p.obs[i],rushHit);
            else if (key==="raid" && i===0) p.obs[i]=Math.max.apply(null,Object.values(player.raids));
            else if (key==="oil" && i===0) p.obs[i]=outerBuilt[0].time;
            else if (key==="oil" && i===1) p.obs[i]=Math.max.apply(null,workingSites.map(s=>s.workTime));
            else p.obs[i]=now;
        }
        const a = trFresh(now,p.obs[0],key==="fortified"?180000:60000);
        const b = trFresh(now,p.obs[1],key==="air"?180000:60000);
        p.score=trBound(0.6*a + 0.4*b - 0.5*trFresh(now,p.obs[2],60000));
        if (tick) {
            p.high=p.score>=0.65 ? p.high+1 : 0;
            p.low=p.score<0.40 ? p.low+1 : 0;
            if (p.high>=2) p.active=true;
            if (p.low>=3) p.active=false;
        }
        player.profiles[key]=p;
    }
}

function trLineDistance(from, to, air, hover) {
    const length=trDistance(from,to);
    if (air || !length) return length;
    const steps=Math.min(32,Math.ceil(length));
    for (let i=1;i<=steps;i++) {
        const surface=trTerrainClass(Math.round(from.x+(to.x-from.x)*i/steps),Math.round(from.y+(to.y-from.y)*i/steps));
        if (surface==="cliff" || (!hover && surface==="water")) return Infinity;
    }
    return length;
}

function trApproachDistance(from, to, air, hover) {
    const direct=trLineDistance(from,to,air,hover);
    if (Number.isFinite(direct)) return direct;
    const length=trDistance(from,to), dx=(to.x-from.x)/length,dy=(to.y-from.y)/length;
    let best=Infinity;
    // Test a small set of possible flanks on *known* ground. An unobserved far
    // shore cannot turn a confirmed water barrier into a usable crossing.
    for (const offset of [-12,12,-6,6,-3,3]) {
        const p={x:Math.round((from.x+to.x)/2-dy*offset),y:Math.round((from.y+to.y)/2+dx*offset)};
        if (trTerrainClass(p.x,p.y)!=="land") continue;
        const first=trLineDistance(from,p,false,hover), second=trLineDistance(p,to,false,hover);
        if (Number.isFinite(first+second)) best=Math.min(best,first+second);
    }
    return best;
}

function trFrontMemory(view, player, identified) {
    const old=player.sightMemory || [], fresh=[], used={};
    for (const c of identified) {
        if (!trThreatValue(c)) continue;
        // Reacquiring a contact cannot create an extra remembered combatant just
        // because the optical adapter issued it a different ticket.
        const match=old.filter((s,i)=>!used[i] && s.role===c.role &&
            (s.ticket===c.id || trDistance(s,c)<=Math.min(18,2+Math.max(0,view.now-s.seen)/1000*2)))
            .sort((a,b)=>trDistance(a,c)-trDistance(b,c))[0];
        if (match) used[old.indexOf(match)]=true;
        fresh.push({x:c.x,y:c.y,role:c.role,kind:c.kind,player:c.player,prop:c.prop,bodyClass:c.bodyClass,
            ticket:c.id,seen:view.now});
    }
    for (let i=0;i<old.length;i++) {
        const s=old[i];
        if (!used[i] && trFresh(view.now,s.seen,s.kind==="structure"?180000:60000)>0)
            fresh.push(s);
    }
    player.sightMemory=fresh.slice(0,256);
    return player.sightMemory;
}

function trStrategy(view) {
    trUpdateDamage(view);
    const encounters=trDamageEncounters(view);
    const bucket=Math.floor(view.now/10000), tick=bucket!==trOpponentMemory.lastBucket;
    trOpponentMemory.lastBucket=bucket;
    const contacts=view.contacts || [], grouped={};
    for (const c of contacts) {
        if (c.player == null || c.id == null) continue;
        (grouped[c.player] || (grouped[c.player]=[])).push(c);
        if (!trOpponentMemory.players[c.player]) trOpponentMemory.players[c.player]={id:c.player,profiles:{},tracks:{},raids:{},oilSites:{}};
    }
    const needs={antiAir:0,antiTank:0,antiCyborg:0,siege:0,mobility:0,defense:0,expand:0,scout:0}, profiles={}, observedThreats=[];
    for (const id of Object.keys(trOpponentMemory.players)) {
        const player=trOpponentMemory.players[id];
        trUpdateProfiles(view,player,grouped[id] || [],tick,encounters);
        observedThreats.push.apply(observedThreats,trFrontMemory(view,player,grouped[id] || []));
        profiles[id]=player.profiles;
        for (const key of Object.keys(player.profiles)) {
            const p=player.profiles[key], ability=trProfileAbilities[key];
            if (p.active) needs[ability]=Math.max(needs[ability],0.35*p.score);
            else needs.scout=Math.max(needs.scout,0.25*p.score);
        }
    }
    const fronts=[];
    function front(point, value) {
        if (!fronts.some(f=>trDistance(f,point)<10)) fronts.push({x:point.x,y:point.y,id:trTileKey(point),value:value,
            gaps:{},enemies:{},evidence:{},deadlines:{},deadline:Infinity,share:0,demands:[]});
    }
    front(view.home,1);
    for (const oil of view.structs.filter(s=>trBorn(s) && trStructureRole(s)==="derrick")) front(oil,0.7);
    for (const aid of view.allyObjectives || []) front(aid,0.7);
    const pressures=fronts.map(f=>new Set(encounters.filter(e=>trDistance(e.h,f)<=8)
        .flatMap(e=>e.attackers.map(c=>c.id))));
    for (const c of observedThreats) {
        const worth=trThreatValue(c)*trFresh(view.now,c.seen,c.kind==="structure"?180000:60000);
        if (!worth) continue;
        const ability=trFlying(c)?"antiAir":trIsHeavy(c)?"antiTank":c.role==="cyborg"?"antiCyborg":c.role==="defense"||c.role==="indirect"?"siege":"defense";
        const weights=fronts.map((f,i)=>{
            const d=trApproachDistance(c,f,trFlying(c),trIsHover(c));
            const reach=c.role==="indirect"?14:7, speed=trFlying(c)?4:trIsHover(c)?2.4:1.6;
            const engaged=Number.isFinite(d) && pressures[i].has(c.ticket);
            const t=engaged?0:c.kind==="structure" && d>reach?Infinity:Math.max(0,d-reach)/speed;
            const intent=trOpponentMemory.players[c.player] && trOpponentMemory.players[c.player].tracks[c.ticket];
            return {t:t,w:f.value*Math.max(0,1-t/180)*(engaged || d<=reach || (intent && intent.delta>=4)?1:0.5)};
        });
        const divisor=Math.max(1,weights.reduce((sum,v)=>sum+v.w,0));
        fronts.forEach((f,i)=>{
            const w=weights[i];
            if (!w.w) return;
            f.gaps[ability]=(f.gaps[ability] || 0)+worth*w.w/divisor;
            f.enemies[c.player]=true;
            f.deadline=Math.min(f.deadline,view.now+w.t*1000);
            f.deadlines[ability]=Math.min(f.deadlines[ability]==null?Infinity:f.deadlines[ability],view.now+w.t*1000);
            (f.evidence[ability] || (f.evidence[ability]=[])).push({player:c.player,x:c.x,y:c.y,seen:c.seen});
        });
    }
    // A unit's available value covers one capability on one nearby front.
    for (const d of view.droids.concat(view.pledgedDefenders || [])) {
        const role=trOwnRole(d);
        if (!trFightRole(role)) continue;
        const f=trNearest(fronts,d);
        if (!f || trDistance(d,f)>12) continue;
        const weapon=(d.weapons || []).map(w=>w.id || w.name || "").join(" ");
        const cover=["defense"];
        if (trOwnAntiAir(d)) cover.push("antiAir");
        if (/rocket|missile|cannon|rail/i.test(weapon)) cover.push("antiTank");
        if (/mg|flame|mortar/i.test(weapon)) cover.push("antiCyborg");
        if (role==="indirect") cover.push("siege");
        cover.sort((a,b)=>(f.gaps[b] || 0)-(f.gaps[a] || 0));
        const k=cover[0]; if (f.gaps[k]) f.gaps[k]=Math.max(0,f.gaps[k]-(d.cost || 80)*(d.health===undefined?1:d.health/100));
    }
    let total=0;
    for (const f of fronts) {
        f.risk=Object.values(f.gaps).reduce((a,b)=>a+b,0); total+=f.risk;
        for (const k of Object.keys(f.gaps)) {
            if (!f.gaps[k]) continue;
            const urgency=trBound(f.gaps[k]/300);
            needs[k]=Math.max(needs[k],urgency);
            f.demands.push({ability:k,priority:urgency,deadline:f.deadlines[k],expires:view.now+30000,evidence:f.evidence[k]});
        }
    }
    for (const f of fronts) f.share=total?0.8*f.risk/total:0;
    return {profiles:profiles,fronts:fronts,needs:needs,reserve:0.2};
}

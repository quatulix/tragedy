// Coordinates in the plan are tiles. All targets passed to the motor are live
// observation tickets or our own numeric object IDs.
var trTacticalMemory = { pending:{}, orders:{}, squads:{}, hurt:{}, parked:{}, patrol:{},
    observedSites:{}, cameraTime:-10000, nextGroup:0, seenGround:{}, now:0,
    battles:{}, rendezvous:{}, launchAfter:{}, routes:{}, scoutPause:{},
    probes:{}, probeVisits:{}, ownOil:{}, lostOil:{}, noRepair:{} };

// A launch appointment belongs to its own droids. Looking away revokes a
// target ticket, but must not authorize the same advance as an untimed scout.
function trTacticsCanIssue(intent, now) {
    if (!intent || !intent.key || !intent.key.startsWith("tac/")) return true;
    const m=trTacticalMemory;
    if (intent.policyEpoch!=null && intent.policyEpoch!==m.policyEpoch) return false;
    // Pending squad orders can outlive a member's withdrawal decision.
    if (intent.key.startsWith("tac/group") && intent.actors.some(id=>
        (m.hurt[id] && m.hurt[id].ground) || m.parked[id]!=null)) return false;
    if (intent.kind!=="attack" && intent.kind!=="scout" && !intent.advance) return true;
    if (m.focusUntil && (intent.key.startsWith("tac/groupWave/") || intent.key.startsWith("tac/groupSweep/")) &&
            intent.actors.some(id=>m.focusUntil[id]>now)) return false;
    const locks=m.launchAfter || {};
    return !intent.actors.some(id=>locks[id]>now);
}

function trResetTacticalHandles() {
    trTacticalMemory.pending={}; trTacticalMemory.orders={};
    trTacticalMemory.battles={}; trTacticalMemory.rendezvous={};
    for (const id of Object.keys(trOpponentMemory.players)) {
        const player=trOpponentMemory.players[id]; player.tracks={};
        for (const record of player.sightMemory || []) record.ticket=null;
    }
}

function trTacticsOrder(intent, ok) {
    const key=intent && intent.key;
    if (!key || key.indexOf("tac/")!==0) return;
    const m=trTacticalMemory, request=m.pending[key];
    delete m.pending[key];
    if (!request) return;
    if (m.wave && key.startsWith("tac/groupWave/")) {
        // A queue entry can be displaced or cancelled. Mark the recipients
        // of a location order only after the motor confirms its final input.
        const retry=m.wave.retry || (m.wave.retry={});
        for (const id of intent.actors) {
            if (ok) {
                m.wave.sent[id]={x:intent.x,y:intent.y,time:m.now,relief:!!request.relief};
                delete retry[id];
            } else retry[id]=m.now+2000;
        }
    }
    if (!ok) {
        // Repeated failed location commands can strand an entire squad while
        // the motor keeps retrying a long selection. An expired target ticket
        // on its own says nothing about the feasibility of the selection.
        const old=m.orders[key];
        const attempts=old && m.now-old.time<20000 ? old.attempts || 0 : 0;
        m.orders[key]={time:m.now,signature:request.signature,cooldown:1500,actors:request.actors,
            attempts:intent.kind==="scout" || intent.kind==="move" ? attempts+1 : 0};
        return;
    }
    const actual=[intent.kind,intent.actors.join(","),intent.target!=null?"id="+intent.target:intent.x+","+intent.y].join("|");
    m.orders[key]={time:m.now,signature:actual,cooldown:request.cooldown,actors:intent.actors};
    if (intent.kind==="look") m.cameraTime=m.now;
}

function trTacticalIntent(view, key, kind, actors, point, target, priority, cooldown, advance) {
    if (!point || !Number.isFinite(point.x) || !Number.isFinite(point.y)) return false;
    const m=trTacticalMemory, name="tac/"+key;
    const x=Math.max(0,Math.min(view.width-1,Math.round(point.x))), y=Math.max(0,Math.min(view.height-1,Math.round(point.y)));
    const ids=actors.map(u=>u.id).sort((a,b)=>a-b), expires=view.now+(priority>=0.95?5000:12000);
    // An object attack follows its target; it need not be reissued as that object moves.
    const signature=[kind,ids.join(","),target!=null?"id="+target:x+","+y].join("|");
    const p=m.pending[name], o=m.orders[name];
    if (p && p.expires>view.now && p.signature===signature) return false;
    if (o && o.signature===signature && view.now-o.time<o.cooldown) return false;
    if (o && o.signature===signature && kind==="scout" && typeof DORDER_SCOUT!=="undefined" &&
        actors.every(u=>u.order===DORDER_SCOUT)) {
        const distance=trDistance(trCenter(actors),point);
        if (o.distance==null || distance<o.distance-1) {o.distance=distance; o.progress=view.now;}
        if (view.now-o.progress<12000) return false;
    }
    const intent={key:name,kind:kind,actors:ids,x:x,y:y,priority:priority,expires:expires};
    if (m.policyEpoch!=null && (advance || kind==="scout")) intent.policyEpoch=m.policyEpoch;
    if (target!=null) intent.target=target;
    if (advance) intent.advance=true;
    if (!trTacticsCanIssue(intent,view.now) || trSubmit(intent)===false) return false;
    m.pending[name]={signature:signature,cooldown:cooldown,actors:ids,expires:expires};
    return true;
}

function trCenter(group) {
    const p={x:0,y:0};
    for (const u of group) { p.x+=u.x; p.y+=u.y; }
    p.x/=group.length; p.y/=group.length;
    return p;
}

function trTacticalLook(view, point, priority) {
    if (!point || view.now-trTacticalMemory.cameraTime<6000) return;
    if (view.camera && Math.abs(view.camera.x-point.x)<=4 && Math.abs(view.camera.y-point.y)<=3) return;
    trTacticalIntent(view,"camera","look",[],point,null,priority,7000);
}

function trScoutPoints(view) {
    // A regular sweep of the public map bounds. No known spawn, resource or map name is used.
    const points=[];
    const cols=Math.max(3,Math.min(11,Math.ceil(view.width/16))), rows=Math.max(3,Math.min(11,Math.ceil(view.height/16)));
    for (let y=0;y<rows;y++) for (let x=0;x<cols;x++)
        points.push({x:Math.round((x+0.5)*(view.width-1)/cols),y:Math.round((y+0.5)*(view.height-1)/rows)});
    return points;
}

function trStartHypotheses(view) {
    // Work in normalized board coordinates so rotations also fit a rectangular map.
    const cx=(view.width-1)/2, cy=(view.height-1)/2;
    if (cx<5 || cy<5) return [];
    const dx=(view.home.x-cx)/cx, dy=(view.home.y-cy)/cy;
    if (Math.hypot(dx,dy)<0.23) return [];
    const rotations=view.maxPlayers===2?[Math.PI]:[2*Math.PI/3,-2*Math.PI/3,Math.PI];
    const estimates=rotations.map(a=>[dx*Math.cos(a)-dy*Math.sin(a),dx*Math.sin(a)+dy*Math.cos(a)]);
    estimates.push([-dx,dy],[dx,-dy]);
    const points=[];
    for (const pair of estimates) {
        const p={x:Math.round(Math.max(3,Math.min(view.width-4,cx*(1+pair[0])))),
                 y:Math.round(Math.max(3,Math.min(view.height-4,cy*(1+pair[1]))))};
        if (trDistance(p,view.home)<Math.min(cx,cy)*0.65 || points.some(q=>trDistance(p,q)<8)) continue;
        points.push(p);
    }
    return points;
}

function trOilLaneGoals(view) {
    if (view.now<120000 || view.now>600000) return [];
    // Leave the opening fighters available for defense until the army can
    // send a scout group and still keep a ground force behind it.
    const defenders=view.droids.filter(d=>d.health>=70 && !d.isVTOL && d.canHitGround!==false && trFightRole(trOwnRole(d)));
    if (defenders.length<5) return [];
    const owned=view.structs.filter(s=>trBorn(s) && trStructureRole(s)==="derrick");
    const frontier=owned.filter(s=>trDistance(s,view.home)>=13).sort((a,b)=>trDistance(b,view.home)-trDistance(a,view.home));
    const goals=[];
    for (const rig of frontier) {
        if (goals.length>=3) break;
        const depth=trDistance(rig,view.home);
        const outward={x:Math.round(rig.x+10*(rig.x-view.home.x)/depth),y:Math.round(rig.y+10*(rig.y-view.home.y)/depth)};
        if (outward.x<3 || outward.y<3 || outward.x>=view.width-3 || outward.y>=view.height-3 ||
            owned.some(s=>trDistance(s,outward)<6) || goals.some(p=>trDistance(p,outward)<10)) continue;
        const knownOil=(view.oil || []).filter(p=>trDistance(p,outward)<=9 && !owned.some(s=>trTileKey(s)===trTileKey(p)));
        const goal=trNearest(knownOil,outward) || outward;
        goals.push(goal);
    }
    return goals;
}

function trProbeGoal(view,key,group) {
    const m=trTacticalMemory, c=trCenter(group);
    if (!m.failedProbes) m.failedProbes={};
    const remaining=m.probes[key];
    if (remaining) {
        const witness=trNearest(group,remaining), d=trDistance(witness,remaining);
        if (d<remaining.best-1) {remaining.progress=view.now;remaining.best=d;}
        if (d<=5) {
            if (remaining.arrived==null) remaining.arrived=view.now;
            trTacticalLook(view,witness,0.62);
        } else remaining.arrived=null;
        const visited=remaining.arrived!=null && view.now-remaining.arrived>=2500;
        if (visited || view.now-remaining.progress>=18000 || view.now-remaining.start>=140000) {
            if (visited) m.probeVisits[trTileKey(remaining)]=view.now;
            else m.failedProbes[trTileKey(remaining)]=view.now+30000;
            delete m.probes[key];
        } else return remaining;
    }
    const active=Object.values(m.probes);
    if (active.length>=2 || (active.length && group.length<3)) return null;
    // Explore the next oil lane outward from our own known frontier before
    // committing the opening squads to much longer geometric guesses.
    const lanes=trOilLaneGoals(view);
    const points=lanes.concat(trStartHypotheses(view));
    let best=null,score=Infinity;
    for (let i=0;i<points.length;i++) {
        const p=points[i], visited=m.probeVisits[trTileKey(p)];
        if (m.failedProbes[trTileKey(p)]>view.now || visited!=null && view.now-visited<240000 ||
                active.some(q=>trDistance(q,p)<12)) continue;
        // Avoid repeating a guess once a known economic site near it already has a current priority.
        const surface=trTerrainClass(p.x,p.y);
        if (surface==="cliff" || (surface==="water" && !group.every(u=>trIsHover(u) || trOwnRole(u)==="vtol"))) continue;
        const candidate=trDistance(c,p)+i*4;
        if (candidate<score) {best=p;score=candidate;}
    }
    if (!best) return null;
    const probe={x:best.x,y:best.y,start:view.now,progress:view.now,best:trDistance(c,best)};
    m.probes[key]=probe;
    if (lanes.includes(best)) dump("TROILLANE " + JSON.stringify({t:view.now,key:key,x:probe.x,y:probe.y,actors:group.length}));
    return probe;
}

function trScoutGoal(view, key, group) {
    const m=trTacticalMemory, center=trCenter(group), progress=m.patrol[key];
    if (!m.failedPatrols) m.failedPatrols={};
    if (progress) {
        const witness=trNearest(group,progress), distance=trDistance(witness,progress);
        if (distance<progress.best-1) {progress.best=distance;progress.progress=view.now;}
        if (distance<=3) {
            const location=trTileKey(witness), pause=m.scoutPause[key];
            if (!pause) {
                m.scoutPause[key]={location:location,since:view.now,start:view.now};
                trTacticalLook(view,witness,0.61);
                return progress;
            }
            if (pause.location!==location) {pause.location=location;pause.since=view.now;}
            if (view.now-pause.since<1200 && view.now-pause.start<5000) return progress;
        }
        if (distance<=3 || view.now-progress.progress>16000 || view.now-progress.start>75000) {
            if (distance<=3) m.seenGround[trTileKey(progress)]=view.now;
            else m.failedPatrols[trTileKey(progress)]=view.now+20000;
            delete m.patrol[key];
            delete m.scoutPause[key];
        } else return progress;
    }
    const goals=trScoutPoints(view), flying=group.every(u=>trOwnRole(u)==="vtol"), hover=group.every(trIsHover);
    const centerMap={x:(view.width-1)/2,y:(view.height-1)/2};
    let best=null, bestCost=Infinity;
    for (const p of goals) {
        if (m.failedPatrols[trTileKey(p)]>view.now) continue;
        const age=view.now-(m.seenGround[trTileKey(p)]===undefined?-1000000:m.seenGround[trTileKey(p)]);
        const terrain=trTerrainClass(p.x,p.y);
        if (!flying && (terrain==="cliff" || (!hover && terrain==="water"))) continue;
        const booked=Object.values(m.patrol).some(q=>trDistance(p,q)<7);
        const nearOwned=view.structs.some(s=>trDistance(s,p)<8);
        const dist=trDistance(center,p);
        const cost=dist+0.20*trDistance(p,centerMap)+(dist<6?60:0)+(nearOwned?45:0)+(booked?50:0)+Math.max(0,120000-age)/450;
        if (cost<bestCost) {best=p;bestCost=cost;}
    }
    if (!best) return null;
    m.patrol[key]={x:best.x,y:best.y,best:trDistance(center,best),progress:view.now,start:view.now};
    return m.patrol[key];
}

// An anonymous radar cell can change the kind of travel order. It cannot
// identify a target. Damage events refer only to our own group members.
function trMarchAlert(view, group) {
    if (typeof TR_STYLE==="undefined" || TR_FIXED || TR_STYLE!=="growth") return false;
    return (view.alarms || []).some(a=>view.now-a.time<6000 && group.some(d=>a.id===d.id)) ||
        (view.blips || []).some(p=>group.some(d=>trDistance(d,p)<=10));
}

function trDangerNear(view, point, radius) {
    return view.contacts.reduce((sum,c)=>sum+(trDistance(c,point)<=radius?trThreatValue(c):0),0);
}

function trFixedThreat(view, p) {
    let power=0;
    for (const s of Object.values(trTacticalMemory.observedSites)) {
        if (s.role!=="defense" || trDistance(s,p)>10) continue;
        power+=140*trFresh(view.now,s.last,90000);
    }
    return power;
}

function trRouteExposure(view, from, to) {
    let danger=0;
    const n=Math.max(1,Math.min(18,Math.ceil(trDistance(from,to)/4)));
    for (let i=1;i<=n;i++) {
        const k=i/n;
        danger=Math.max(danger,trFixedThreat(view,{x:from.x+k*(to.x-from.x),y:from.y+k*(to.y-from.y)}));
    }
    return danger;
}

function trFlankStep(view, group, objective) {
    const from=trCenter(group), direct=trDistance(from,objective);
    const power=group.reduce((sum,u)=>sum+(u.cost || 85)*(u.health==null?1:u.health/100),0);
    const exposure=trRouteExposure(view,from,objective);
    if (exposure<1 || power>=2.4*exposure) return objective;
    if (trFixedThreat(view,objective)>=power/2.4 || direct<2) return null;
    // A group already inside a remembered turret radius can leave it. Comparing
    // only the maximum exposure of the route would reject every escape.
    const forts=Object.values(trTacticalMemory.observedSites).filter(s=>s.role==="defense" && trFresh(view.now,s.last,90000)>0);
    if (trFixedThreat(view,from)>0 && forts.every(s=>{
        const x=objective.x-from.x, y=objective.y-from.y;
        const k=trBound(((s.x-from.x)*x+(s.y-from.y)*y)/(direct*direct));
        const nearest=trDistance(s,{x:from.x+k*x,y:from.y+k*y});
        const start=trDistance(s,from);
        return start<=10 ? nearest>=start-0.5 && trDistance(s,objective)>start : nearest>10;
    })) return objective;
    const dx=(objective.x-from.x)/direct,dy=(objective.y-from.y)/direct;
    let best=null, bestCost=Infinity;
    for (const offset of [-20,20,-13,13]) {
        const q={x:Math.round((from.x+objective.x)/2-dy*offset),y:Math.round((from.y+objective.y)/2+dx*offset)};
        if (q.x<2 || q.y<2 || q.x>=view.width-2 || q.y>=view.height-2) continue;
        const risk=Math.max(trRouteExposure(view,from,q),trRouteExposure(view,q,objective));
        if (risk>=exposure || risk>=power/2.4) continue;
        const cost=trDistance(from,q)+trDistance(q,objective)+risk/10;
        if (cost<bestCost) {best=q;bestCost=cost;}
    }
    return best;
}

function trMemoryObjective(view,group) {
    const m=trTacticalMemory, c=trCenter(group);
    let best=null, bestScore=-Infinity;
    for (const s of Object.values(m.observedSites)) {
        const value=({derrick:115,truck:75,factory:95,vtolfactory:86,pad:70,lab:78,generator:92,hq:75})[s.role];
        if (!value || s.last>=view.now || (s.visited!=null && s.visited>=s.last && view.now-s.visited<45000)) continue;
        const distance=trDistance(c,s);
        if (distance<=4) {s.visited=view.now; continue;}
        const score=value*trFresh(view.now,s.last,90000)-distance*0.55-trFixedThreat(view,s)*0.45;
        if (score>bestScore && score>0 && trFlankStep(view,group,s)) {best=s;bestScore=score;}
    }
    return best;
}

function trProtectOil(view,groups,held,claims) {
    const m=trTacticalMemory, ownOil={}, alerts=[];
    for (const s of view.structs) if (trStructureRole(s)==="derrick") ownOil[s.id]={x:s.x,y:s.y};
    for (const id of Object.keys(m.ownOil)) if (!ownOil[id]) {
        const old=m.ownOil[id];
        m.lostOil[trTileKey(old)]={x:old.x,y:old.y,time:view.now};
    }
    m.ownOil=ownOil;
    // These alarms identify the endangered own asset, never a hidden aggressor.
    for (const h of view.alarms || []) {
        if (view.now-h.time>22000) continue;
        const oil=trNearest(Object.values(ownOil),h);
        const s=view.structs.find(o=>o.id===h.id), truck=view.droids.find(d=>d.id===h.id && trOwnRole(d)==="truck");
        const core=trDistance(h,view.home)<12;
        if (!s && !truck && (!oil || trDistance(h,oil)>8) && !core) continue;
        const shelter=oil && trDistance(h,oil)<=8 ? oil:h;
        alerts.push({x:shelter.x,y:shelter.y,time:h.time,weight:core?1.12:1,urgent:view.now-h.time<5000});
    }
    for (const k of Object.keys(m.lostOil)) {
        const lost=m.lostOil[k];
        if (view.now-lost.time>60000 || Object.values(ownOil).some(s=>trTileKey(s)===k)) {delete m.lostOil[k];continue;}
        alerts.push({x:lost.x,y:lost.y,time:lost.time,weight:0.65,urgent:false});
    }
    alerts.sort((a,b)=>(b.weight*trFresh(view.now,b.time,18000))-(a.weight*trFresh(view.now,a.time,18000)));
    const assigned=[];
    for (const h of alerts) {
        if (assigned.some(p=>trDistance(p,h)<12)) continue;
        const candidates=Object.keys(groups).filter(k=>!held.has(k)).map(k=>{
            const g=groups[k], d=trApproachDistance(trCenter(g),h,g.every(u=>trOwnRole(u)==="vtol"),g.every(trIsHover));
            return {k:k,d:d};
        }).filter(a=>a.d<(h.urgent?46:32)).sort((a,b)=>a.d-b.d);
        if (!candidates.length) continue;
        const k=candidates[0].k;
        if (!trFlankStep(view,groups[k],h)) continue;
        held.add(k); claims[k]=h;assigned.push(h);
    }
}

function trSafeWaypoint(view,d,alternatives) {
    let best=null, score=Infinity;
    for (const p of alternatives) {
        const route=trApproachDistance(d,p,trOwnRole(d)==="vtol",trIsHover(d));
        if (!Number.isFinite(route)) continue;
        const mid={x:(d.x+p.x)/2,y:(d.y+p.y)/2};
        const cost=route+trDangerNear(view,p,8)*0.25+trDangerNear(view,mid,7)*0.10;
        if (cost<score) {best=p;score=cost;}
    }
    return best;
}

// Public 4.7.0 MP weapon estimates: expected unarmored direct damage/s (accuracy and
// reload included), max/min range in tiles, effect, targets (ground=1, air=2).
const TR_TACTICAL_WEAPONS = {
    "AAGun2Mk1": [27.63, 12.0, 0.0, "ANTI TANK", 2],
    "AAGun2Mk1Quad": [20.83, 16.0, 0.0, "ANTI TANK", 2],
    "AAGunLaser": [514.29, 18.0, 0.0, "ANTI TANK", 2],
    "BJeepMG": [15.4, 7.5, 0.0, "ANTI PERSONNEL", 1],
    "BTowerMG": [19.2, 7.5, 0.0, "ANTI PERSONNEL", 1],
    "BaBaCannon": [4.67, 7.5, 0.0, "ALL ROUNDER", 1],
    "BaBaMG": [11.25, 7.5, 0.0, "ANTI PERSONNEL", 1],
    "BabaFlame": [1.35, 3.0, 0.5, "FLAMER", 1],
    "BabaPitRocket": [11.33, 7.5, 1.0, "ANTI TANK", 1],
    "BabaPitRocketAT": [3.66, 7.5, 1.0, "ANTI TANK", 1],
    "BabaRocket": [4.86, 7.5, 1.0, "ANTI TANK", 1],
    "Bomb1-VTOL-LtHE": [60.0, 3.0, 0.0, "ARTILLERY ROUND", 1],
    "Bomb2-VTOL-HvHE": [100.0, 3.0, 0.0, "ARTILLERY ROUND", 1],
    "Bomb3-VTOL-LtINC": [72.73, 3.0, 0.0, "FLAMER", 1],
    "Bomb4-VTOL-HvyINC": [109.09, 3.0, 0.0, "FLAMER", 1],
    "Bomb5-VTOL-Plasmite": [120.0, 3.0, 0.0, "ARTILLERY ROUND", 1],
    "Bomb6-VTOL-EMP": [160.0, 5.0, 0.0, "ARTILLERY ROUND", 1],
    "BuggyMG": [17.6, 7.5, 0.0, "ANTI PERSONNEL", 1],
    "BusCannon": [5.13, 7.5, 0.0, "ALL ROUNDER", 1],
    "Cannon1-VTOL": [131.25, 10.0, 0.0, "ALL ROUNDER", 1],
    "Cannon1Mk1": [7.29, 7.5, 0.0, "ALL ROUNDER", 1],
    "Cannon2A-TMk1": [9.38, 8.0, 0.0, "ALL ROUNDER", 1],
    "Cannon375mmMk1": [12.5, 9.0, 0.0, "ALL ROUNDER", 1],
    "Cannon4AUTO-VTOL": [262.5, 11.0, 0.0, "ALL ROUNDER", 3],
    "Cannon4AUTOMk1": [10.58, 10.0, 0.0, "ALL ROUNDER", 3],
    "Cannon5Vulcan-VTOL": [200.0, 10.0, 0.0, "ALL ROUNDER", 1],
    "Cannon5VulcanMk1": [14.67, 8.0, 0.0, "ALL ROUNDER", 1],
    "Cannon6TwinAslt": [18.33, 8.0, 0.0, "ALL ROUNDER", 1],
    "CannonSuper": [53.83, 11.0, 0.0, "ALL ROUNDER", 1],
    "CommandTurret1": [13.33, 12.0, 0.0, "ALL ROUNDER", 3],
    "Cyb-Hvywpn-A-T": [43.12, 14.0, 0.5, "ANTI TANK", 3],
    "Cyb-Hvywpn-Acannon": [14.67, 7.0, 0.0, "ALL ROUNDER", 1],
    "Cyb-Hvywpn-HPV": [11.38, 8.5, 0.0, "ALL ROUNDER", 3],
    "Cyb-Hvywpn-Mcannon": [11.16, 5.92, 0.0, "ALL ROUNDER", 1],
    "Cyb-Hvywpn-PulseLsr": [31.0, 14.0, 0.0, "ANTI PERSONNEL", 3],
    "Cyb-Hvywpn-RailGunner": [24.0, 13.0, 0.0, "ALL ROUNDER", 1],
    "Cyb-Hvywpn-TK": [9.17, 10.0, 0.0, "ANTI TANK", 1],
    "Cyb-Wpn-Atmiss": [34.5, 13.0, 0.5, "ANTI TANK", 3],
    "Cyb-Wpn-Grenade": [6.5, 12.0, 0.5, "ARTILLERY ROUND", 1],
    "Cyb-Wpn-Laser": [36.0, 12.0, 0.0, "ANTI PERSONNEL", 3],
    "Cyb-Wpn-Rail1": [25.0, 12.0, 0.0, "ALL ROUNDER", 1],
    "Cyb-Wpn-Thermite": [12.67, 3.5, 0.5, "FLAMER", 1],
    "CyborgCannon": [8.0, 5.92, 0.0, "ALL ROUNDER", 1],
    "CyborgChaingun": [12.5, 6.0, 0.0, "ANTI PERSONNEL", 3],
    "CyborgFlamer01": [7.33, 3.0, 0.5, "FLAMER", 1],
    "CyborgRocket": [5.5, 7.5, 0.5, "ANTI TANK", 3],
    "CyborgRotMG": [22.5, 7.0, 0.0, "ANTI PERSONNEL", 3],
    "EMP-Cannon": [3.23, 12.0, 0.0, "ALL ROUNDER", 1],
    "Flame1Mk1": [9.1, 3.0, 0.5, "FLAMER", 1],
    "Flame2": [12.5, 5.0, 0.5, "FLAMER", 1],
    "HeavyLaser": [50.67, 16.0, 0.0, "ANTI PERSONNEL", 1],
    "HeavyLaser-VTOL": [720.0, 18.0, 0.0, "ANTI PERSONNEL", 1],
    "ParticleGun": [38.67, 16.0, 0.0, "ALL ROUNDER", 1],
    "ParticleGun-VTOL": [550.0, 18.0, 0.0, "ALL ROUNDER", 1],
    "Howitzer-Incendiary": [7.5, 40.0, 1.0, "ARTILLERY ROUND", 1],
    "Howitzer03-Rot": [18.0, 55.0, 1.0, "ARTILLERY ROUND", 1],
    "Howitzer105Mk1": [8.18, 55.0, 1.0, "ARTILLERY ROUND", 1],
    "Howitzer150Mk1": [6.3, 64.0, 1.0, "ARTILLERY ROUND", 1],
    "LasSat": [18.0, 180.0, 0.0, "ALL ROUNDER", 1],
    "Laser2PULSE-VTOL": [426.67, 16.0, 0.0, "ANTI PERSONNEL", 3],
    "Laser2PULSEMk1": [33.0, 14.0, 0.0, "ANTI PERSONNEL", 3],
    "Laser3BEAM-VTOL": [353.1, 14.0, 0.0, "ANTI PERSONNEL", 3],
    "Laser3BEAMMk1": [40.0, 13.0, 0.0, "ANTI PERSONNEL", 3],
    "Laser4-PlasmaCannon": [18.33, 10.0, 0.0, "ALL ROUNDER", 1],
    "MG1-Pillbox": [13.0, 6.0, 0.0, "ANTI PERSONNEL", 1],
    "MG1-VTOL": [18.75, 6.0, 0.0, "ANTI PERSONNEL", 3],
    "MG1Mk1": [13.0, 6.0, 0.0, "ANTI PERSONNEL", 3],
    "MG2-Pillbox": [15.17, 6.5, 0.0, "ANTI PERSONNEL", 1],
    "MG2-VTOL": [21.87, 6.5, 0.0, "ANTI PERSONNEL", 3],
    "MG2Mk1": [15.17, 6.5, 0.0, "ANTI PERSONNEL", 3],
    "MG3-Pillbox": [15.79, 7.5, 0.0, "ANTI PERSONNEL", 1],
    "MG3-VTOL": [45.9, 9.0, 0.0, "ANTI PERSONNEL", 3],
    "MG3Mk1": [15.79, 7.5, 0.0, "ANTI PERSONNEL", 3],
    "MG4ROTARY-Pillbox": [30.87, 9.0, 0.0, "ANTI PERSONNEL", 1],
    "MG4ROTARY-VTOL": [79.33, 11.0, 0.0, "ANTI PERSONNEL", 3],
    "MG4ROTARYMk1": [30.87, 9.0, 0.0, "ANTI PERSONNEL", 3],
    "MG5TWINROTARY": [45.5, 9.0, 0.0, "ANTI PERSONNEL", 3],
    "MassDriver": [113.33, 16.0, 0.0, "ALL ROUNDER", 1],
    "Missile-A-T": [45.88, 14.0, 2.0, "ANTI TANK", 1],
    "Missile-HvyArt": [19.2, 120.0, 4.0, "ARTILLERY ROUND", 1],
    "Missile-HvySAM": [300.0, 20.02, 4.0, "ANTI TANK", 2],
    "Missile-LtSAM": [192.86, 20.02, 1.0, "ANTI TANK", 2],
    "Missile-MdArt": [32.2, 15.0, 2.0, "ARTILLERY ROUND", 1],
    "MissileSuper": [166.96, 24.0, 1.0, "ANTI TANK", 3],
    "Mortar-Incendiary": [6.0, 18.0, 1.0, "ARTILLERY ROUND", 1],
    "Mortar1Mk1": [4.5, 18.0, 1.0, "ARTILLERY ROUND", 1],
    "Mortar2Mk1": [6.0, 18.0, 1.0, "ARTILLERY ROUND", 1],
    "Mortar3ROTARYMk1": [15.0, 18.0, 1.0, "ARTILLERY ROUND", 1],
    "MortarEMP": [2.0, 18.0, 1.0, "ARTILLERY ROUND", 1],
    "PlasmaHeavy": [1.0, 78.0, 0.5, "ALL ROUNDER", 1],
    "PlasmiteFlamer": [25.99, 5.0, 0.5, "FLAMER", 1],
    "QuadMg1AAGun": [75.83, 14.0, 0.0, "ANTI TANK", 2],
    "QuadRotAAGun": [168.75, 16.0, 0.0, "ANTI TANK", 2],
    "RailGun1-VTOL": [1020.0, 13.0, 0.0, "ALL ROUNDER", 1],
    "RailGun1Mk1": [33.75, 11.0, 0.0, "ALL ROUNDER", 1],
    "RailGun2-VTOL": [935.0, 14.0, 0.0, "ALL ROUNDER", 1],
    "RailGun2Mk1": [33.0, 12.0, 0.0, "ALL ROUNDER", 1],
    "RailGun3Mk1": [37.5, 14.0, 0.0, "ALL ROUNDER", 1],
    "Rocket-BB": [14.22, 10.0, 1.0, "BUNKER BUSTER", 1],
    "Rocket-HvyA-T": [8.95, 10.0, 1.0, "ANTI TANK", 1],
    "Rocket-IDF": [3.56, 86.0, 5.0, "ARTILLERY ROUND", 1],
    "Rocket-LtA-T": [5.87, 9.0, 1.0, "ANTI TANK", 1],
    "Rocket-MRL": [6.54, 9.0, 1.0, "ARTILLERY ROUND", 1],
    "Rocket-MRL-Hvy": [8.04, 10.0, 1.0, "ARTILLERY ROUND", 1],
    "Rocket-Pod": [9.9, 8.5, 1.0, "ANTI TANK", 3],
    "Rocket-Sunburst": [36.47, 12.0, 1.0, "ANTI TANK", 2],
    "Rocket-VTOL-BB": [26.67, 14.0, 1.0, "BUNKER BUSTER", 1],
    "Rocket-VTOL-HvyA-T": [16.4, 12.0, 1.0, "ANTI TANK", 1],
    "Rocket-VTOL-LtA-T": [15.0, 11.0, 1.0, "ANTI TANK", 1],
    "Rocket-VTOL-Pod": [242.0, 10.0, 1.0, "ANTI TANK", 1],
    "Rocket-VTOL-Sunburst": [108.0, 16.0, 1.0, "ANTI TANK", 2],
    "RocketSuper": [73.04, 16.0, 1.0, "ANTI TANK", 1],
    "SpyTurret01": [20.0, 14.0, 0.0, "ANTI PERSONNEL", 1],
    "bTrikeMG": [14.3, 7.5, 0.0, "ANTI PERSONNEL", 1],
    "ScavNEXUSlink": [10.0, 6.0, 0.0, "FLAMER", 1],
    "bbaawep": [21.86, 7.5, 0.0, "ANTI PERSONNEL", 3],
    "MG1-VTOL-SCAVS": [22.61, 6.0, 0.0, "ANTI PERSONNEL", 3],
    "Rocket-VTOL-Pod-SCAVS": [41.4, 8.0, 1.0, "ANTI TANK", 3]
};

function trOwnAntiAir(u) {
    return (u.weapons || []).some(w=>{
        const row=TR_TACTICAL_WEAPONS[w.id || w.name];
        return row && (row[4]&2)!==0;
    });
}
function trCanHit(u,c) {
    const mask=trFlying(c) && c.flying!==false?2:1;
    return (u.weapons || []).some(w=>{
        const row=TR_TACTICAL_WEAPONS[w.id || w.name];
        return row && (row[4]&mask)!==0 && (trOwnRole(u)!=="vtol" || w.armed!==0);
    });
}

function trWeaponEffect(effect, target) {
    // Unknown vehicle propulsion and building strength use conservative class estimates.
    const factors={
        "ANTI PERSONNEL":[1.50,0.40,1.10,0.50], "ANTI TANK":[0.30,1.20,0.90,0.40],
        "ALL ROUNDER":[0.65,1.05,1.20,0.85], "ARTILLERY ROUND":[1.30,0.30,1.10,0.60],
        "BUNKER BUSTER":[0.30,0.50,0.20,2.50], "FLAMER":[1.30,0.90,1.30,0.75]
    };
    const f=factors[effect];
    if (!f) return 1;
    if (target.kind==="structure") return f[3];
    if (target.role==="cyborg") return f[0];
    if (target.prop==="tracked") return f[1];
    if (trIsHover(target)) return f[2];
    return 0.85;
}

function trFireWindow(unit, target) {
    const distance=trDistance(unit,target), mask=trFlying(target) && target.flying!==false?2:1;
    let impact=0;
    for (const w of unit.weapons || []) {
        const row=TR_TACTICAL_WEAPONS[w.id || w.name];
        if (!row || !(row[4]&mask) || (trOwnRole(unit)==="vtol" && w.armed===0)) continue;
        const speed=trOwnRole(unit)==="vtol"?4:1.6;
        const travel=Math.max(0,distance-row[1],row[2]-distance)/speed;
        impact+=row[0]*trWeaponEffect(row[3],target)*0.75*Math.max(0,6-travel);
    }
    return impact;
}

function trForceRatio(view, group, target, support) {
    const center=trCenter(group);
    let opposition=0;
    const rates={combat:14,cyborg:10,heavy:25,hover:15,vtol:22,indirect:18,defense:19,aa:17};
    for (const c of view.contacts) {
        if (!rates[c.role] || (c.role==="aa" && !group.some(d=>trOwnRole(d)==="vtol"))) continue;
        // A gun which cannot move does not threaten a group outside its plausible reach.
        const reach=c.role==="indirect"?18:8;
        const distance=Math.min(trDistance(c,center),trDistance(c,target));
        if (c.kind==="structure" && distance>reach) continue;
        const eta=Math.max(0,distance-reach)/(trFlying(c)?4:1.6);
        opposition+=rates[c.role]*Math.max(0,6-eta);
    }
    const friendly=group.concat(support || []);
    return friendly.reduce((sum,u)=>sum+trFireWindow(u,target),0)/Math.max(1,opposition);
}

function trLocalStep(view,key,group,goal) {
    if (group.every(u=>trOwnRole(u)==="vtol")) return goal;
    const m=trTacticalMemory, hover=group.every(trIsHover), start=trCenter(group);
    // A one-tile detour from a squad centroid need not be reachable by its
    // individual members. Leave longer journeys to native movement, which
    // follows the paid location command without returning a path to the AI.
    const distance=trDistance(start,goal);
    if ((distance>12 && goal===m.advance) || trLineDistance(start,goal,false,hover)!==Infinity) return goal;
    const saved=m.routes[key];
    if (saved && saved.goal===trTileKey(goal) && view.now<saved.expires && trDistance(start,saved.step)>2) return saved.step;
    // Bounded local A*: unknown terrain is an exploration cost, confirmed barriers are impassable.
    const origin={x:Math.round(start.x),y:Math.round(start.y)}, open=[{p:origin,cost:0,rank:0,first:null}], costs={};
    costs[trTileKey(origin)]=0;
    let best=null, nearest=Infinity;
    while (open.length && trTacticalPathBudget>0) {
        trTacticalPathBudget--;
        open.sort((a,b)=>a.rank-b.rank || a.p.y-b.p.y || a.p.x-b.p.x);
        const n=open.shift();
        if (n.cost>costs[trTileKey(n.p)]) continue;
        const remaining=trDistance(n.p,goal);
        if (n.first && remaining<nearest) {nearest=remaining;best=n.p;}
        if (n.first && (remaining<2 || Number.isFinite(trLineDistance(n.p,goal,false,hover)))) {best=n.p;break;}
        for (const delta of [[1,0],[-1,0],[0,1],[0,-1]]) {
            const p={x:n.p.x+delta[0],y:n.p.y+delta[1]};
            if (p.x<1 || p.y<1 || p.x>=view.width-1 || p.y>=view.height-1) continue;
            const terrain=trTerrainClass(p.x,p.y);
            if (terrain==="cliff" || (!hover && terrain==="water")) continue;
            const cost=n.cost+(terrain==="unknown"?1.5:1);
            const cell=trTileKey(p);
            if (costs[cell]!==undefined && cost>=costs[cell]) continue;
            costs[cell]=cost;
            open.push({p:p,cost:cost,rank:cost+trDistance(p,goal),first:n.first || p});
        }
    }
    if (!best || (distance>5 && trDistance(start,best)<=2)) return goal;
    m.routes[key]={goal:trTileKey(goal),step:best,expires:view.now+4000};
    return best;
}
var trTacticalPathBudget=0;

function trWithdraw(view, d, repairs) {
    const m=trTacticalMemory, h=Number.isFinite(d.health)?d.health:100, role=trOwnRole(d);
    // Cancel trips already in motion when another builder is lost nearby.
    // Use a paid order towards a reachable friendly refuge outside that area.
    if (role==="truck" && view.risks && view.truckLosses.some(p=>
            view.now-p.time<12000 && trDistance(p,d)<=9)) {
        const refuges=[view.home].concat(view.structs.filter(s=>trBorn(s) &&
            ["factory","repair","lab","hq"].includes(trStructureRole(s))));
        const safe=trSafeWaypoint(view,d,refuges.filter(p=>trDistance(d,p)>3 &&
            trRouteRisk(view,d,p)<0.5 && trRouteRisk(view,p,p)<0.5));
        if (safe) {
            if (!m.hurt[d.id]) m.hurt[d.id]={since:view.now};
            m.hurt[d.id].ground=true;
            delete m.hurt[d.id].stable;
            if (trTacticalIntent(view,"unit/"+d.id,"move",[d],safe,null,1,10000))
                dump("TRRISK "+JSON.stringify({t:view.now,event:"escape",id:d.id}));
            return true;
        }
    }
    const recent=trOpponentMemory.hits.filter(hit=>hit.own===d.id && view.now-hit.time<=3500);
    const quickLoss=recent.reduce((a,v)=>a+v.loss,0);
    const threat=trDangerNear(view,d,11), retreat=m.hurt[d.id];
    // Continued base economy matters even if a one-truck opening receives a glancing hit.
    const threatenedTruck=role==="truck" && recent.length && (h<80 || quickLoss>=12 || threat>0);
    if (!repairs.length && !retreat && m.noRepair[d.id]!=null && h>=m.noRepair[d.id] &&
        !recent.length && threat===0) return false;
    if (!retreat && !(threatenedTruck || (role!=="truck" && (h<48 || (quickLoss>=18 && h<73))))) return false;
    if (!m.hurt[d.id]) m.hurt[d.id]={since:view.now};
    const recovering=m.hurt[d.id];
    if (h>=85 && !recent.length && !threat) {
        if (recovering.stable==null) recovering.stable=view.now;
    } else recovering.stable=null;
    if ((recovering.stable!=null && view.now-recovering.stable>=3000) ||
        (!repairs.length && view.now-recovering.since>=18000 && !recent.length && threat===0)) {
        if (!repairs.length) m.noRepair[d.id]=h;
        else delete m.noRepair[d.id];
        delete m.hurt[d.id]; return false;
    }
    if (role==="vtol") return false; // VTOL service is handled with the pad reservation.
    recovering.ground=true;
    const shop=trSafeWaypoint(view,d,repairs);
    const safe=trSafeWaypoint(view,d,[view.home].concat(repairs));
    if (shop && (!safe || trDistance(shop,safe)<2 || (trDangerNear(view,shop,9)===0 && trDistance(d,shop)<20))) {
        // A vehicle already returning for service needs no second click.
        if (m.activeStyle==="finish" && typeof DORDER_RTR!=="undefined" && d.order===DORDER_RTR) return true;
        trTacticalIntent(view,"unit/"+d.id,"repair",[d],shop,null,0.98,18000);
    } else if (safe && trDistance(d,safe)>3) {
        trTacticalIntent(view,"unit/"+d.id,"move",[d],safe,null,threatenedTruck?1:0.97,10000);
    }
    return true;
}

function trServiceAircraft(view, d, pads, reservations) {
    const weapons=d.weapons || [];
    const arm=weapons.length?Math.min.apply(null,weapons.map(w=>w.armed==null?100:w.armed)):100;
    const m=trTacticalMemory, old=m.parked[d.id];
    if (arm>=100 && (d.health==null || d.health>=85)) {delete m.parked[d.id];return false;}
    if (arm>0 && !old && d.health>=60) return false;
    const available=pads.slice().sort((a,b)=>
        (trDistance(d,a)+8*(reservations[a.id] || 0)+trDangerNear(view,a,8)/16)-
        (trDistance(d,b)+8*(reservations[b.id] || 0)+trDangerNear(view,b,8)/16));
    const pad=available.find(p=>p.id===old) || available[0];
    if (pad) {
        m.parked[d.id]=pad.id; reservations[pad.id]=(reservations[pad.id] || 0)+1;
        trTacticalIntent(view,"unit/"+d.id,"rearm",[d],pad,pad.id,0.87,20000);
    } else if (trDistance(d,view.home)>5) {
        delete m.parked[d.id];
        trTacticalIntent(view,"unit/"+d.id,"move",[d],view.home,null,0.78,14000);
    }
    return true;
}

function trSplitStalledGroup(members) {
    // Preserve a paid subgroup whenever possible. Its next order still goes
    // through the normal selection, camera and dispatch checks.
    const ids=new Set(members.map(u=>u.id));
    const bindings=typeof trMotor==="undefined" ? [] : trMotor.groups;
    let core=[];
    for (const group of bindings) {
        if (group.length>core.length && group.every(id=>ids.has(id))) core=group;
    }
    if (core.length===members.length) return [];
    if (core.length>=2) return members.filter(u=>!core.includes(u.id));
    // Otherwise take the nearest half around the squad's first member.
    const origin=members[0];
    const sorted=members.slice().sort((a,b)=>trDistance(a,origin)-trDistance(b,origin));
    return sorted.slice(Math.ceil(sorted.length/2));
}

function trFormGroups(view, army) {
    const m=trTacticalMemory, squads=m.squads, result={};
    const finishing=m.activeStyle==="finish";
    if (!m.splitUntil) m.splitUntil={};
    for (const key of Object.keys(squads)) {
        const ids=squads[key], members=army.filter(u=>ids.includes(u.id)), old=m.orders["tac/"+key];
        if (!members.length) {delete squads[key];delete m.splitUntil[key];continue;}
        if (old && old.attempts>=2 && view.now-old.time<20000 && members.length>=4 && !(m.splitUntil[key]>view.now)) {
            const wing=trSplitStalledGroup(members);
            old.attempts=0;
            if (wing.length) {
                const next="group"+(++m.nextGroup);
                result[next]=wing;
                squads[next]=wing.map(u=>u.id);
                m.splitUntil[key]=m.splitUntil[next]=view.now+30000;
                result[key]=members.filter(u=>!wing.includes(u));
            }
        }
        if (!result[key]) result[key]=members;
        squads[key]=result[key].map(u=>u.id);
    }
    for (const u of army) {
        if (Object.values(result).some(g=>g.some(m=>m.id===u.id))) continue;
        let best=null, bestDist=Infinity;
        for (const key of Object.keys(result)) {
            const g=result[key];
            if (m.splitUntil[key]>view.now || g.length>=8 || trFlying({role:trOwnRole(g[0])})!==trFlying({role:trOwnRole(u)}) || trIsHover(g[0])!==trIsHover(u)) continue;
            // Avoid repeatedly rebinding established squads to distant arrivals.
            if (finishing && (g.length>=5 || trDistance(u,trCenter(g))>9)) continue;
            const distance=trApproachDistance(u,trCenter(g),trOwnRole(u)==="vtol",trIsHover(u));
            if (distance<bestDist && distance<25) {best=key;bestDist=distance;}
        }
        if (best===null) {best="group"+(++trTacticalMemory.nextGroup); result[best]=[];squads[best]=[];}
        result[best].push(u);squads[best].push(u.id);
    }
    return result;
}

function trSelectEnemy(view,group,committed) {
    const center=trCenter(group), flying=group.every(u=>trOwnRole(u)==="vtol"),hover=group.every(trIsHover);
    let best=null, score=-Infinity;
    for (const c of view.contacts) {
        const compatible=group.filter(u=>trCanHit(u,c));
        if (!compatible.length) continue;
        const d=trApproachDistance(center,c,flying,hover);
        if (!Number.isFinite(d)) continue;
        const base=({truck:84,derrick:100,factory:87,vtolfactory:83,generator:85,lab:78,repair:60,pad:60,indirect:78,sensor:66,defense:55,combat:60,cyborg:57,heavy:68})[c.role] || 48;
        const nearHome=Math.max(0,22-trDistance(c,view.home));
        const low=c.health==null?0:Math.min(14,(100-c.health)/5);
        // Avoid spending every squad's volley on a single already covered light target.
        const hitPoints=(c.role==="heavy"?480:c.kind==="structure"?420:180)*(c.health==null?1:Math.max(0.1,c.health/100));
        const overkill=Math.max(0,((committed || {})[c.id] || 0)-hitPoints)/10;
        const protection=trFixedThreat(view,c);
        const value=base+1.4*nearHome+low-d*0.95+6*compatible.length/group.length-overkill-protection*0.20;
        if (c.kind==="structure" && !trFlankStep(view,group,c)) continue;
        if (value>score) {best=c;score=value;}
    }
    return best;
}

function trCoordinate(view, groups, claims) {
    const m=trTacticalMemory, selected={}, committed={}, operations={};
    if (!m.launchAfter) m.launchAfter={};
    for (const id of Object.keys(m.launchAfter)) if (m.launchAfter[id]<=view.now) delete m.launchAfter[id];
    for (const key of Object.keys(groups)) {
        const group=groups[key], center=trCenter(group);
        const enemy=trSelectEnemy(view,group,committed);
        if (!enemy || (claims[key] && trDistance(center,enemy)>22)) continue;
        selected[key]=enemy;
        committed[enemy.id]=(committed[enemy.id] || 0)+group.reduce((sum,u)=>sum+trFireWindow(u,enemy),0);
        const d=trDistance(center,enemy);
        const speed=group.every(u=>trOwnRole(u)==="vtol")?4:1.6;
        const eta=Math.max(0,d-6)/speed+0.2*group.length;
        const ready=group.filter(u=>trDistance(u,center)<=9).length/group.length;
        (operations[enemy.id] || (operations[enemy.id]=[])).push({key:key,eta:eta,ready:ready});
    }
    const wait={};
    for (const id of Object.keys(operations)) {
        const op=operations[id];
        if (op.length<2 || op.some(g=>g.ready<0.75)) continue;
        const signature=id+"/"+op.map(g=>g.key).join(",");
        let plan=m.rendezvous[signature];
        if (!plan) {
            const slowest=Math.max.apply(null,op.map(g=>g.eta));
            const starts={};
            for (const g of op) starts[g.key]=view.now+Math.min(5000,Math.max(0,slowest-g.eta)*1000);
            plan={starts:starts,seen:view.now};m.rendezvous[signature]=plan;
        }
        plan.seen=view.now;
        for (const g of op) if (plan.starts[g.key]>view.now && trDistance(trCenter(groups[g.key]),selected[g.key])>9) {
            for (const u of groups[g.key]) m.launchAfter[u.id]=Math.max(m.launchAfter[u.id] || 0,plan.starts[g.key]);
        }
    }
    for (const key of Object.keys(groups)) if (groups[key].some(u=>m.launchAfter[u.id]>view.now)) wait[key]=true;
    for (const k of Object.keys(m.rendezvous)) if (view.now-m.rendezvous[k].seen>7000) delete m.rendezvous[k];
    return {selected:selected,wait:wait};
}

function trTrimSquadState(groups) {
    const m=trTacticalMemory;
    for (const table of [m.battles,m.routes,m.patrol,m.scoutPause,m.probes])
        for (const k of Object.keys(table))
            if (!groups[k]) delete table[k];
}

// In a well supplied late game, follow one destination while the main body
// makes progress. Only optical contacts can become object orders. Radar,
// remembered infrastructure and geometric guesses supply locations only.
function trFinishAdvance(view,groups,held) {
    const m=trTacticalMemory, now=view.now;
    const units=Object.keys(groups).filter(k=>!held.has(k)).flatMap(k=>groups[k])
        .filter(d=>trOwnRole(d)==="combat" && d.health>=55 && d.canHitGround!==false);
    if (units.length<5) return null;
    if (!m.inspected) m.inspected={};
    for (const k of Object.keys(m.inspected)) if (m.inspected[k]<=now) delete m.inspected[k];
    const old=m.advance;
    if (old) {
        // A lone scout passing through must not retire the destination.
        const distances=units.map(d=>trDistance(d,old)).sort((a,b)=>a-b);
        const distance=distances[Math.min(5,Math.floor(units.length/3))];
        if (distance<old.best-1) {old.best=distance;old.progress=now;}
        if (distance<=7 && !old.reached) old.reached=now;
        if (old.reached ? now-old.reached<16000 : now-old.progress<28000 && now-old.start<125000) return old;
        m.inspected[trTileKey(old)]=now+(old.reached?90000:45000);
        dump("TRFINISH "+JSON.stringify({t:now,event:old.reached?"reached":"stalled",x:old.x,y:old.y}));
        delete m.advance;
        m.policyEpoch++;
    }
    const center=trCenter(units), radar=view.blips || [];
    let best=null, score=-Infinity;
    function consider(p,kind,value) {
        if (m.inspected[trTileKey(p)] || trDistance(p,view.home)<14 || trDistance(center,p)<4) return;
        const terrain=trTerrainClass(p.x,p.y);
        if (terrain==="cliff" || terrain==="water") return;
        const merit=value-trDistance(center,p)*0.45;
        if (merit>score) {score=merit;best={x:p.x,y:p.y,source:kind};}
    }
    for (const p of Object.values(m.observedSites)) {
        if (["factory","cyborgfactory","vtolfactory","hq"].includes(p.role))
            consider(p,"observed",160-(now-p.last)/3000);
    }
    for (const p of radar) {
        let neighbors=0;
        for (const q of radar) if (trDistance(p,q)<=12 && ++neighbors===6) break;
        consider(p,"radar",45+neighbors*10);
    }
    for (const p of trStartHypotheses(view)) consider(p,"hypothesis",64);
    if (!best) for (const p of trScoutPoints(view)) consider(p,"survey",0);
    if (!best) return null;
    m.advance=Object.assign(best,{start:now,progress:now,best:trDistance(center,best)+1});
    dump("TRFINISH "+JSON.stringify({t:now,event:"objective",x:best.x,y:best.y,source:best.source}));
    return m.advance;
}

// A ground force can share an approach even while the camera is elsewhere.
// Use anonymous map cells and our own exploration history only.
function trGroundAdvance(view,groups) {
    const m=trTacticalMemory;
    const units=Object.values(groups).flat().filter(d=>trOwnRole(d)==="combat" && d.canHitGround!==false && d.health>=55);
    if (units.length<6 || view.now<165000) {delete m.advance;return null;}
    if (!m.passed) m.passed={};
    const old=m.advance;
    if (old) {
        const near=units.filter(u=>trDistance(u,old)<=8).length;
        if (near>=3 && !old.reached) old.reached=view.now;
        if (view.now<old.until && (!old.reached || view.now-old.reached<8000)) return old;
        m.passed[trTileKey(old)]=view.now;
        delete m.advance;
    }
    const center=trCenter(units);
    for (const key of Object.keys(m.passed)) if (view.now-m.passed[key]>=90000) delete m.passed[key];
    const points=(view.blips || []).filter(p=>trDistance(p,view.home)>14);
    const goals=points.concat(trStartHypotheses(view));
    let best=null, cheapest=Infinity;
    for (const p of goals) {
        if (m.passed[trTileKey(p)]>view.now-90000 || trDistance(center,p)<6) continue;
        const terrain=trTerrainClass(p.x,p.y);
        if (terrain==="cliff" || terrain==="water") continue;
        // The size of an anonymous cluster influences only the destination.
        let nearby=0;
        for (const q of points) if (trDistance(q,p)<=12 && ++nearby===4) break;
        const score=trDistance(center,p)*0.84+trDistance(view.home,p)*0.1-7*nearby;
        if (score<cheapest) {best=p;cheapest=score;}
    }
    if (!best) return null;
    m.advance={x:best.x,y:best.y,until:view.now+42000};
    return m.advance;
}

// Reserve at most one available ground squad. These are location requests,
// never target tickets. An economic job proceeds independently of our arrival.
function trRegionalStyle(strategy) {
    if (typeof TR_STYLE==="undefined" || TR_FIXED) return "explorer";
    const style=(strategy && strategy.style) || TR_STYLE;
    return style==="controller" || style==="disruptor" ? style : "explorer";
}

function trRegionClaim(view,groups,held,claims,strategy) {
    const style=trRegionalStyle(strategy);
    if (style==="explorer" || view.now<120000) return;
    const m=trTacticalMemory, now=view.now, disrupt=style==="disruptor";
    const reserved=new Set((view.offers || []).filter(o=>o.onTime && o.immediate &&
        o.deadline>=now && o.deadline<=now+20000).map(o=>o.immediate.actor));
    const available=Object.keys(groups).filter(k=>!held.has(k) && groups[k].length>=2 &&
        groups[k].every(u=>trOwnRole(u)==="combat" && u.health>=60 && u.canHitGround!==false &&
            !reserved.has(u.id) && !(m.launchAfter[u.id]>now)));
    if (strategy && strategy.consolidate) {
        // Existing local responses take precedence. Keep one spare squad close
        // to the production area until the danger has subsided.
        const distance=k=>trDistance(trCenter(groups[k]),view.home);
        const key=available.sort((a,b)=>distance(a)-distance(b))[0];
        if (key) {held.add(key);claims[key]=view.home;}
        return;
    }
    if (!m.regionVisits) m.regionVisits={};
    const old=m.region;
    if (old) {
        if (available.includes(old.key)) {
            const group=groups[old.key], nearest=trNearest(group,old), d=trDistance(nearest,old);
            if (d<old.best-1) {old.progress=now;old.best=d;}
            if (d<=5 && !old.arrived) old.arrived=now;
            if (now<old.until && (old.arrived ? now-old.arrived<8000 : now-old.progress<14000) &&
                    trFlankStep(view,group,old)) {
                claims[old.key]=old;held.add(old.key);return;
            }
        }
        m.regionVisits[trTileKey(old)]=now+45000;
        delete m.region;
    }
    if (!available.length || m.regionNext>now) return;
    m.regionNext=now+3000;
    for (const k of Object.keys(m.regionVisits)) if (m.regionVisits[k]<=now) delete m.regionVisits[k];
    const goals=[];
    for (const r of trRegions(view)) {
        const p=disrupt ? r.contested : r.free || r.owned;
        if (!p || trDistance(view.home,p)<13) continue;
        const value=disrupt ? 110 : (r.free?45:28)+Math.min(16,trDistance(view.home,p)*0.45);
        goals.push({p:p,value:value+Math.min(3,r.oil)*4-(r.danger>0?14:0)});
    }
    // Sample the approaches to possible starts until an actual economic
    // objective is known. A hypothesis grants no information about ownership.
    if (disrupt) for (const h of trStartHypotheses(view)) {
        const p={x:Math.round(view.home.x*0.3+h.x*0.7),y:Math.round(view.home.y*0.3+h.y*0.7)};
        goals.push({p:p,value:65});
    }
    let best=null, score=0;
    for (const key of available) {
        const group=groups[key], center=trCenter(group);
        for (const {p,value} of goals) {
            if (m.regionVisits[trTileKey(p)]>now || trDistance(center,p)<5) continue;
            const travel=trApproachDistance(center,p,false,group.every(trIsHover))/1.6;
            if (travel>60 || value-travel<=score || !trFlankStep(view,group,p)) continue;
            score=value-travel;
            best={x:p.x,y:p.y,key:key,best:trDistance(trNearest(group,p),p),progress:now,
                until:now+Math.ceil((travel+20)*1000)};
        }
    }
    if (!best) return;
    m.region=best;held.add(best.key);claims[best.key]=best;
    dump("TRREGION "+JSON.stringify({t:now,style:style,key:best.key,x:best.x,y:best.y}));
}

// When a large army has little opposition in its own area, let a few
// independent vehicles survey widely spaced cells. A visit records only
// friendly travel. It never certifies that a tile is empty.
function trWideSearch(view,army) {
    const m=trTacticalMemory, now=view.now, alarms=view.alarms || [];
    if (!m.sweep && (army.length<28 || now<600000)) return army;
    const state=m.sweep || (m.sweep={trips:{},seen:{},skip:{},next:0,sample:0});
    const booked=state.trips, count=army.length;
    const danger=alarms.some(p=>now-p.time<=12000 && trDistance(p,view.home)<22);
    const quiet=!alarms.some(p=>now-p.time<=9000);
    const active=!danger && count>=28 && (count>=48 || now>=840000 && quiet);
    if (!active && (danger || count<22)) {
        state.trips={};
        return army;
    }
    const units={};
    for (const d of army) units[d.id]=d;
    const cols=Math.max(2,Math.ceil(view.width/11)), rows=Math.max(2,Math.ceil(view.height/11));
    function center(c,r) {
        return {x:Math.floor((c+0.5)*view.width/cols),y:Math.floor((r+0.5)*view.height/rows)};
    }
    if (now>=state.sample) {
        state.sample=now+3500;
        for (const d of army) {
            const p=center(Math.floor(d.x*cols/view.width),Math.floor(d.y*rows/view.height));
            if (trDistance(d,p)<6) state.seen[trTileKey(p)]=now;
        }
    }
    for (const id of Object.keys(booked)) {
        const d=units[id], trip=booked[id], key="tac/groupSweep/"+id;
        if (!d) { delete booked[id];continue; }
        if (m.pending[key]) continue;
        const result=m.orders[key];
        if (result && result.time>=trip.start && result.attempts) {
            delete booked[id];state.skip[id]=now+8000;continue;
        }
        const distance=trDistance(d,trip);
        if (distance<trip.best-1) { trip.best=distance;trip.moved=now; }
        if (distance<=4 || now-trip.moved>21000 || now-trip.start>105000) {
            if (distance<=4) state.seen[trTileKey(trip)]=now;
            else state.skip[trTileKey(trip)]=now+80000;
            delete booked[id];
        }
    }
    const busy=Object.values(booked);
    const budget=Math.min(19,Math.floor(count*(quiet?0.27:0.14)));
    if (active && now>=state.next && busy.length<budget) {
        state.next=now+1400;
        const reserved=new Set();
        for (const key of Object.keys(m.pending)) for (const id of m.pending[key].actors) reserved.add(id);
        const candidates=army.filter(d=>!booked[d.id] && !reserved.has(d.id) && d.health>=70 &&
            !(m.launchAfter[d.id]>now || state.skip[d.id]>now) &&
            !alarms.some(a=>a.id===d.id && now-a.time<5000));
        candidates.sort((a,b)=>Number(a.order===DORDER_SCOUT)-Number(b.order===DORDER_SCOUT) ||
            trDistance(b,view.home)-trDistance(a,view.home));
        const scout=candidates.find(d=>!view.droids.some(o=>o.id!==d.id && o.x===d.x && o.y===d.y));
        if (scout) {
            let best=null, cost=Infinity;
            for (let r=0;r<rows;++r) for (let c=0;c<cols;++c) {
                const p=center(c,r), key=trTileKey(p);
                if (state.skip[key]>now || busy.some(q=>trDistance(q,p)<13)) continue;
                const d=trDistance(scout,p);
                if (d<8 || trDistance(view.home,p)<14) continue;
                const type=trTerrainClass(p.x,p.y);
                if (type==="cliff" || type==="water" && !trIsHover(scout)) continue;
                const score=d+Math.max(0,125000-(now-(state.seen[key] || 0)))/650;
                if (score<cost) { best=p;cost=score; }
            }
            if (best && trTacticalIntent(view,"groupSweep/"+scout.id,"scout",[scout],best,null,0.77,9000))
                booked[scout.id]={x:best.x,y:best.y,start:now,moved:now,best:trDistance(scout,best)};
        }
    }
    return army.filter(u=>!booked[u.id]);
}

// A scout wave is a location order. Hand units near an identified
// target to the squad planner, which can coordinate distinct movement
// speeds and only attack a currently valid optical ticket. Keep the
// formation for a few seconds if the camera turns away.
function trWaveAssignments(view) {
    const m=trTacticalMemory, now=view.now;
    const until=m.focusUntil || (m.focusUntil={});
    const present=new Set(view.droids.map(u=>u.id));
    for (const id of Object.keys(until)) {
        if (until[id]<=now || !present.has(Number(id))) delete until[id];
    }
    for (const u of view.droids) {
        if (trOwnRole(u)!=="combat") continue;
        if (view.contacts.some(c=>trDistance(c,u)<=24 && c.role!=="vtol")) until[u.id]=now+8000;
    }
    return until;
}

// The motor cannot click through a stack. Give everyone on a shared
// tile the same order, or leave it alone. For distinct tiles the motor
// can still use a drag, individual paid selections or a control group.
function trWaveGroup(view,available,goal) {
    const cells=new Map(), ready=new Set(available.map(u=>u.id));
    for (const u of view.droids) {
        const key=trTileKey(u);
        if (!cells.has(key)) cells.set(key,[]);
        cells.get(key).push(u);
    }
    const candidates=available.filter(u=>{
        const occupants=cells.get(trTileKey(u));
        return occupants && occupants.every(q=>ready.has(q.id));
    });
    const leader=trNearest(candidates,goal);
    if (!leader) return [];
    const peers=cells.get(trTileKey(leader));
    if (peers.length>1) return peers;
    return candidates.filter(u=>Math.abs(leader.x-u.x)<=4 && Math.abs(leader.y-u.y)<=3 &&
        cells.get(trTileKey(u)).length===1).slice(0,7);
}

// A failed route can return the group to guard even after a successful
// click. Before repeating that same far-away destination, try an inland
// waypoint. No failed movement is treated as a sighting or a terrain fact.
function trWaveInland(view,command,units,goal) {
    if (goal.relief || units.length<2 || !units.every(u=>{
        const prior=command.sent[u.id];
        return prior && !prior.relief && view.now-prior.time>=4700 &&
            trDistance(prior,goal)<4 && trDistance(u,goal)>18 && u.order!==DORDER_SCOUT &&
            !(view.alarms || []).some(a=>view.now-a.time<6000 && trDistance(a,u)<10) &&
            !(view.blips || []).some(b=>trDistance(b,u)<12);
    })) return null;
    const center=trCenter(units);
    const middle={x:(view.width-1)/2,y:(view.height-1)/2};
    const target={x:Math.round(1.13*middle.x-0.13*view.home.x),
        y:Math.round(1.13*middle.y-0.13*view.home.y)};
    if (trDistance(target,center)<10 || trDistance(target,goal)<12) return null;
    const kind=trTerrainClass(target.x,target.y);
    return kind==="water" || kind==="cliff" ? null : target;
}

// Allocate new/recovered ground vehicles to a common attack-move. Let the
// engine fight on the way instead of resetting every moving formation.
// Only a fresh alarm in our own base can recall a marching wave.
function trWave(view, army) {
    if (!army.length) return;
    const m=trTacticalMemory, now=view.now, home=view.home;
    const marks=view.blips || [], alarms=(view.alarms || []).filter(a=>now-a.time<6000);
    const command=m.wave || (m.wave={visits:{}, sent:{}, staging:now});
    if (!command.retry) command.retry={};
    const owned=new Set(army.map(u=>u.id));
    for (const record of [command.sent,command.retry])
        for (const id of Object.keys(record)) if (!owned.has(Number(id))) delete record[id];
    for (const id of Object.keys(command.visits)) if (now>command.visits[id]) delete command.visits[id];

    const attack=alarms.filter(a=>trDistance(home,a)<16).sort((a,b)=>b.time-a.time)[0];
    const current=command.goal;
    if (current) {
        const d=army.map(u=>trDistance(u,current)).sort((a,b)=>a-b);
        const progress=d[Math.min(2,d.length-1)];
        if (progress<current.best-1) { current.best=progress; current.moved=now; }
        if (current.best<6 && !current.arrived) current.arrived=now;
        if ((current.arrived && now-current.arrived>=6000) || now-current.moved>27000 ||
                now-current.started>85000 || (current.relief && !attack && now-current.started>=13000)) {
            command.visits[trTileKey(current)]=now+50000;
            delete command.goal;
        }
    }
    const relief=!!attack;
    if (!command.goal || relief && !command.goal.relief || now>=command.goal.review) {
        const center=trCenter(army);
        let point=null,score=-Infinity;
        function consider(p,v) {
            if (!p || command.visits[trTileKey(p)] || trDistance(home,p)<8) return;
            const kind=trTerrainClass(p.x,p.y);
            if (kind==="cliff" || kind==="water") return;
            const value=v-0.42*trDistance(p,center)+(current && trDistance(p,current)<10 ? 18 : 0);
            if (value>score) {score=value;point=p;}
        }
        // A public board rotation or reflection only suggests a place to
        // investigate. The order never names an enemy object.
        for (const p of trStartHypotheses(view)) consider(p,50);
        if (!point) for (const p of trScoutPoints(view)) if (trDistance(p,home)>24) consider(p,10);
        for (const p of alarms) consider(p,78);
        for (const p of marks) {
            let count=0;
            for (const q of marks) if (trDistance(p,q)<12 && ++count===5) break;
            consider(p,86+9*count);
        }
        for (const p of Object.values(m.observedSites)) if (["hq","factory","lab","cyborgfactory"].includes(p.role))
            consider(p,170-(now-p.last)/2000);
        if (attack) point=attack;
        if (point) {
            if (command.goal && current.relief===relief && trDistance(point,current)<8) current.review=now+12000;
            else command.goal={x:point.x,y:point.y,relief:relief,started:now,review:now+12000,moved:now,best:view.width+view.height};
        }
    }
    const goal=command.goal;
    if (!goal) return;
    const engaged=army.some(u=>trDistance(home,u)>23);
    if (!goal.relief && !engaged && !marks.some(p=>trDistance(p,home)<22) &&
            army.length<5 && now-command.staging<65000) return;
    const waiting=new Set();
    for (const k of Object.keys(m.pending)) if (k.startsWith("tac/groupWave/"))
        for (const id of m.pending[k].actors) waiting.add(id);
    const available=army.filter(u=>{
        if (waiting.has(u.id) || command.retry[u.id]>now || m.launchAfter[u.id]>now ||
                trDistance(u,goal)<4) return false;
        const last=command.sent[u.id], age=last ? now-last.time : Infinity;
        if (!last || goal.relief && !last.relief && age>1400) return true;
        if (age<4700 || (u.order===DORDER_SCOUT && (age<27000 || trDistance(last,goal)<9))) return false;
        return !alarms.some(a=>a.id===u.id && now-a.time<3000);
    });
    const units=available.length ? trWaveGroup(view,available,goal) : [];
    if (units.length) {
        const key="groupWave/"+units[0].id;
        const route=trWaveInland(view,command,units,goal) || goal;
        if (trTacticalIntent(view,key,"scout",units,route,null,goal.relief?0.93:0.74,5500)) {
            m.pending["tac/"+key].relief=goal.relief;
        }
    }
    const witness=trNearest(army,goal);
    if (trDistance(witness,goal)<13) trTacticalLook(view,witness,0.51);
}

function trTactics(view,strategy) {
    const m=trTacticalMemory, now=view.now;
    const style=trRegionalStyle(strategy);
    if (strategy.style) {
        const mode=strategy.consolidate?"consolidate":strategy.finish?"finish":style;
        if (mode!==m.activeStyle) {
            m.activeStyle=mode;
            m.policyEpoch=(m.policyEpoch || 0)+1;
            delete m.region;
            delete m.advance;
            m.regionNext=now;
            m.probes={};
        }
    }
    m.now=now; trTacticalPathBudget=64;
    for (const k of ["ownOil","lostOil","probes","probeVisits","noRepair"]) if (!m[k]) m[k]={};
    const owned=new Set(view.droids.map(d=>String(d.id)));
    for (const dict of [m.hurt,m.parked,m.noRepair]) for (const id of Object.keys(dict)) if (!owned.has(id)) delete dict[id];
    for (const key of Object.keys(m.pending)) if (now>=m.pending[key].expires) delete m.pending[key];
    for (const key of Object.keys(m.orders)) if (now-m.orders[key].time>60000) delete m.orders[key];
    for (const c of view.contacts) if (c.kind==="structure")
        m.observedSites[trTileKey(c)]={x:c.x,y:c.y,role:c.role,last:now};
    for (const key of Object.keys(m.observedSites)) if (now-m.observedSites[key].last>180000) delete m.observedSites[key];
    const repairs=view.structs.filter(s=>trStructureRole(s)==="repair" && trBorn(s));
    const pads=view.structs.filter(s=>trStructureRole(s)==="pad" && trBorn(s));
    const army=[], sensors=[], indirect=[], mechanics=[], reservations={}, wave=[];
    const waves=strategy.style && typeof TR_STYLE!=="undefined" && TR_STYLE==="growth" && !TR_FIXED;
    const aim=waves ? trWaveAssignments(view) : {};
    for (const d of view.droids) {
        const role=trOwnRole(d);
        const joins=waves && role==="combat" && d.canHitGround!==false && !aim[d.id] &&
            !(m.launchAfter[d.id]>now);
        if ((!joins || repairs.length || m.hurt[d.id]) && trWithdraw(view,d,repairs)) continue;
        if (role==="vtol" && trServiceAircraft(view,d,pads,reservations)) continue;
        if (typeof trReconAssigned==="function" && trReconAssigned(d.id)) continue;
        if (joins) wave.push(d);
        else if (role==="sensor") sensors.push(d);
        else if (role==="mechanic") mechanics.push(d);
        else if (role==="indirect") indirect.push(d);
        else if (trFightRole(role)) army.push(d);
    }
    for (const d of mechanics) {
        const injured=trNearest(view.droids.filter(u=>u.id!==d.id && u.health<85 && trDistance(u,d)<14 && trOwnRole(u)!=="vtol"),d);
        if (injured) trTacticalIntent(view,"unit/"+d.id,"repair",[d],injured,injured.id,0.80,10000);
    }
    for (const d of indirect) {
        const sensor=trNearest(sensors.filter(s=>trDistance(d,s)<=20),d);
        if (sensor) trTacticalIntent(view,"unit/"+d.id,"support",[d],sensor,sensor.id,0.66,45000);
        else army.push(d);
    }
    if (wave.length) trWave(view,trWideSearch(view,wave));
    const groups=trFormGroups(view,army), held=new Set();
    trTrimSquadState(groups);
    const activeFronts=(strategy.fronts || []).filter(f=>f.risk>0 && f.deadline<=now+20000).sort((a,b)=>b.risk-a.risk);
    const claims={};
    trProtectOil(view,groups,held,claims);
    for (const f of activeFronts) {
        let candidate=null, best=Infinity;
        for (const k of Object.keys(groups)) {
            if (held.has(k)) continue;
            const g=groups[k], d=trDistance(trCenter(g),f);
            const underAttack=trOpponentMemory.hits.some(h=>now-h.time<=4000 && trDistance(h,f)<9);
            if (d<best && d<40 && (Object.keys(groups).length>1 || underAttack)) {candidate=k;best=d;}
        }
        if (candidate) {held.add(candidate);claims[candidate]=f;}
    }
    // Keep responders on immediate alarms. Other ground squads can commit
    // to the same location without a live ticket or a free group selection.
    const finishing=m.activeStyle==="finish";
    if (!finishing) trRegionClaim(view,groups,held,claims,strategy);
    const advance=finishing?trFinishAdvance(view,groups,held):trGroundAdvance(view,groups);
    if (advance) {
        for (const key of Object.keys(groups)) {
            const group=groups[key], current=claims[key];
            if (held.has(key) && (finishing || style!=="explorer")) continue;
            if ((current && trDistance(current,view.home)<14) || !group.every(d=>trOwnRole(d)==="combat") ||
                    !group.some(d=>d.canHitGround!==false)) continue;
            if (current && trDistance(current,trCenter(group))<13 && (view.alarms || []).some(a=>
                view.now-a.time<5000 && trDistance(current,a)<=7)) continue;
            claims[key]=advance;
        }
    }
    const operation=trCoordinate(view,groups,claims), goals={};
    const fighting={};
    for (const key of Object.keys(groups)) {
        const target=operation.selected[key];
        if (!target || operation.wait[key] || (claims[key] && trDistance(target,claims[key])>12)) continue;
        if (!fighting[target.id]) fighting[target.id]=[];
        fighting[target.id].push({key:key,group:groups[key]});
    }
    for (const key of Object.keys(groups)) {
        const group=groups[key], center=trCenter(group);
        const enemy=operation.selected[key], danger=trDangerNear(view,center,12);
        // A neighboring squad on the same live target can supply fire while we
        // engage. Scheduled reinforcements and droids on another front cannot.
        const support=enemy ? (fighting[enemy.id] || []).filter(ally=>ally.key!==key)
            .flatMap(ally=>ally.group.filter(u=>trDistance(u,center)<=10)) : [];
        const ratio=enemy ? trForceRatio(view,group,enemy,support) : 1;
        const battle=m.battles[key] || {target:null,above:0};
        if (enemy && battle.target!==enemy.id) {battle.above=0;battle.target=enemy.id;}
        battle.above=enemy && ratio>=1.30?Math.min(2,battle.above+1):0;
        m.battles[key]=battle;
        const retreat=!!enemy && ratio<0.85 && danger>0 && trDistance(center,view.home)>12;
        if (retreat) {
            const refuge=trSafeWaypoint(view,group[0],[view.home].concat(repairs));
            if (refuge) trTacticalIntent(view,key,"move",group,refuge,null,0.93,7000);
            continue;
        }
        if (operation.wait[key]) {
            const holdAt=group[0];
            trTacticalIntent(view,key,"move",group,holdAt,null,0.64,5000);
            continue;
        }
        if (enemy && (!claims[key] || trDistance(enemy,claims[key])<=12)) {
            if (danger>0 && battle.above<2 && trDistance(center,enemy)<14) continue;
            const capable=group.filter(u=>trCanHit(u,enemy));
            // Selecting a faraway squad moves the virtual camera and can revoke
            // an optical ticket. Advance to its last allowed tile in that case.
            if (capable.length && capable.every(u=>Math.abs(u.x-enemy.x)<=7 && Math.abs(u.y-enemy.y)<=6))
                trTacticalIntent(view,key,"attack",capable,enemy,enemy.id,0.79,10000);
            else {
                const safe=trFlankStep(view,group,enemy);
                const waypoint=safe && trLocalStep(view,key,group,safe);
                if (waypoint) trTacticalIntent(view,key,"scout",group,waypoint,null,0.76,8500);
            }
            goals[key]=enemy;
            continue;
        }
        let goal=claims[key], priority=goal?0.76:0.52;
        if (!goal) {
            goal=trMemoryObjective(view,group);
            if (!goal) goal=trNearest((view.blips || []).filter(p=>trDistance(center,p)>4 && trFlankStep(view,group,p)),center);
            if (!goal) goal=trProbeGoal(view,key,group);
            if (!goal) goal=trScoutGoal(view,key,group);
        }
        if (!goal) continue;
        goals[key]=goal;
        // Scout orders engage autonomously on the way, including outside optical identification.
        const safe=trFlankStep(view,group,goal);
        const step=safe && trLocalStep(view,key,group,safe);
        if (step && trDistance(center,step)>1) {
            const shared=advance && claims[key]===advance;
            const march=!finishing && shared && trDistance(center,step)>10 && !danger &&
                !trMarchAlert(view,group);
            trTacticalIntent(view,key,march?"move":"scout",group,step,null,
                finishing && shared ? 0.79 : priority,finishing && shared ? 18000 : 9000,march);
        }
        // A stopped scout supplies a stationary witness without reading any hidden target.
        if (group.length && (key===Object.keys(groups)[Math.floor(now/14000)%Object.keys(groups).length]))
            trTacticalLook(view,group[0],0.47);
    }
    for (const sensor of sensors) {
        const group=trNearest(Object.keys(groups).map(k=>Object.assign({key:k},trCenter(groups[k]))),sensor);
        if (!group || !goals[group.key]) continue;
        const goal=goals[group.key], distance=trDistance(goal,group);
        const p=distance>4?{x:group.x+(goal.x-group.x)*Math.min(1,3/distance),y:group.y+(goal.y-group.y)*Math.min(1,3/distance)}:group;
        if (trDistance(sensor,p)>4) trTacticalIntent(view,"unit/"+sensor.id,"scout",[sensor],p,null,0.59,8500);
    }
    // Early economy can scout with trucks; look at a stationary one long enough for optical proof.
    if (!army.length && !wave.length && now>=4000) {
        const witnesses=view.droids.filter(u=>trOwnRole(u)==="truck").sort((a,b)=>trDistance(b,view.home)-trDistance(a,view.home));
        if (witnesses.length) trTacticalLook(view,witnesses[0],0.46);
    }
}

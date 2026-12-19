// Only this module imports live observations. Never persist an engine object.
var trSurvey = { terrain: {}, heights: {}, oil: {}, serial: 0 };
const trLens = { tick: -1, tracks: {}, live: {}, camera: null, blocked: {}, cache: null,
    flat: {}, missing: {}, footprints: {}, capabilityTime: -1000, techs: [], templates: [], oilPoll: -1000,
    radarPoll: -1000, radar: [] };

function trCell(x, y) { return x + "," + y; }
function trInside(x, y) {
    return Number.isInteger(x) && Number.isInteger(y) && x >= 0 && y >= 0 && x < mapWidth && y < mapHeight;
}
function trKnownTile(x, y) { return Object.prototype.hasOwnProperty.call(trSurvey.terrain, trCell(x, y)); }
function trTerrainAt(x, y) { return trKnownTile(x, y) ? trSurvey.terrain[trCell(x, y)] : null; }
function trHasComponent(stat) { return typeof stat === "string" && componentAvailable(stat); }
function trHasStructure(stat) { return typeof stat === "string" && isStructureAvailable(stat, me); }
function trHasResearch(stat) { const r = getResearch(stat, me); return !!(r && r.done); }
function trDroidLimit(type) { return type === undefined ? getDroidLimit(me) : getDroidLimit(me,type); }
function trIdle(ownStruct) { return !!ownStruct && ownStruct.player === me && ownStruct.status === BUILT && structureIdle(ownStruct); }
function trTemplateCost(design, factory) {
    if (!design || !factory || factory.player !== me) return null;
    if (![design.body, design.prop, design.turret].every(trHasComponent)) return null;
    const t = makeTemplate(me, design.name || "TR", design.body, design.prop, null, design.turret);
    return t && Number.isFinite(t.cost) ? t.cost : null;
}
function trVisibleOnScreen(camera, obj) {
    return obj.x >= camera.x - 6 && obj.x < camera.x + 6 && obj.y >= camera.y - 5 && obj.y < camera.y + 5;
}
function trSetCamera(x, y) {
    trLens.camera = { x: x, y: y };
    trSurvey.camera = { x: x, y: y };
}
function trOwnStructureClass(s) {
    if (s.stattype === FACTORY) return "factory";
    if (s.stattype === CYBORG_FACTORY) return "cyborgfactory";
    if (s.stattype === VTOL_FACTORY) return "vtolfactory";
    if (s.stattype === RESOURCE_EXTRACTOR) return "derrick";
    if (s.stattype === REARM_PAD) return "pad";
    if (s.stattype === DEFENSE) return "defense";
    if (s.stattype === HQ) return "hq";
    if (s.stattype === POWER_GEN) return "generator";
    if (s.stattype === RESEARCH_LAB) return "lab";
    return "structure";
}

// Only gross silhouettes. Weapon-specific guesses and opponent upgrades stay private.
function trClassifyDroid(d) {
    if (d.droidType === DROID_CONSTRUCT) return "truck";
    if (d.isVTOL) return "vtol";
    if (d.droidType === DROID_CYBORG) return "cyborg";
    if (d.droidType === DROID_SENSOR) return "sensor";
    if (d.propulsion === "hover01") return "hover";
    if (/^Body(9REC|10MBT|11ABT|12SUP|13SUP|14SUP)$/.test(d.body)) return "heavy";
    const weapon = (d.weapons || [])[0];
    if (weapon && /^(Mortar|Howitzer)/.test(weapon.id)) return "indirect";
    return "combat";
}

function trWitnesses(droids, structs) {
    const witnesses = [];
    const occupied = {};
    function add(o, air) {
        const k = trCell(o.x,o.y) + (air ? "a" : "g");
        if (occupied[k]) return;
        occupied[k] = true;
        witnesses.push({obj:o,range:640,air:air});
    }
    for (const s of structs) {
        if (s.status !== BUILT) continue;
        // Stock HQ and regular factory carry CCSensor / DefaultSensor1Mk1.
        if (s.stattype === HQ || s.stattype === FACTORY) add(s,false);
    }
    for (const d of droids) {
        // Own regular trucks, known weapon droids and armed VTOLs carry a
        // default sensor. Exclude active ECM variants and special designs.
        if (d.droidType === DROID_CONSTRUCT || d.droidType === DROID_WEAPON ||
                (d.droidType === DROID_SENSOR && d.isSensor)) {
            add(d,!!d.isVTOL);
        }
    }
    return witnesses;
}

function trCore(dx, dy) { return (dx === 0 || dx === 1) && (dy === 0 || dy === 1); }
function trFlatPatch(x, y) {
    // Unknown ground cannot influence recognition. Even a negative inference
    // about a ridge outside the known region would disclose hidden terrain.
    if (x < 4 || y < 4 || x + 4 >= mapWidth || y + 4 >= mapHeight) return false;
    const key = trCell(x,y);
    if (Object.prototype.hasOwnProperty.call(trLens.flat,key)) return trLens.flat[key];
    const missing = trLens.missing[key];
    if (missing && trSurvey.heights[missing] === undefined) return false;
    const h = trSurvey.heights[key];
    if (h === undefined) return false;
    for (let j = y - 4; j <= y + 4; ++j) {
        for (let i = x - 4; i <= x + 4; ++i) {
            const cell = trCell(i,j);
            if (trSurvey.heights[cell] === undefined) {
                trLens.missing[key] = cell;
                return false;
            }
            const terrain = trSurvey.terrain[cell];
            if (trSurvey.heights[cell] !== h || terrain === TER_WATER || terrain === TER_CLIFFFACE) {
                trLens.flat[key]=false;
                return false;
            }
        }
    }
    trLens.flat[key]=true;
    return true;
}
function trWitnessMask(witnesses, camera) {
    const mask = {};
    for (const w of witnesses) {
        const o = w.obj;
        if (Math.abs(o.x - camera.x) > 11 || Math.abs(o.y - camera.y) > 10) continue;
        const anchor = o.id + "@" + trCell(o.x, o.y);
        const flat = !w.air && trFlatPatch(o.x, o.y);
        const shapeKey = trCell(o.x,o.y) + (w.air?"a":flat?"f":"g") + w.range;
        let shape=trLens.footprints[shapeKey];
        if (!shape) {
            shape = [];
            for (let dy = -3; dy <= 3; ++dy) {
                for (let dx = -3; dx <= 3; ++dx) {
                    const x = o.x + dx, y = o.y + dy;
                    if (!trInside(x, y) || Math.hypot(Math.abs(dx)+1,Math.abs(dy)+1)*128 >= w.range) continue;
                    if (!w.air && !trCore(dx,dy) && !(flat && dx*dx+dy*dy<16)) continue;
                    shape.push({x:x,y:y,key:trCell(x,y),terrain:!w.air || trCore(dx,dy)});
                }
            }
            trLens.footprints[shapeKey]=shape;
        }
        for (const cell of shape) {
            if (!trVisibleOnScreen(camera,cell)) continue;
            if (!mask[cell.key]) mask[cell.key]=[];
            mask[cell.key].push(anchor);
            if (cell.terrain && !trKnownTile(cell.x,cell.y)) {
                const tile=MapTiles[cell.y][cell.x];
                trSurvey.terrain[cell.key]=tile.terrainType;
                trSurvey.heights[cell.key]=tile.height;
                if (trLens.sites && trLens.sites.ground===trSurvey.terrain)
                    trLens.sites.points.push({x:cell.x,y:cell.y,key:cell.key});
            }
        }
    }
    return mask;
}

function trRadarPoints(hasRadar, now, ours) {
    if (!hasRadar) {
        trLens.radar=[];
        trLens.radarPoll=-1000;
        return [];
    }
    if (now-trLens.radarPoll<700) return trLens.radar;
    trLens.radarPoll=now;
    const area=getScrollLimits();
    const blocked=new Set(), marks=new Map();
    function radarCell(x,y) { return trCell(Math.floor(x/4),Math.floor(y/4)); }
    function mark(p) {
        if (p.x<area.x || p.x>=area.x2 || p.y<area.y || p.y>=area.y2) return;
        const k=radarCell(p.x,p.y);
        if (blocked.has(k) || marks.has(k)) return;
        marks.set(k,{x:Math.min(area.x2-1,Math.max(area.x,Math.floor(p.x/4)*4+2)),
                     y:Math.min(area.y2-1,Math.max(area.y,Math.floor(p.y/4)*4+2))});
    }
    function maskFriendly(obj) {
        // Stock structures occupy at most 3x3 tiles. Use a larger guard square
        // to cover rounding and structures painted over droids in radar.cpp.
        const r=obj.type===STRUCTURE ? 2 : 0;
        for(let y=obj.y-r;y<=obj.y+r;++y) for(let x=obj.x-r;x<=obj.x+r;++x) blocked.add(radarCell(x,y));
    }
    for (const o of ours) maskFriendly(o);
    for (let ally=0;ally<maxPlayers;++ally) {
        if (ally===me || !allianceExistsBetween(me,ally)) continue;
        // radar.cpp:571,634 presents ALL team positions in either stock
        // shared-vision mode (ai.h:94). They ONLY mask overlapping markers.
        const shared=alliancesType===ALLIANCES_TEAMS || alliancesType===ALLIANCES_UNSHARED;
        const friends=shared ? enumDroid(ally).concat(enumStruct(ally)) :
            enumArea(area.x,area.y,area.x2,area.y2,ally,true);
        for (const f of friends) if(f.type===DROID || f.type===STRUCTURE) maskFriendly(f);
    }
    // Both native radar layers accept positive visible[me], including a
    // fading contact. Only coordinates leave this loop; no roster or counts.
    for (const p of enumArea(area.x,area.y,area.x2,area.y2,ENEMIES,true)) mark(p);
    for (const p of enumBlips(me)) mark(p);
    // Deterministic tile order cannot reveal the engine's object/owner order.
    trLens.radar=Array.from(marks.values()).sort((a,b)=>a.y-b.y || a.x-b.x);
    return trLens.radar;
}

function trObserve() {
    const now = gameTime;
    if (!trSurvey.contested) trSurvey.contested = {};
    // Older saves recorded the ground type without provenance of its height.
    // Preserve public oil markers and relearn geometry through legitimate eyes.
    if (!trSurvey.heights) { trSurvey.heights={}; trSurvey.terrain={}; }
    if (trLens.cache && trLens.tick === now) return trLens.cache;
    const droids = enumDroid(me), structs = enumStruct(me);
    const ownStart = startPositions[me];
    const home = {x: ownStart.x, y: ownStart.y};
    const camera = trLens.camera || trSurvey.camera || home;
    const mask = trWitnessMask(trWitnesses(droids, structs), camera);
    const satellites = structs.filter(s => s.stattype === SAT_UPLINK && s.status === BUILT);
    const satWitnesses = satellites.map(s => "S"+s.id);
    const hasRadar = structs.some(s => s.stattype === HQ && s.status === BUILT);
    if (now-trLens.oilPoll>=400) {
        trLens.oilPoll=now;
        // A positive OilResource sight flag is exactly the first-discovery
        // signal used for the player's resource proximity marker in 4.7.0.
        // Keep only first coordinates. A disappearance never updates this map.
        for (const well of enumFeature(me,"OilResource")) {
            if (!hasRadar && !trVisibleOnScreen(camera,well)) continue;
            const k=trCell(well.x,well.y);
            if (trSurvey.oil[k]) continue;
            trSurvey.oil[k]={x:well.x,y:well.y};
            if (typeof trAuditSight==="function") trAuditSight(well,"oil-proximity",null);
        }
    }
    const live = {}, next = {}, contacts = [], freeOilNow = [];
    const old = trLens.tracks;
    const consecutive = now - trLens.tick === 100;
    // Store only ID and positions privately until a witness covers this
    // object on every tick for a full simulated second (allowing fade-in).
    const seen = enumRange(camera.x, camera.y, 10, ALL_PLAYERS, true);
    for (const object of seen) {
        if (!trVisibleOnScreen(camera, object) || (object.type !== FEATURE && object.player === me)) continue;
        const cell = trCell(object.x, object.y);
        const witnesses = satWitnesses.length ? (mask[cell] || []).concat(satWitnesses) : mask[cell];
        if (!witnesses) continue;
        if (!witnesses.length) continue;
        const k = String(object.id);
        const before = old[k], since = {};
        for (const w of witnesses) {
            since[w] = consecutive && before && Object.prototype.hasOwnProperty.call(before.since, w) ? before.since[w] : now;
        }
        const witness = witnesses.find(w => now - since[w] >= 1000);
        const ready = witness !== undefined;
        const record = {since: since, ticket: ready && before ? before.ticket : null};
        next[k] = record;
        if (!ready) continue;
        if (object.type === FEATURE) {
            if (object.stattype === OIL_RESOURCE) {
                if (!trSurvey.oil[cell] && typeof trAuditSight === "function") {
                    trAuditSight(object,"oil", {id:parseInt(witness.replace(/^S/,""),10)});
                }
                trSurvey.oil[cell] = {x: object.x, y: object.y};
                delete trSurvey.contested[cell];
                freeOilNow.push({x:object.x,y:object.y});
            }
            continue;
        }
        if (object.type !== STRUCTURE && object.type !== DROID) continue;
        if (allianceExistsBetween(me, object.player)) continue;
        if (!record.ticket) {
            record.ticket = "s" + (++trSurvey.serial);
            if (typeof trAuditSight === "function") trAuditSight(object,record.ticket,{id:parseInt(witness.replace(/^S/,""),10)});
        }
        const structure = object.type === STRUCTURE;
        const role = structure ? trOwnStructureClass(object) : trClassifyDroid(object);
        if (role === "derrick") {
            // A fully identified derrick also proves a well at its position.
            // Keep the last observation when the camera or witness goes away.
            trSurvey.oil[cell] = {x:object.x,y:object.y};
            trSurvey.contested[cell] = {x:object.x,y:object.y,last:now};
        }
        const contact = {id: record.ticket, player: object.player, x: object.x, y: object.y,
                         kind: structure ? "structure" : "droid", role: role};
        if (!structure && role === "vtol" && typeof object.isFlying === "boolean") contact.flying = object.isFlying;
        if (structure) contact.built = object.status === BUILT;
        if (!structure && object.propulsion === "hover01") contact.prop = "hover";
        const weapon = (object.weapons || [])[0];
        if (weapon && /^(Mortar|Howitzer)/.test(weapon.id)) contact.weaponRole = "indirect";
        contacts.push(contact);
        live[record.ticket] = object;
    }
    for (const s of structs) {
        if (s.stattype === RESOURCE_EXTRACTOR) {
            trSurvey.oil[trCell(s.x,s.y)] = {x:s.x,y:s.y};
            delete trSurvey.contested[trCell(s.x,s.y)];
        }
    }
    const blips=trRadarPoints(hasRadar,now,droids.concat(structs));
    if (now-trLens.capabilityTime>=500) {
        trLens.techs=enumResearch(); trLens.templates=enumTemplates(me); trLens.capabilityTime=now;
    }
    const view = {droids: droids, structs: structs, contacts: contacts, oil: Object.values(trSurvey.oil),
        contestedOil:Object.values(trSurvey.contested), freeOilNow:freeOilNow,
        blips: blips, power: playerPower(me), queued: queuedPower(me), now: now, home: home,
        width: mapWidth, height: mapHeight, techs: trLens.techs, templates: trLens.templates, camera: camera};
    trLens.live = live;
    trLens.tracks = next;
    trLens.tick = now;
    trLens.cache = view;
    return view;
}
function trContactObject(ticket, view) {
    return typeof ticket === "string" && trLens.tick === gameTime && view === trLens.cache ? trLens.live[ticket] : null;
}
function trOilOccupied(view, x, y) {
    return !!(trSurvey.contested && trSurvey.contested[trCell(x,y)]) ||
        view.structs.some(s => s.x === x && s.y === y)
        || view.contacts.some(c => c.kind === "structure" && c.x === x && c.y === y);
}
function trBlockSite(stat, x, y) {
    trLens.blocked[stat + "/" + trCell(x, y)] = gameTime + 30000;
    if (trLens.cache && trLens.cache.siteChoices) trLens.cache.siteChoices.clear();
}
// The engine anchors even widths on the south-east tile of the central
// square. Skirmish factories and labs need a full tile of clearance.
function trStructureSpan(s) {
    if (s.stattype===FACTORY || s.stattype===VTOL_FACTORY ||
            (typeof REPAIR_FACILITY!=="undefined" && s.stattype===REPAIR_FACILITY)) return 3;
    if ([CYBORG_FACTORY,HQ,RESEARCH_LAB,POWER_GEN].includes(s.stattype)) return 2;
    return 1;
}
function trFootprintConflict(x,y,span,p,size) {
    const x0=x-Math.floor(span/2),y0=y-Math.floor(span/2);
    const u=p.x-Math.floor(size/2),v=p.y-Math.floor(size/2);
    return x0<=u+size && u<=x0+span && y0<=v+size && v<=y0+span;
}
// Keep the first-observation order for distance ties. The survey is
// append-only between loads. Rebuild the transient list from saved keys
// after a load or a replacement of the terrain record.
function trSurveyedSites() {
    if (!trLens.sites || trLens.sites.ground!==trSurvey.terrain) {
        const points=[];
        for (const k of Object.keys(trSurvey.terrain)) {
            const pair=k.split(",");
            points.push({x:Number(pair[0]),y:Number(pair[1]),key:k});
        }
        trLens.sites={ground:trSurvey.terrain,points:points};
    }
    return trLens.sites.points;
}
function trSite(view, stat, nearX, nearY) {
    // Several builders often ask about the same base site during a single view.
    const cache=view===trLens.cache ? (view.siteChoices || (view.siteChoices=new Map())) : null;
    const key=stat+"/"+trCell(nearX,nearY);
    if (cache && cache.has(key)) return cache.get(key);
    // Unknown sites never trigger engine probes. A paid final placement
    // checks the exact footprint and caches a failed attempt briefly.
    let best = null, bestScore = Infinity;
    const sizes = {"A0LightFactory": 3, "A0VTolFactory1": 3, "A0ResearchFacility": 2, "A0PowerGenerator": 2,
                   "A0CommandCentre": 2, "A0CyborgFactory": 2, "A0RepairCentre3": 3};
    const span = sizes[stat] || 1;
    for (const cell of trSurveyedSites()) {
        const k=cell.key, x=cell.x, y=cell.y;
        const score = (x - nearX) * (x - nearX) + (y - nearY) * (y - nearY);
        if (score >= bestScore || x < 3 || y < 3 || x >= view.width - 3 || y >= view.height - 3) continue;
        if (trLens.blocked[stat + "/" + k] > view.now) continue;
        let clear = true;
        const offset = Math.floor(span / 2);
        // A remembered well takes one tile, even before a derrick exists.
        // Never probe the terrain or an occupied tile to score a candidate.
        if (span>1 && view.oil && view.oil.some(p=>trFootprintConflict(x,y,span,p,1))) continue;
        for (let dy = -offset; dy < span - offset; ++dy) {
            for (let dx = -offset; dx < span - offset; ++dx) {
                const terrain = trTerrainAt(x + dx, y + dy);
                // Skip known obstacles, but never probe an unknown part of
                // the footprint. A human MP player may place the outline
                // here; the one paid click returns its ordinary success flag.
                if (terrain === TER_WATER || terrain === TER_CLIFFFACE || trSurvey.oil[trCell(x+dx,y+dy)]) clear = false;
            }
        }
        if (!clear || view.structs.some(s => trFootprintConflict(x,y,span,s,trStructureSpan(s)))) continue;
        bestScore = score;
        best = {x: x, y: y};
    }
    if (cache) cache.set(key,best);
    return best;
}

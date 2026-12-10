// Store only what an alarm about our own unit reveals.
var trAlarms = {};
var trTeamBeacons = {};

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
                           health: victim.health, time: gameTime, t: gameTime};
    if (!previous || gameTime-previous.time > 3000 ||
            (previous.health > 40 && victim.health <= 40) || previous.health-victim.health >= 15) {
        trSchedule.tactics = 0;
        // A hit is an immediate local alarm, not a new opponent identity.
        // Repeated damage events leave the ordinary inference tick in place.
    }
}

function trUpdateWorld(view) {
    view.maxPlayers = maxPlayers;
    const alarms = [];
    for (const id of Object.keys(trAlarms)) {
        const alarm = trAlarms[id];
        if (view.now - alarm.time <= 30000) alarms.push(alarm);
        else delete trAlarms[id];
    }
    view.alarms = alarms;
    view.allyObjectives = [];
    for (const sender of Object.keys(trTeamBeacons)) {
        const beacon = trTeamBeacons[sender];
        if (view.now - beacon.time <= 30000 && allianceExistsBetween(me, beacon.from)) view.allyObjectives.push(beacon);
        else delete trTeamBeacons[sender];
    }
    return view;
}

// Warzone loads this entry point once per AI player.
const TR_FIXED = false;
const TR_STYLE = "growth";
include("/multiplay/skirmish/tragedy/rules.js");
include("/multiplay/skirmish/tragedy/world.js");
include("/multiplay/skirmish/tragedy/observe.js");
include("/multiplay/skirmish/tragedy/orders.js");
include("/multiplay/skirmish/tragedy/motor.js");
include("/multiplay/skirmish/tragedy/opponents.js");
include("/multiplay/skirmish/tragedy/economy.js");
include("/multiplay/skirmish/tragedy/tactics.js");
include("/multiplay/skirmish/tragedy/recon.js");
include("/multiplay/skirmish/tragedy/planner.js");

var trTimerRegistered = false;
function eventStartLevel() {
    if (!trTimerRegistered) {
        setTimer("trTick", 100);
        trTimerRegistered = true;
    }
}

function eventGameLoaded() {
    trMotorLoad();
    trResetTacticalHandles();
    trReconState.mission = null;
    trReconState.regions = {};
    // A native start save lacks scriptstate.json; a midgame save restores its timers.
    if (!trTimerRegistered) eventStartLevel();
    trSchedule.strategy = 0;
    trSchedule.economy = 0;
    trSchedule.tactics = 0;
}

function eventAttacked(victim) {
    // The engine also supplies an attacker that may be hidden.
    if (victim && victim.player === me) trOwnAlarm(victim);
}

function eventDroidBuilt(droid) {
    if (droid && droid.player === me) trSchedule.economy = 0;
}

function eventStructureBuilt(structure) {
    if (structure && structure.player === me) trSchedule.economy = 0;
}

function eventDestroyed(object) {
    if (!object || object.player !== me) return;
    if (object.type === DROID && object.droidType === DROID_CONSTRUCT) trTruckLoss(object);
    trSchedule.economy = 0;
}

function eventObjectTransfer(object, from) {
    if (object && (from === me || object.player === me)) {
        trSchedule.economy = 0;
        trOperating.sleepUntil = 0;
    }
}

function eventBeacon(x, y, from, to) { trTeamBeacon(x, y, from, to); }
function eventBeaconRemoved(from, to) {
    if (to === me || to === ALLIES) delete trTeamBeacons[from];
}

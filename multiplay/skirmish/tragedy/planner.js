var trSchedule = {economy: 0, tactics: 0, strategy: 0, sample: 0};
var trOperating = {profiles: "", sleepUntil: 0};
var trRescueUntil = {};
// Rebuilt from the saved model after load. Never serialize engine pointers.
const trPlanCache = {strategy: null, offers: []};

function trOnOrder(intent, ok) {
    if (ok && intent.key.indexOf("tac/") === 0 && intent.priority >= 0.9 &&
            ["move","repair","rearm"].includes(intent.kind)) {
        for (const id of intent.actors) trRescueUntil[id] = gameTime + 5000;
    }
    trEconomyOrder(intent, ok);
    trTacticsOrder(intent, ok);
    if (typeof trReconOrder === "function") trReconOrder(intent, ok);
}

function trPlannerPermit(intent, now) {
    // An obsolete oil/build command may still be queued when a truck withdraws.
    // Keep ownership with its rescue plan until the danger has been re-evaluated.
    if (intent.key.indexOf("economy/") !== 0) return true;
    return intent.actors.every(id => !(trRescueUntil[id] > now || trTacticalMemory.hurt[id]));
}

function trTick() {
    if (gameTime < trOperating.sleepUntil) return;
    const view = trUpdateWorld(trObserve());
    view.reconFreeOil = trReconFreeOil(view.now);
    trEconomyFunds(view);
    if (!view.droids.length && !view.structs.some(s =>
            [FACTORY,CYBORG_FACTORY,VTOL_FACTORY].includes(s.stattype))) {
        trOperating.sleepUntil = view.now + 2000;
        return;
    }
    if (!trPlanCache.strategy || view.now >= trSchedule.strategy) {
        const model = trStrategy(view);
        trPlanCache.strategy = TR_FIXED
            ? {profiles: {}, fronts: [], needs: {antiAir: 0, antiTank: 0, antiCyborg: 0,
                                                siege: 0, mobility: 0, defense: 0, expand: 0}}
            : trPolicy(model);
        trSchedule.strategy = view.now + 500;
    }
    if (view.now >= trSchedule.economy) {
        const proposal = trEconomy(view, trPlanCache.strategy);
        trPlanCache.offers = proposal ? proposal.fronts : [];
        trSchedule.economy = view.now + 1000;
    }
    if (view.now >= trSchedule.tactics) {
        view.offers = trPlanCache.offers;
        if (!TR_FIXED && typeof trRecon === "function") trRecon(view, trPlanCache.strategy);
        trTactics(view, trPlanCache.strategy);
        trSchedule.tactics = view.now + 500;
    }
    trMotorTick(view);
    if (view.now >= trSchedule.sample) {
        for (const id of Object.keys(trRescueUntil)) {
            if (trRescueUntil[id] <= view.now) delete trRescueUntil[id];
        }
        dump("TRSTATE " + JSON.stringify({t: view.now, player: me, droids: view.droids.length,
            structures: view.structs.length, oil: view.oil.length, visible: view.contacts.length,
            power: view.power, needs: trPlanCache.strategy.needs,
            offers: trPlanCache.offers.slice(0,4).map(o=>({front:o.front,ability:o.ability,onTime:o.onTime}))}));
        trSchedule.sample = view.now + 15000;
    }
}

// Profile strengths and immediate attack pressure are different inputs. An
// established style must still change investment after local guards cover a gap.
function trPolicy(model) {
    const active = [];
    const needs = Object.assign({}, model.needs);
    for (const id of Object.keys(model.profiles)) {
        const styles = model.profiles[id];
        for (const style of Object.keys(styles)) {
            if (!styles[style].active) continue;
            active.push(id + "/" + style);
            const relevant = model.fronts.some(f => f.enemies[id] > 0);
            const investment = Math.min(1, styles[style].score * (relevant ? 1 : 0.72));
            const ability = trProfileAbilities[style];
            needs[ability] = Math.max(needs[ability] || 0, investment);
        }
    }
    const signature = active.sort().join(",");
    if (signature !== trOperating.profiles) {
        dump("TRPROFILE " + JSON.stringify({t:gameTime, active:active, needs:needs}));
        trOperating.profiles = signature;
    }
    return {profiles:model.profiles, fronts:model.fronts, needs:needs, reserve:model.reserve};
}

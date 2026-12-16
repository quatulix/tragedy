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

// Assign one regional policy from friendly progress and observed pressure.
// A transient change in available squads must not reverse the last commitment.
function trSelectStyle(view, strategy) {
    if (typeof TR_STYLE==="undefined" || TR_FIXED ||
            !["adaptive","both","finish","late","opening","growth"].includes(TR_STYLE)) return;
    const now=view.now, state=trOperating.mode || (trOperating.mode={
        style:"explorer",until:0,defendUntil:0,peak:0,progress:now,consolidate:false
    });
    const rigs=view.structs.filter(s=>trStructureRole(s)==="derrick" && trBorn(s)).length;
    if (rigs>state.peak) {state.peak=rigs;state.progress=now;}
    const alarm=(view.alarms || []).some(a=>now-a.time<8000 && trDistance(view.home,a)<17);
    const losses=(view.truckLosses || []).filter(p=>now-p.time<=30000).length;
    if (alarm || losses>=2 || strategy.needs.defense>=0.7) state.defendUntil=now+18000;
    const consolidate=now<state.defendUntil;
    let style=state.style;
    if (consolidate) style="controller";
    else if (now>=state.until || state.consolidate) {
        const mobile=view.droids.filter(d=>trOwnRole(d)==="combat" && d.health>=65 && d.canHitGround!==false).length;
        const stalled=now>=360000 && now-state.progress>=90000;
        const rival=(view.contestedOil || []).some(p=>now-p.last<60000);
        const surplus=rigs>=10 && mobile>=12;
        style="explorer";
        if (mobile>=8 && (surplus || (stalled && (rival || mobile>=10)))) style="disruptor";
        else if (mobile>=5 && rigs>=5 && (state.peak>rigs || view.oil.length>=rigs+2)) style="controller";
    }
    if (style!==state.style || consolidate!==state.consolidate) {
        state.style=style;
        state.consolidate=consolidate;
        state.until=now+30000;
        dump("TRMODE "+JSON.stringify({t:now,style:style,consolidate:consolidate,rigs:rigs,losses:losses}));
    }
    strategy.style=style;
    strategy.consolidate=consolidate;
    // An absolute readiness check. The opponent's income and army are unknown.
    if (["finish","late","opening","growth"].includes(TR_STYLE) && now>=600000) {
        const mobile=view.droids.filter(d=>trOwnRole(d)==="combat" && d.health>=65 && d.canHitGround!==false).length;
        // Let productive expansion continue. Once committed, a newly completed
        // derrick alone must not interrupt the group's existing destination.
        const stalled=now>=720000 && now-state.progress>=120000;
        const ready=(state.finish || TR_STYLE==="finish" || stalled) &&
            !consolidate && rigs>=(state.finish?8:10) && mobile>=(state.finish?9:14);
        if (ready!==!!state.finish) {
            state.finish=ready;
            dump("TRFINISH "+JSON.stringify({t:now,event:ready?"start":"stop",rigs:rigs,mobile:mobile}));
            trSchedule.tactics=0;
        }
        strategy.finish=ready;
    }
    // Let production replenish defense before replacing every lost surveyor.
    if (consolidate) strategy.needs.defense=Math.max(strategy.needs.defense || 0,0.72);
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
        trSelectStyle(view,trPlanCache.strategy);
        trSchedule.strategy = view.now + 500;
    }
    if (view.now >= trSchedule.economy) {
        const proposal = trEconomy(view, trPlanCache.strategy);
        trPlanCache.offers = proposal ? proposal.fronts : [];
        trSchedule.economy = view.now + 1000;
    }
    const tacticsDue = view.now >= trSchedule.tactics;
    // Resolve a paid camera observation before the motor can move the camera again.
    if (tacticsDue || (!TR_FIXED && typeof trReconWatchDue === "function" && trReconWatchDue(view.now))) {
        view.offers = trPlanCache.offers;
        if (!TR_FIXED && typeof trRecon === "function") trRecon(view, trPlanCache.strategy);
    }
    if (tacticsDue) {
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

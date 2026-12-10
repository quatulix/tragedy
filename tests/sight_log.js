// Only injected into an explicitly requested audit build. No values are returned.
function trAuditSight(raw, ticket, witness) {
    dump("TRSIGHT " + JSON.stringify({t: gameTime, player: me, id: raw.id, type: raw.type,
        x: raw.x, y: raw.y, witness: witness && witness.id, ticket: ticket}));
}

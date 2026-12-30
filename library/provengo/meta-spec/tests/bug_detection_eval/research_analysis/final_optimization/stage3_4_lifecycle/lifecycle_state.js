"use strict";

const STATE_ID = 21;

function entityId(value, type) {
    const text = String(value);
    const placeholder = /^@\{([A-Z]+)([1-9]\d*)\}$/.exec(text);
    const digits = placeholder?.[1] === type ? placeholder[2] : text;
    const number = Number(digits);
    return /^[1-9]\d*$/.test(digits) && number < 1000000 ? number : null;
}

// Expected REST statuses reconstruct the healthy model history.
function assessTrace(trace) {
    const active = new Map();
    const cycles = new Map();
    const witnesses = [];

    for (const [index, event] of trace.entries()) {
        const data = event.data;
        if (data?.lib !== "REST" || data.expectedResponseCodes?.length !== 1) continue;
        const [route, first, second, ...extra] =
            decodeURIComponent(new URL(data.url).pathname).slice(1).split("/");
        if (extra.length) continue;
        const [status] = data.expectedResponseCodes;
        const params = data.parameters ?? {};

        if (data.method === "POST" && first === undefined && status === 201) {
            const user = entityId(params.userId, "USER");
            const book = entityId(params.bookId, "BOOK");
            const hold = entityId(params.id, "HOLD");
            if (!user || !book || (route !== "loans" && (route !== "holds" || !hold))) continue;
            const relationship = route === "loans" ? "L:" + user + ":" + book : "H:" + hold;
            const entities = ["users:" + user, "books:" + book];
            active.set(relationship, entities);
            for (const key of entities) cycles.delete(key);
        }

        if (data.method !== "DELETE") continue;
        if (status === 200) {
            const user = entityId(first, "USER");
            const book = entityId(second, "BOOK");
            const hold = entityId(first, "HOLD");
            let relationship;
            if (route === "loans" && user && book) relationship = "L:" + user + ":" + book;
            if (route === "holds" && second === undefined && hold) relationship = "H:" + hold;
            for (const key of active.get(relationship) ?? []) {
                const cycle = cycles.get(key);
                if (cycle?.remaining.delete(relationship)) cycle.releases.push(index);
            }
            active.delete(relationship);
        }

        if ((route !== "books" && route !== "users") || second !== undefined) continue;
        const target = entityId(first, route === "books" ? "BOOK" : "USER");
        if (!target) continue;
        const key = route + ":" + target;
        const cycle = cycles.get(key);
        if (status === 400) {
            if (cycle) {
                if (cycle.releases.length && cycle.remaining.size && cycle.intermediate === null) {
                    cycle.intermediate = index;
                }
                if (!cycle.remaining.size) cycles.delete(key);
            } else {
                const blockers = [...active]
                    .filter(([, entities]) => entities.includes(key))
                    .map(([relationship]) => relationship);
                if (blockers.length >= 2) {
                    cycles.set(key, {start: index, remaining: new Set(blockers),
                        releases: [], intermediate: null});
                }
            }
        } else if (status === 200) {
            if (cycle && cycle.intermediate !== null && !cycle.remaining.size) {
                witnesses.push({key, start: cycle.start, intermediate: cycle.intermediate,
                    releases: cycle.releases, end: index});
            }
            cycles.delete(key);
        }
    }
    return witnesses;
}

module.exports = {STATE_ID, assessTrace};


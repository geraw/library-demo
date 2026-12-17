// Scans the 3 existing, verified pools for any trace containing two successful (expectedResponseCodes
// includes 201) POST /holds calls targeting the SAME bookId - the exact precondition M4's mutant
// (incorrectly rejecting a second hold on a book that already has one) would reveal. Read-only on
// the pool files.
const fs = require("fs");
const path = require("path");

const POOLS_DIR = path.join(__dirname, "..", "..", "ranking_eval_post_fuzzing", "pools");

function bodyOf(event) {
    if (!event || !event.data || typeof event.data.body !== "string") return null;
    try { return JSON.parse(event.data.body); } catch (e) { return null; }
}

for (const poolId of [1, 2, 3]) {
    const pool = JSON.parse(fs.readFileSync(path.join(POOLS_DIR, `pool${poolId}.json`), "utf8"));
    for (let t = 0; t < pool.length; t++) {
        const trace = pool[t];
        const holdCreatesByBook = {};
        for (let i = 0; i < trace.length; i++) {
            const e = trace[i];
            if (!e || !e.data) continue;
            if (e.data.method === "POST" && typeof e.data.url === "string" && e.data.url.endsWith("/holds")) {
                const codes = e.data.expectedResponseCodes || [];
                if (codes.includes(201)) {
                    const bookId = e.data.parameters && e.data.parameters.bookId;
                    if (bookId !== undefined) {
                        if (!holdCreatesByBook[bookId]) holdCreatesByBook[bookId] = [];
                        holdCreatesByBook[bookId].push(i);
                    }
                }
            }
        }
        for (const bookId of Object.keys(holdCreatesByBook)) {
            if (holdCreatesByBook[bookId].length >= 2) {
                console.log(`FOUND: pool${poolId} trace#${t} bookId=${bookId} has ${holdCreatesByBook[bookId].length} successful hold-creates at event indices [${holdCreatesByBook[bookId].join(",")}]`);
            }
        }
    }
}
console.log("Scan complete.");

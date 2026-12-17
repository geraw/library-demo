// Loads motifs_extension.js's functions into this Node process via vm, for parity testing only.
// Mirrors Stage 4.54/4.55's vm-loading pattern -- the source file itself is never edited for
// testing purposes, only read and evaluated in a sandbox.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const SRC = path.join(__dirname, "motifs_extension.js");
const source = fs.readFileSync(SRC, "utf8");
const sandbox = { console };
vm.createContext(sandbox);
const capture = "\n;this.__exports = {motifAPresent, motifBPresent, motifCPresent, traceHasMotif};";
vm.runInContext(source + capture, sandbox, { filename: SRC });

module.exports = sandbox.__exports;

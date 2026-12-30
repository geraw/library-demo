const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { createRequire } = require("module");
const { createHash } = require("crypto");
const { execFileSync } = require("child_process");
const fo = path.resolve(process.argv[2]);
const data = path.join(fo, "stage3_0_replication", "data");
const read = file => JSON.parse(fs.readFileSync(file, "utf8"));
const src = path.join(fo, "stage1_6", "scripts", "select.js");
const code = fs.readFileSync(src, "utf8");
const end = code.indexOf("if (names.length!==12 || arms.length!==104");
if (end < 0) throw Error("Scorer boundary missing");
const env = { require: createRequire(src), __dirname: path.dirname(src), module: {} };
vm.runInNewContext(code.slice(0,end) + "\nmodule.exports={ec,names,score,seven,advanced};",env);
const {ec,names,score,seven,advanced}=env.module.exports;
const python="C:/Users/layan/AppData/Local/Programs/Python/Python314/python.exe";
const extract=path.join(fo,"stage1_5_fresh_populations","scripts","extract_original5_batch.py");
function hub(trace) {
 const loans=new Map(), holds=new Map();
 for (const ev of trace) {
  const d=ev.data;
  if (d.lib!=="REST") continue;
  const p=d.parameters || {};
  const [u,b,h]=[p.userId,p.bookId,p.id];
  const route=new URL(d.url).pathname;
  const expected=d.expectedResponseCodes || [];
  if (expected.length!==1) continue;
  if (d.method==="POST" && expected[0]===201) {
   if (route==="/loans" && u && b) loans.set(u,b);
   if (route==="/holds" && u && b && h) holds.set(h,[u,b]);
  }
  if (d.method==="DELETE" && expected[0]===200) {
   if (route.startsWith("/loans/") && loans.get(u)===b) loans.delete(u);
   if (route.startsWith("/holds/")) holds.delete(h);
  }
  for (const [owner,borrowed] of loans) {
   const books=new Set([...holds.values()].filter(([u,b])=>u===owner && b!==borrowed).map(([,b])=>b));
   if (books.size>=2) return true;
  }
 }
 return false;
}
const arms=[{id:43,set:[4,5,9],architecture:"log",stateShare:.5},
            {id:44,set:[4,5,6,7,8,9,10,13],architecture:"log",stateShare:.5}];
const frozen=read(path.join(data,"frozen_pools.json"));
const pools=frozen.pools.map(pool=>{
 if(createHash("sha256").update(fs.readFileSync(pool.path)).digest("hex")!==pool.sha256)throw Error("Pool hash mismatch");
 const traces=read(pool.path);
 const original=JSON.parse(execFileSync(python,["-B",extract,pool.path],{encoding:"utf8"})).per_trace;
 const values=traces.map((t,i)=>{
  const row={...seven.evaluateTrace(t),...original[i].original5,...advanced.evaluateTrace(t)};
  if(names.some(name=>typeof row[name]!=="boolean"))throw Error("Missing State");
  return [...names.map(n=>row[n]),hub(t)];
 });
 const units=traces.map(t=>[...ec.ctdParameterCoverageDetails([t]).hit]);
 const rows=pool.candidate_memberships.map(indices=>{
  const counts=values[0].map((_,j)=>indices.filter(i=>values[i][j]).length);
  const ctdUnits=[...new Set(indices.flatMap(i=>units[i]))].sort();
  const row={counts,ctd:ctdUnits.length/26};
  const direct=ec.ctdParameterCoverageDetails(indices.map(i=>traces[i])).hit;
  if(ctdUnits.length!==direct.size || ctdUnits.some(u=>!direct.has(u)))throw Error("CTD mismatch");
  return {indices,counts,ctdUnits,scores:arms.map(arm=>score(arm,row))};
 });
 const winners=arms.map((arm,j)=>{
  const max=Math.max(...rows.map(r=>r.scores[j]));
  const ties=rows.filter(r=>max-r.scores[j]<=1e-12);
  return {...ties[0],tieCount:ties.length};
 });
 return {id:pool.id,values,rows,winners};
});
fs.writeFileSync(path.join(data,"scores.json"),JSON.stringify({arms,pools},null,2),{flag:"wx"});
console.log(JSON.stringify(pools.map(p=>[p.id,p.winners])));


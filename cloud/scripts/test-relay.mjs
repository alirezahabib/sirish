import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFile } from 'node:fs/promises';
import worker from '../dist/server/index.js';

const sql = new DatabaseSync(':memory:');
sql.exec(await readFile(new URL('../drizzle/0000_bumpy_dracula.sql', import.meta.url), 'utf8'));
const db = {
  prepare(statement) {
    let values = [];
    return {
      bind(...args) { values = args; return this; },
      async first() { return sql.prepare(statement).get(...values) || null; },
      async run() { return {meta:sql.prepare(statement).run(...values)}; },
    };
  },
  async batch(statements) {
    sql.exec('BEGIN');
    try { const result = []; for (const statement of statements) result.push(await statement.run()); sql.exec('COMMIT'); return result; }
    catch (error) { sql.exec('ROLLBACK'); throw error; }
  },
};
const origin = 'https://calendar-fixture.example';
const userHeaders = owner => ({'oai-authenticated-user-id':owner,'oai-authenticated-user-email':`${owner}@fixture.example`,Origin:origin});
const send = (path, data, headers={}) => worker.fetch(new Request(origin+path,{method:'POST',headers:{'Content-Type':'application/json',...headers},body:JSON.stringify(data)}),{DB:db});
const rpc = (owner, name, args) => send('/mcp',{jsonrpc:'2.0',id:1,method:'tools/call',params:{name,arguments:args}}, owner ? userHeaders(owner) : {});
const init = await send('/device/init',{}).then(r=>r.json());
assert.equal(init.token.length,64);
assert.equal((await send('/api/pair',{code:init.code})).status,401);
assert.equal((await send('/api/pair',{code:init.code},{...userHeaders('alice'),Origin:'https://attacker.example'})).status,403);
assert.equal((await send('/api/pair',{code:init.code},userHeaders('alice'))).status,200);
const deviceHeaders={Authorization:'Bearer '+init.token};
assert.equal((await send('/device/poll',{},deviceHeaders).then(r=>r.json())).paired,true);
assert.equal((await rpc(null,'calendar_access_status',{})).status,401);
assert.equal((await rpc('bob','calendar_access_status',{}).then(r=>r.json())).result.isError,true);
assert.equal((await rpc('alice','create_event',{calendar_id:'fixture',title:'Focus',start:'2026-10-02T09:00:00Z',end:'2026-10-02T10:00:00Z'}).then(r=>r.json())).result.isError,true);
assert.equal((await rpc('alice','delete_event',{}).then(r=>r.json())).result.isError,true);
assert.equal((await rpc('alice','list_events',{start:'2026-10-02T09:00:00',end:'2026-10-02T10:00:00'}).then(r=>r.json())).result.isError,true);
const waiting=rpc('alice','calendar_access_status',{});
let job;
for(let i=0;i<20&&!job;i++){await new Promise(r=>setTimeout(r,20));job=(await send('/device/poll',{},deviceHeaders).then(r=>r.json())).job;}
assert.equal(job.tool,'calendar_access_status');
assert.equal((await send('/device/poll',{},deviceHeaders).then(r=>r.json())).job,null,'A claimed operation must not be replayed.');
assert.equal((await send('/device/result',{id:job.id,result:{fullAccess:true,authorizationStatus:3}},deviceHeaders)).status,200);
const response=await waiting.then(r=>r.json());
assert.equal(response.result.structuredContent.fullAccess,true);
assert.equal(sql.prepare('SELECT count(*) AS count FROM jobs').get().count,0,'Consumed calendar results are removed.');
sql.prepare("INSERT INTO jobs (id,owner,tool,arguments,state,expires) VALUES ('expired','alice','calendar_access_status','{}','queued',?)").run(Math.floor(Date.now()/1000)-1);
assert.equal((await send('/device/poll',{},deviceHeaders).then(r=>r.json())).job,null);
assert.equal(sql.prepare('SELECT count(*) AS count FROM jobs').get().count,0);
await send('/api/disconnect',{},userHeaders('alice'));
assert.equal((await send('/device/poll',{},deviceHeaders)).status,401);
console.log(JSON.stringify({pairing:true,identity_required:true,user_isolation:true,read_only_enforced:true,unsupported_operation_rejected:true,timezone_validation:true,claimed_operation_not_replayed:true,results_removed_after_consumption:true,expired_operations_not_executed:true,disconnect_revokes_token:true}));

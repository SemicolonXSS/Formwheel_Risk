import {initializeTestEnvironment,assertSucceeds,assertFails} from '@firebase/rules-unit-testing';
import {ref,set,get,update,remove} from 'firebase/database';import fs from 'node:fs';
const env=await initializeTestEnvironment({projectId:'demo-fw-risk',database:{host:'127.0.0.1',port:19131,rules:fs.readFileSync(process.env.FIREBASE_FULL_RULES || 'rules.json','utf8')}});
const h=env.authenticatedContext('host').database(),g=env.authenticatedContext('guest').database(),o=env.authenticatedContext('other').database(),u=env.unauthenticatedContext().database(),p='riskRooms/v2/123456';let n=0;
const yes=async x=>{await assertSucceeds(x);n++},no=async x=>{await assertFails(x);n++};
let hp={id:'host',name:'Host',score:1000,connected:true},gp={id:'guest',name:'Guest',score:1000,connected:true};
let initial={code:'123456',authVersion:2,hostId:'host',phase:'lobby',round:1,players:{p0:hp}},joined={...initial,players:{p0:hp,p1:gp}};
try{
await no(set(ref(u,p),initial));await yes(set(ref(h,p),initial));await no(set(ref(h,p),null));await yes(get(ref(g,p)));
await no(set(ref(g,p),{...joined,players:{p0:{...hp,score:999},p1:gp}}));await no(set(ref(g,p),{...joined,players:{p0:hp,p1:{...gp,id:'other'}}}));await yes(set(ref(g,p),joined));
await no(set(ref(o,p+'/players/p0/connected'),false));await no(set(ref(g,p+'/players/p0/connected'),false));await yes(set(ref(g,p+'/players/p1/connected'),false));await yes(set(ref(g,p+'/players/p1/connected'),true));
let started={...joined,phase:'playing',betDeadline:Date.now()+30000};await no(set(ref(g,p),started));await no(set(ref(h,p),{...started,betDeadline:Date.now()+999999}));await yes(set(ref(h,p),started));await no(get(ref(o,p)));await no(get(ref(u,p)));
await no(set(ref(g,p+'/players/p0/bet'),100));await no(set(ref(g,p+'/players/p1/bet'),1001));await no(set(ref(g,p+'/players/p1/bet'),3.14));await yes(set(ref(g,p+'/players/p1/bet'),100));await no(set(ref(g,p+'/players/p1/bet'),250));
let res={...started,round:2,betDeadline:Date.now()+30000,players:{p0:{...hp,score:1000},p1:{...gp,score:1100}},lastResult:{round:1,results:{p0:{id:'host',name:'Host',delta:0,emoji:'🟢',label:'성공!'},p1:{id:'guest',name:'Guest',delta:100,emoji:'🟢',label:'성공!'}}}};
await no(set(ref(h,p),res));await yes(set(ref(h,p+'/players/p0/bet'),100));
res.players.p0.score=900;res.lastResult.results.p0={id:'host',name:'Host',delta:-100,emoji:'🔴',label:'실패...'};
await no(set(ref(g,p),res));await no(set(ref(h,p),{...res,players:{...res.players,p1:{...gp,score:99999}}}));await yes(set(ref(h,p),res));await no(set(ref(h,p+'/lastResult/results/p1/delta'),999));await no(set(ref(h,p+'/players/p1/score'),999));await no(set(ref(h,p+'/players/p1'),null));await no(set(ref(h,'rooms/123456'),initial));
let dbEnd={...res,phase:'ended',endReason:{type:'disconnect'}};
await no(set(ref(g,p),dbEnd));await yes(set(ref(h,p+'/players/p0/connected'),false));
dbEnd.players={...res.players,p0:{...res.players.p0,connected:false}};
await no(set(ref(g,p),{...dbEnd,players:{...dbEnd.players,p1:{...dbEnd.players.p1,score:999}}}));
await yes(set(ref(g,p),dbEnd));
await no(set(ref(g,p+'/players/p1/bet'),100));
// Server-deadline negative using isolated admin seed, not production.
const late={...started,betDeadline:Date.now()-1000};
await env.withSecurityRulesDisabled(async c=>set(ref(c.database(),p),late));
await no(set(ref(g,p+'/players/p1/bet'),100));
console.log('PASS Risk '+n+' full rules assertions');
}finally{await env.cleanup();}

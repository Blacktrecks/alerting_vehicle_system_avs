const assert = require("node:assert/strict");
const {remoteHazard,resolveState,trialStats}=require("../web/static/web/js/state_priority.js");
const s={running:true,distance_cm:300,level:0,remote_level:3,last_remote_alert:{age_s:1,radio:"mesh",level:3},hold_ms:{mesh:12500}};
assert.equal(resolveState(s),"CLEAR");
assert.equal(remoteHazard(s).word,"DANGER");
s.last_remote_alert.age_s=12.5;
assert.equal(remoteHazard(s).level,0);
assert.equal(remoteHazard({...s,connection_lost:true}).word,"Unavailable");
const rows=[10,40,20,30].flatMap((ms,i)=>[{direction:"TX",provenance:"USB",test_id:i},
 {direction:"RX",outcome:"RF VERIFIED",latency_ms:ms,test_id:i}]);
assert.match(trialStats(rows,"USB"),/100.0% delivered · min \/ median \/ max ms 10 \/ 25.00 \/ 40/);
assert.match(trialStats(rows,"SIMULATED"),/^0 submitted/);

"use strict";
// Render packet monitor evidence without inferring arrival from the TX row.
function packetEvidence(row, history, vehicles) {
  const name = id => Object.keys(vehicles).find(k=>vehicles[k].node===id) || id;
  const from=name(row.source), to=name(row.dest);
  const simulated=row.provenance==="SIMULATED", rx=row.direction==="RX";
  const accepted=rx && row.signature!=="INVALID" && (simulated ? row.outcome==="SIMULATED" : row.outcome==="RF VERIFIED");
  const sent=row.direction==="TX" && ["SENT","SUBMITTED"].includes(row.outcome);
  const pending=sent &&
    !history.some(other=>other.test_id===row.test_id && ["RX","RESULT"].includes(other.direction));
  const signature=rx && row.signature==="VALID" ? "SIGNATURE VERIFIED" :
    rx && row.signature==="INVALID" ? "SIGNATURE REJECTED" : "";
  let state=row.outcome;
  if(state==="FAILED")state="FAILED TRANSMISSION";
  if(state==="SENT")state="SIMULATED TRANSMISSION";
  if(state==="SUBMITTED")state="PHYSICAL TRANSMISSION SUBMITTED";
  if(accepted && simulated)state="SIMULATED RX";
  const description=[state,pending?"PENDING RECEPTION":"",signature,
    accepted && signature==="SIGNATURE VERIFIED" && row.payload?.level===0?"CLEAR received":""].filter(Boolean).join(" · ");
  return {from,to,rx,sent,accepted,pending,simulated,signature,state,description,
    key:[row.timestamp,row.test_id,row.packet_id,row.direction].join("/"),
    label:from+" → "+to+" · "+row.kind+" · "+description,
    id:row.packet_id??row.test_id??"—"};
}
if(typeof module!=="undefined")module.exports=packetEvidence;

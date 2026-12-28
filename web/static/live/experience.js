"use strict";
(()=>{
  const $=byId, body=document.body, motion=matchMedia("(prefers-reduced-motion: reduce)");
  const keys=["A","B","V2","V3"], levels=["CLEAR","CAUTION","WARNING","DANGER"];
  const colors=["#54e4b7","#ffdb69","#ff9c4a","#ff686b"], muted="#a6b7c9";
  const road=$("motorway"), slider=$("distance-input"), barrier=$("barrier");
  const playback=playbackControls(()=>({vehicle:selected.startsWith("V")?selected:"V2",radio:route||"mesh"}));
  let selected="A", current, route, previous, lastRemote, lastSent={}, dragging=false;
  const at=(k,x,y)=>$(k).style.transform="translate("+x+"px,"+y+"px)";
  const metric=(label,value)=>[el("dt",label),el("dd",value??"—")];
  const alertText=a=>a.kind===2?"IMPACT":levels[a.level];
  const elapsed=clockTime;
  const endpoint=(s,key)=>key==="A"?s.xiao_connected:s.mesh.connected;
  const color=(key,tone)=>$("car-"+key).style.setProperty("--tone",tone);

  function choose(key){
    selected=key;
    document.querySelectorAll("[data-pick]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.pick===key));
    if(current)inspect(current);
  }
  document.querySelectorAll("[data-pick]").forEach(b=>{
    b.onclick=()=>choose(b.dataset.pick);
    if(b.matches("g"))b.onkeydown=e=>{
      if(["Enter"," "].includes(e.key)){e.preventDefault();b.onclick();}
    };
  });
  choose("A");

  async function change(path,values){
    const r=await api("/api/"+path+"/","POST",values);
    if(!r.ok)toast(r.data.error||"Change unconfirmed",true);
    schedulePoll(0);
  }
  const setGap=cm=>change("sim/distance",{distance_cm:cm});
  slider.onchange=()=>setGap(+slider.value);
  $("clear").onclick=()=>setGap(300);
  $("inject").onclick=()=>change("sim/vibration",{count:current.impact_min_edges});
  $("available").onclick=()=>change("network",{vehicle:selected,available:!current.vehicles[selected].available});
  $("queue").onclick=()=>change("sim/remote-alert",{vehicle:selected,radio:route,script:$("kind").value});
  const base=459, scale=.8;
  function preview(e){
    const x=new DOMPoint(e.clientX,e.clientY).matrixTransform(road.getScreenCTM().inverse()).x;
    slider.value=Math.round((x-base)/scale);
    at("barrier",base+scale*slider.value,216);
    put("source-note","Placement · "+slider.value+" cm. Release to apply.");
  }
  barrier.onpointerdown=e=>{
    if(!current || sensorBlock(current))return;
    choose("A");
    barrier.setPointerCapture(e.pointerId);
    dragging=true;
    preview(e);
  };
  barrier.onpointermove=e=>{if(dragging)preview(e);};
  barrier.onpointerup=()=>{if(dragging)setGap(+slider.value);dragging=false;};
  barrier.onpointercancel=()=>{dragging=false;};

  function inspect(s){
    const p=s.playback,k=selected,v=s.vehicles[k], local=k==="A", peer=k.startsWith("V"), last=v.last;
    const simulated=s.mesh.simulated, editable=!sensorBlock(s), cm=rangeCm(s);
    const rx=s.history.find(r=>r.direction==="RX" && (r.dest===k || r.dest===v.node));
    const b=k==="B" && p.receipt, remote=remoteHazard(s);
    const physical=s.last_remote_alert?.receiver===v.node && !simulated;
    const active=physical && remote.level;
    const status=local?(cm===null&&!s.impact?"SENSOR UNAVAILABLE":resolveState(s)):peer?(v.available?"Available":"COMMUNICATION UNAVAILABLE"):
      p.remote?"SIMULATED · "+alertText(b.payload):active?"Remote · "+remote.word:
      b?(b.payload.level?"HAZARD EXPIRED":"HAZARD CLEARED"):!simulated&&!endpoint(s,k)?"COMMUNICATION UNAVAILABLE":"No local sensor";
    $("inspector").classList.toggle("local",local);
    put("name",v.name);
    put("identity-line",v.node+" · "+(peer?"Virtual peer":local?"Pi input · "+v.model+" identity":v.model+" identity"));
    put("severity",status);
    $("severity").style.color=local?road.style.color:peer?!v.available?colors[2]:muted:
      colors[p.remote||active]||muted;
    const rows=[
      ["Transport",peer?(last?.radio||"Virtual"):"LoRa Meshtastic"],
      ["Link",peer?(v.available?"SIMULATED":"Offline"):simulated?"SIMULATED":endpoint(s,k)?"USB ready":"Offline"],
      ["Position",v.source==="UNKNOWN"?"SIMULATED road":v.source+" map"],
    ];
    if(local){
      rows.push(["Front gap",cm==null?"Unavailable":cm+" cm"],["Impact",s.impact?"Active":"Idle"],
        ["Remote",s.remote_level?remote.word:"Idle"],["Sensor / outputs",s.output_source],
        ["Closing",editable?(p.closing?p.rate:0)+" cm/s":"—"]);
    }else if(peer){
      rows.push(["Last queued",last?last.kind.toUpperCase()+" · "+elapsed(last.time):"—"],
        ["Scripted gap",last?.distance_cm?last.distance_cm+" cm":"—"]);
    }else{
      rows.push(["Sensor / outputs","Unavailable"],["Remote · SIMULATED",p.remote?alertText(b.payload):"Idle"]);
    }
    const lastRx=local?s.last_remote_alert:null;
    const fromPi=lastRx && (!rx || s.time-lastRx.age_s>Date.parse(rx.timestamp)/1000);
    rows.push(["Last RX",fromPi?alertText(lastRx)+" · "+lastRx.age_s+" s ago":rx?rx.kind+" · "+elapsed(rx.timestamp):"—"],
      ["Latency",fromPi || rx?.latency_ms==null?"—":rx.latency_ms+" ms"]);
    $("metrics").replaceChildren(...rows.flatMap(row=>metric(...row)));
    $("manual").hidden=!editable||!local;
    $("inject").disabled=s.impact_min_edges>50;
    $("virtual").hidden=!editable||!peer;
    if(peer){
      put("available",v.available?"Take offline":"Restore link");
      $("virtual-send").hidden=!route;
      $("queue").disabled=!v.available;
    }
    if(!dragging)put("source-note",local?(editable?"Manual changes stop playback.":"Read-only Pi input."):
      peer?(route?"SIMULATED → Pi · "+route:"No SIMULATED transport"):
      "Radio endpoint only. No independent sensors.");
  }

  function pulse(key){
    if(motion.matches)return;
    $("car-"+key).animate([{opacity:.4},{opacity:1}],{duration:480,iterations:2});
  }
  function signal(a,b,simulated,received,positions){
    if(!positions[a] || !positions[b])return;
    pulse(received?b:a);
    const path=$("route");
    path.setAttribute("d","M"+positions[a]+" L"+positions[b]);
    path.setAttribute("stroke",simulated?"#bca1ff":"#45daff");
    path.style.strokeDasharray=simulated?"9 8":"24 6";
    path.getAnimations().forEach(animation=>animation.cancel());
    if(!motion.matches)path.animate([{opacity:1,strokeDashoffset:68},{opacity:0,strokeDashoffset:0}],1300);
  }
  function evidence(s,positions){
    const p=s.playback, h=s.history, packets=h.map(r=>packetEvidence(r,h,s.vehicles));
    const newest=packets[0];
    const remote=remoteHazard(s), a=s.last_remote_alert;
    let message=newest?elapsed(h[0].timestamp)+" · "+newest.label:"No pair traffic";
    const remoteKey=a && [a.node,a.seq,a.level,a.kind].join("-");
    if(previous){
      for(const row of packets.slice().reverse()){
        if(previous.has(row.key))continue;
        if(row.accepted)signal(row.from,row.to,row.simulated,true,positions);
        else if(row.rx)pulse(row.to);
        else if(row.sent)pulse(row.from);
      }
      if(a && lastRemote!==remoteKey){
        const sender=keys.find(k=>s.vehicles[k].node==="!"+a.node.toString(16).padStart(8,"0"));
        if(sender?.startsWith("V"))signal(sender,"A",true,true,positions);
      }
    }
    previous=new Set(packets.map(row=>row.key));
    lastRemote=remoteKey;
    let queued;
    for(const k of ["V2","V3"]){
      const last=s.vehicles[k].last;
      if(last && last.time>(queued?.time||0))queued={...last,k};
      if(last && lastSent[k]!==undefined && lastSent[k]!==last.time)pulse(k);
      lastSent[k]=last?.time||0;
    }
    const recentPeer=queued && (!newest || queued.time>Date.parse(h[0].timestamp)/1000);
    if(recentPeer)message=queued.k+" → Pi · SIMULATED "+queued.kind.toUpperCase()+" queued";
    if(a && (!newest || s.time-a.age_s>Date.parse(h[0].timestamp)/1000) && (!queued || s.time-a.age_s>=queued.time-.1))
      message=remote.origin+" · "+remote.detail.replace("Expired","HAZARD EXPIRED").replace("Cleared","HAZARD CLEARED");
    if(p.receipt && newest && p.receipt.test_id===h[0].test_id && !p.remote && !recentPeer)
      message+=" · "+(p.receipt.payload.level?"HAZARD EXPIRED":"HAZARD CLEARED");
    if(p.stage==="loss" && s.vehicles[p.vehicle].available===false)
      message=p.vehicle+" · SIMULATED communication unavailable";
    $("packet").parentElement.dataset.source=recentPeer?"SIMULATED":h[0]?.provenance||"";
    $("packet").parentElement.dataset.failed=["FAILED","TIMEOUT"].includes(h[0]?.outcome)||h[0]?.signature==="INVALID";
    put("packet",message);
    put("flow",recentPeer?"Queued":newest?.state||"Idle");
    put("validation",recentPeer && a && s.time-a.age_s>=queued.time-.1?"Pi · HMAC valid":newest?.signature||"—");
    put("warning",p.remote?"B · "+alertText(p.receipt.payload):remote.level?"Pi · "+remote.word:s.alert_pattern);
    if($("details").open){
      $("recent").replaceChildren(...s.events.slice().reverse().map(e=>el("p",elapsed(e.time)+" · "+e.text)));
      $("packets").replaceChildren(...packets.map((row,i)=>el("p",
        h[i].timestamp+" · "+h[i].provenance+" · "+row.label+" · ID "+row.id+
        (h[i].latency_ms==null?"":" · "+h[i].latency_ms+" ms"))));
    }
  }

  onState(s=>{
    current=s.running?s:null;
    const blocked=sensorBlock(s);
    $("playback").disabled=!!blocked;
    $("playback").hidden=!!blocked;
    if(!current){
      $("manual").hidden=$("virtual").hidden=true;
      $("inspector").hidden=true;
      road.classList.add("offline");
      for(const id of ["local","gap","incoming","outputs","sample","decision","flow","validation","warning","packet","stage","recent","packets"])put(id,"—");
      put("expected",blocked);
      $("review").hidden=true;
      previous=null;
      return;
    }
    $("inspector").hidden=false;
    road.classList.remove("offline");
    const p=s.playback, cm=rangeCm(s), remote=remoteHazard(s);
    route=["mesh","zigbee"].find(k=>s[k].simulated);
    playback(p);
    $("review").hidden=!p.supervise;
    for(const option of $("scene").options)option.disabled=!route && peerScenarios.includes(option.value);
    if(blocked)put("expected","Read-only · "+s.output_source+" sensors and outputs");
    const word=resolveState(s), tone=s.impact?colors[3]:cm===null?muted:colors[s.level];
    road.style.color=$("local").style.color=tone;
    put("local",cm===null && !s.impact?(s.sensor_fault?"SENSOR FAULT":"SENSOR UNAVAILABLE"):word);
    put("gap",cm===null?"—":cm+" cm");
    put("incoming",[remote.level?"Pi remote · "+remote.word:"",p.remote?"B · SIMULATED "+alertText(p.receipt.payload):""].filter(Boolean).join(" / ")||"Remote idle");
    $("incoming").style.color=colors[Math.max(remote.level,p.remote)]||muted;
    put("outputs",s.output_source==="DISABLED"?"Outputs disabled":s.output_source+" · LED "+(s.led?"on":"off")+" · Buzzer "+(s.buzzer?"on":"off"));
    put("sample",cm===null?s.sensor_status:cm+" cm");
    put("decision",word);
    const x=347-.38*(cm??300), obstacle=base+scale*(cm??300);
    const positions={A:[x,216],B:[618,94],V2:[185,338],V3:[465,338]};
    for(const k of keys){
      at("car-"+k,...positions[k]);
      $("car-"+k).classList.toggle("absent",s.vehicles[k].available===false);
    }
    color("A",tone);
    color("B",p.remote?colors[p.remote]:"#62d8ff");
    for(const k of ["V2","V3"])color(k,s.vehicles[k].available?"#b8a3ff":muted);
    road.classList.toggle("editable",!blocked);
    road.classList.toggle("unknown",cm===null);
    road.classList.toggle("impact",!!s.impact);
    if(!dragging){
      at("barrier",obstacle,216);
      if(cm!==null && !slider.matches(":active"))slider.value=cm;
    }
    $("measure").setAttribute("d","M"+(x+68)+" 257H"+(obstacle-12)+"m0 -5v10M"+(x+68)+" 252v10");
    $("sonar").style.transform="scale("+Math.min(1,(obstacle-x-14)/105)+",1)";
    inspect(s);
    evidence(s,positions);
  });

  function mapMode(active){
    $("maps").setAttribute("aria-pressed",active);
    $("road-view").setAttribute("aria-pressed",!active);
    if(!active){$("network-view").hidden=true;$("drive").hidden=false;}
  }
  $("maps").addEventListener("click",()=>mapMode(true));
  $("road-view").onclick=()=>mapMode(false);
  $("menu").onclick=()=>$("menu").setAttribute("aria-expanded",body.classList.toggle("menu-open"));
  const present=active=>{
    body.classList.toggle("presenting",active);
    put("present",active?"Exit presentation":"⛶ Present");
  };
  $("present").onclick=async()=>{
    const active=!body.classList.contains("presenting");
    present(active);
    try{
      if(active)await document.documentElement.requestFullscreen();
      else if(document.fullscreenElement)await document.exitFullscreen();
    }catch{ /* The expanded layout also works in a restricted kiosk. */ }
  };
  document.addEventListener("fullscreenchange",()=>present(!!document.fullscreenElement));
  document.addEventListener("keydown",e=>{if(e.key==="Escape")present(false);});
})();

"use strict";
(()=>{
  const map=L.map("map").setView([44.435,26.1],13), pins=L.layerGroup().addTo(map);
  let data, selected="A", editing, tiles;
  function show(geo){
    byId("diagram").hidden=geo;
    byId("map").hidden=!geo;
    put("map-info",geo?"Demo positions only · Offline coordinate grid until tiles load":"Architecture only · RF readiness requires independent reception");
    if(geo){
      map.invalidateSize();
      const bounds=Object.values(data?.vehicles||{}).map(v=>v.point).filter(Boolean);
      if(bounds.length) map.fitBounds(bounds,{maxZoom:14,padding:[30,30]});
    }
  }
  byId("geo").onclick=()=>show(true);
  byId("scheme").onclick=()=>show(false);
  byId("tiles").onclick=()=>{
    show(true);
    if(tiles)return;
    tiles=L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{
      attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
    }).on("tileerror",()=>put("map-info","Tiles unavailable · Offline grid"))
      .on("tileload",()=>put("map-info","Demo positions only")).addTo(map);

  };
  function choose(k){
    selected=k;
    if(data.vehicles[k].point) map.panTo(data.vehicles[k].point);
    render();
  }
  function render(){
    const {vehicles,pair}=data;
    pins.clearLayers();
    put("ports",["A","B"].map(k=>k+(pair.nodes[k]?" ready":" offline")).join(" · "));
    const fleet=byId("fleet");
    for(const [k,v] of Object.entries(vehicles)){
      const n=pair.nodes[k], virtual=v.radio==="SIMULATED";
      const events=pair.history.filter(r=>r.provenance==="USB" && [r.source,r.dest].includes(v.node));
      const rx=events.find(r=>r.dest===v.node && r.direction==="RX");
      const alert=events.find(r=>r.dest===v.node && r.signature==="VALID" && r.outcome==="RF VERIFIED");
      const level=virtual?v.last?.level:alert?.payload.level;
      const age=Date.now()/1000-(virtual?v.last?.time:Date.parse(alert?.timestamp)/1000);
      const active=age<(v.last?.radio==="zigbee"?2.5:12.5) && level;
      const button=byId("choose"+k)||el("button",k);
      if(!button.id){
        button.id="choose"+k;
        button.onclick=()=>choose(k);
        fleet.append(button);
      }
      button.className=k===selected?"btn-primary":"";
      if(v.point)L.marker(v.point,{icon:L.divIcon({className:"marker"+(active?" warning":""),html:k,iconSize:[36,36]})})
        .bindTooltip(k+" · "+v.source).on("click",()=>choose(k)).addTo(pins);
      if(k!==selected)continue;
      if(editing!==k){
        byId("alias").value=v.name;
        byId("position").value=v.source;
        byId("lat").value=v.source.startsWith("MAN")?v.point[0]:"";
        byId("lon").value=v.source.startsWith("MAN")?v.point[1]:"";
        editing=k;
      }
      byId("identity").replaceChildren(el("h2",v.name+" · "+v.model),el("b",v.radio+" · "+v.node),
        el("p",virtual?(v.available?"Available":"Offline"):(n?"USB protocol ready":"Disconnected")),
        el("p",v.source+" position "+(v.point?.map(x=>x.toFixed(5)).join(", ")||"")),
        el("p",virtual?(v.last?"Last SIMULATED send · "+v.last.kind+" · "+v.last.distance_cm+" cm · "+clockTime(v.last.time):"No scripted sends"):
          "Last RX · "+(rx?rx.timestamp+" · "+rx.outcome:"—")+" · RSSI "+(rx?.rssi??"—")+" · SNR "+(rx?.snr??"—")),
        el("p",virtual?"SIMULATED endpoint":"Last verified alert · "+(alert?"L"+level+" · HMAC valid · "+alert.timestamp:"—")),
        ...events.slice(0,2).map(r=>el("p",r.source+" → "+r.dest+" · "+r.outcome)));
    }
  }
  async function load(){
    const r=await api("/api/network/");
    if(r.ok){data=r.data;render();}
    else {put("identity","Network unavailable");pins.clearLayers();put("ports","Unknown");}
  }
  byId("save").onclick=async()=>{
    const r=await api("/api/network/","POST",{vehicle:selected,name:byId("alias").value,source:byId("position").value,
      lat:byId("lat").valueAsNumber,lon:byId("lon").valueAsNumber});
    if(!r.ok)return toast(r.data.error,true);
    await load();
    show(true);
  };
  repeat(load,2000);
})();

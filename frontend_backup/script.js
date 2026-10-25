(function(){
"use strict";

/* =========================================================
   SAMPLE DATA (placeholder only — no live ML in this prototype)
   ========================================================= */
const ROAD_IMG = "https://images.unsplash.com/photo-1515162816999-a0c47dc192f7?q=80&w=1200&auto=format&fit=crop";

const LOCATIONS = [
  { id:1, name:"MG Road", area:"Bengaluru", risk:"high", score:82, condition:"Pothole detected", conditionLevel:"high", updated:"Today, 10:42 AM", x:20, y:40, potholes:3, cracks:2, affected:12,
    ctx:{traffic:"High", weather:"Rain", time:"Night", roadType:"Urban Road"},
    why:["Significant road damage detected","Multiple damaged areas present","High traffic conditions","Reduced visibility conditions"],
    action:"Consider prioritizing this location for inspection or maintenance." },
  { id:2, name:"Outer Ring Road", area:"Hyderabad", risk:"med", score:54, condition:"Surface cracking", conditionLevel:"med", updated:"Today, 9:10 AM", x:58, y:18, potholes:1, cracks:4, affected:7,
    ctx:{traffic:"Medium", weather:"Cloudy", time:"Day", roadType:"Highway"},
    why:["Moderate surface cracking observed","Medium traffic conditions","No recent maintenance on record"],
    action:"Consider scheduling an inspection and monitoring the road condition." },
  { id:3, name:"Sector 62 Road", area:"Noida", risk:"low", score:21, condition:"Minor wear", conditionLevel:"low", updated:"Yesterday, 4:20 PM", x:74, y:60, potholes:0, cracks:1, affected:2,
    ctx:{traffic:"Low", weather:"Clear", time:"Day", roadType:"Residential Road"},
    why:["Road surface in acceptable condition","Low traffic conditions","Clear weather and daylight visibility"],
    action:"No immediate high-risk indicators require attention." },
  { id:4, name:"Old Mumbai-Pune Highway", area:"Pune", risk:"high", score:88, condition:"Multiple potholes", conditionLevel:"high", updated:"Today, 8:02 AM", x:12, y:70, potholes:5, cracks:2, affected:19,
    ctx:{traffic:"High", weather:"Rain", time:"Night", roadType:"Urban Road"},
    why:["Significant road damage detected","Multiple damaged areas present","High traffic conditions","Reduced visibility conditions"],
    action:"Consider prioritizing this location for inspection or maintenance." },
  { id:5, name:"Anna Salai", area:"Chennai", risk:"med", score:48, condition:"Pothole detected", conditionLevel:"med", updated:"Today, 11:15 AM", x:60, y:74, potholes:2, cracks:1, affected:6,
    ctx:{traffic:"High", weather:"Clear", time:"Day", roadType:"Intersection"},
    why:["Isolated pothole detected","High traffic conditions may accelerate wear"],
    action:"Consider scheduling an inspection and monitoring the road condition." },
  { id:6, name:"Rajpath", area:"New Delhi", risk:"low", score:16, condition:"Good condition", conditionLevel:"low", updated:"2 days ago", x:46, y:44, potholes:0, cracks:0, affected:0,
    ctx:{traffic:"Medium", weather:"Clear", time:"Day", roadType:"Highway"},
    why:["No significant damage detected","Weather and visibility conditions favorable"],
    action:"No immediate high-risk indicators require attention." },
  { id:7, name:"Sarjapur Road", area:"Bengaluru", risk:"med", score:57, condition:"Surface cracking", conditionLevel:"med", updated:"Today, 7:40 AM", x:34, y:24, potholes:1, cracks:3, affected:9,
    ctx:{traffic:"Medium", weather:"Fog", time:"Morning", roadType:"Rural Road"},
    why:["Moderate surface cracking observed","Reduced visibility from fog"],
    action:"Consider scheduling an inspection and monitoring the road condition." },
  { id:8, name:"NH 48 Bypass", area:"Gurugram", risk:"high", score:79, condition:"Multiple potholes", conditionLevel:"high", updated:"Yesterday, 6:55 PM", x:82, y:38, potholes:4, cracks:2, affected:15,
    ctx:{traffic:"High", weather:"Cloudy", time:"Evening", roadType:"Highway"},
    why:["Significant road damage detected","Multiple damaged areas present","High traffic conditions"],
    action:"Consider prioritizing this location for inspection or maintenance." }
];

const HISTORY = LOCATIONS.map((l,i)=>({
  date: l.updated.startsWith("Today") ? "Sep 14, 2026" : (l.updated.startsWith("Yesterday") ? "Sep 13, 2026" : "Sep 12, 2026"),
  name: l.name, area:l.area, condition:l.condition, risk:l.risk,
  status: i % 3 === 0 ? "pending" : "reviewed"
}));

/* =========================================================
   HELPERS
   ========================================================= */
const $ = (sel, root=document) => root.querySelector(sel);
const $$ = (sel, root=document) => Array.from(root.querySelectorAll(sel));

function riskLabel(r){ return r === "high" ? "High" : r === "med" ? "Medium" : "Low"; }
function riskColorClass(r){ return r; }

function showToast(msg, isError){
  const region = $("#toastRegion");
  const t = document.createElement("div");
  t.className = "toast" + (isError ? " error" : "");
  t.innerHTML = (isError
    ? '<svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="6.2" stroke="#fff" stroke-width="1.3"/><path d="M7 4v4" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/><circle cx="7" cy="9.6" r="0.7" fill="#fff"/></svg>'
    : '<svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="6.2" stroke="#fff" stroke-width="1.3"/><path d="M4.3 7.2l1.8 1.8 3.6-4" stroke="#fff" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    + '<span>' + msg + '</span>';
  region.appendChild(t);
  setTimeout(()=>{ t.style.opacity="0"; t.style.transition="opacity .2s ease"; setTimeout(()=>t.remove(),200); }, 3200);
}

/* =========================================================
   NAVIGATION
   ========================================================= */
const SCREEN_TITLES = { overview:"Overview", analyze:"Analyze Road", condition:"Road Condition", risk:"Risk Assessment", riskmap:"Risk Map", history:"History" };

function goTo(screenId){
  $$(".screen").forEach(s => s.classList.remove("is-active"));
  const target = $("#screen-" + screenId);
  if(target) target.classList.add("is-active");

  $$(".nav-item, .bottom-nav button").forEach(b=>{
    if(b.dataset.nav === screenId) b.setAttribute("aria-current","page");
    else b.removeAttribute("aria-current");
  });
  $("#crumbLabel").textContent = SCREEN_TITLES[screenId] || "RoadSafe";
  window.scrollTo({top:0, behavior:"smooth"});

  if(screenId === "risk") animateGauge();
}

$$("[data-nav]").forEach(el=>{
  el.addEventListener("click", ()=> goTo(el.dataset.nav));
});

/* Greeting based on time of day */
(function setGreeting(){
  const h = new Date().getHours();
  const g = h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
  $("#greetingText").textContent = g;
})();

/* =========================================================
   ROAD MAP SVG BACKGROUND (shared, generated once)
   ========================================================= */
function buildMapSVG(){
  return `
  <svg class="map-bg" viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
    <rect width="1000" height="620" fill="#F5F4F0"/>

    <!-- parks -->
    <path d="M-20,-20 L130,-20 L118,95 C 66,116 8,96 -20,64 Z" fill="#CFE7CB"/>
    <path d="M540,556 C 592,538 648,558 654,596 L 660,640 L 512,640 L 518,598 C 522,572 522,566 540,556 Z" fill="#CFE7CB"/>
    <path d="M905,-20 L1020,-20 L1020,120 C 986,140 948,132 928,100 C 908,68 900,20 905,-20 Z" fill="#CFE7CB" opacity="0.8"/>

    <!-- water -->
    <path d="M798,468 C 852,446 928,456 962,500 C 996,546 976,594 922,606 C 868,618 812,594 795,556 C 782,528 778,486 798,468 Z" fill="#AEDBF0"/>

    <!-- rail / expressway -->
    <g fill="none" stroke="#B9C2CC" stroke-width="13" stroke-linecap="round">
      <path d="M-20,608 C 140,478 240,382 372,158 S 470,-4 508,-24"/>
    </g>
    <g fill="none" stroke="#ffffff" stroke-width="2" stroke-dasharray="3 7" opacity="0.9">
      <path d="M-20,608 C 140,478 240,382 372,158 S 470,-4 508,-24"/>
    </g>

    <!-- local streets: casing then white centerline -->
    <g fill="none" stroke="#E1DFD8" stroke-width="7" stroke-linecap="round">
      <path d="M-20,70 C 200,58 420,92 650,74 S 900,52 1020,66"/>
      <path d="M-20,152 C 250,140 500,168 750,150 S 950,128 1020,144"/>
      <path d="M-20,262 C 220,250 430,278 700,258 S 900,238 1020,254"/>
      <path d="M-20,472 C 240,460 480,488 760,468 S 950,448 1020,464"/>
      <path d="M-20,556 C 230,544 470,572 740,552 S 950,534 1020,550"/>
      <path d="M92,-20 C 104,150 68,300 96,472 S 78,562 90,640"/>
      <path d="M232,-20 C 244,150 208,300 236,472 S 218,562 230,640"/>
      <path d="M596,-20 C 608,150 574,300 602,472 S 586,562 598,640"/>
      <path d="M764,-20 C 776,150 742,300 770,472 S 752,562 764,640"/>
      <path d="M912,-20 C 922,150 890,300 916,472 S 900,562 910,640"/>
      <path d="M52,300 L344,176"/>
      <path d="M662,344 L 872,220"/>
    </g>
    <g fill="none" stroke="#ffffff" stroke-width="3" stroke-linecap="round">
      <path d="M-20,70 C 200,58 420,92 650,74 S 900,52 1020,66"/>
      <path d="M-20,152 C 250,140 500,168 750,150 S 950,128 1020,144"/>
      <path d="M-20,262 C 220,250 430,278 700,258 S 900,238 1020,254"/>
      <path d="M-20,472 C 240,460 480,488 760,468 S 950,448 1020,464"/>
      <path d="M-20,556 C 230,544 470,572 740,552 S 950,534 1020,550"/>
      <path d="M92,-20 C 104,150 68,300 96,472 S 78,562 90,640"/>
      <path d="M232,-20 C 244,150 208,300 236,472 S 218,562 230,640"/>
      <path d="M596,-20 C 608,150 574,300 602,472 S 586,562 598,640"/>
      <path d="M764,-20 C 776,150 742,300 770,472 S 752,562 764,640"/>
      <path d="M912,-20 C 922,150 890,300 916,472 S 900,562 910,640"/>
      <path d="M52,300 L344,176"/>
      <path d="M662,344 L 872,220"/>
    </g>

    <!-- arterial / highlighted main roads -->
    <g fill="none" stroke="#F3DFA0" stroke-width="17" stroke-linecap="round" stroke-linejoin="round">
      <path d="M120,42 C 300,164 480,302 620,432 S 850,562 980,602"/>
      <path d="M-20,332 C 250,302 500,352 750,316 S 950,290 1020,302"/>
    </g>
    <g fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" opacity="0.95">
      <path d="M120,42 C 300,164 480,302 620,432 S 850,562 980,602"/>
      <path d="M-20,332 C 250,302 500,352 750,316 S 950,290 1020,302"/>
    </g>

    <!-- neighborhood / area labels -->
    <g font-family="Inter, sans-serif" fill="#5F6368">
      <text x="150" y="112" font-size="13" font-weight="700" letter-spacing="0.5">RIVERSIDE COLONY</text>
      <text x="392" y="150" font-size="13" font-weight="700" letter-spacing="0.5">MARKET WARD</text>
      <text x="700" y="255" font-size="13" font-weight="700" letter-spacing="0.5">STATION ROAD AREA</text>
      <text x="798" y="452" font-size="12" font-weight="700" letter-spacing="0.5" fill="#3B7A94">LAKEVIEW PARK</text>
      <text x="150" y="500" font-size="13" font-weight="700" letter-spacing="0.5">OLD TOWN</text>
      <text x="560" y="418" font-size="16" font-weight="700" fill="#202124">CIVIC CENTER</text>
    </g>
  </svg>`;
}
$("#overviewMap").insertAdjacentHTML("afterbegin", buildMapSVG());
$("#riskMap").insertAdjacentHTML("afterbegin", buildMapSVG());
$("#pickerMap").insertAdjacentHTML("afterbegin", buildMapSVG());

/* =========================================================
   MARKERS + POPOVER (overview map)
   ========================================================= */
function pinSVG(){
  return '<svg width="22" height="22" viewBox="0 0 22 22" fill="none" class="pin-icon"><circle cx="11" cy="9" r="3" fill="#fff"/></svg>';
}

const RISK_HEX = { low:"#16A34A", med:"#D97706", high:"#DC2626" };

function renderMarkers(container, locations, onSelect){
  locations.forEach(loc=>{
    const b = document.createElement("button");
    b.className = "marker " + riskColorClass(loc.risk);
    b.style.left = loc.x + "%";
    b.style.top = loc.y + "%";
    b.setAttribute("aria-label", loc.name + ", " + riskLabel(loc.risk) + " risk");
    b.innerHTML = '<span class="pin"></span>';
    // Set color inline as well as via class, so markers always render
    // red / amber / green regardless of any CSS cascade issues.
    const pin = b.querySelector(".pin");
    pin.style.background = "var(--risk-" + loc.risk + ", " + RISK_HEX[loc.risk] + ")";
    pin.style.borderColor = "#fff";
    b.addEventListener("click", (e)=>{ e.stopPropagation(); onSelect(loc, b); });
    container.appendChild(b);
  });
}

function buildPopover(loc){
  const pop = document.createElement("div");
  pop.className = "map-popover";
  pop.innerHTML = `
    <button class="map-popover-close" aria-label="Close">
      <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M3 3l8 8M11 3l-8 8" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
    </button>
    <div class="pop-field"><span class="label">Location</span><div class="val">${loc.name}</div><div class="caption">${loc.area}</div></div>
    <div class="pop-field"><span class="label">Risk level</span><div><span class="status-chip ${loc.risk}"><span class="dot"></span>${riskLabel(loc.risk)}</span></div></div>
    <div class="pop-field"><span class="label">Road condition</span><div class="val">${loc.condition}</div></div>
    <div class="pop-field"><span class="label">Last updated</span><div class="val">${loc.updated}</div></div>
    <button class="btn btn-primary btn-sm btn-block" data-view-details="${loc.id}">View Details</button>
  `;
  return pop;
}

function wireMapWithPopover(mapContainer, locations){
  let activePop = null, activeMarker = null;
  renderMarkers(mapContainer, locations, (loc, markerEl)=>{
    if(activePop) activePop.remove();
    if(activeMarker) activeMarker.classList.remove("is-selected");
    const pop = buildPopover(loc);
    mapContainer.appendChild(pop);
    // position popover near marker, keep inside frame
    const left = Math.min(Math.max(loc.x, 14), 78);
    pop.style.left = left + "%";
    pop.style.top = Math.max(loc.y - 6, 4) + "%";
    pop.style.transform = loc.x > 65 ? "translate(-100%, -6%)" : "translate(4%, -6%)";
    requestAnimationFrame(()=> pop.classList.add("is-open"));
    activePop = pop; activeMarker = markerEl; markerEl.classList.add("is-selected");

    pop.querySelector(".map-popover-close").addEventListener("click", ()=>{ pop.remove(); markerEl.classList.remove("is-selected"); activePop=null; });
    pop.querySelector("[data-view-details]").addEventListener("click", ()=>{
      openRiskForLocation(loc);
    });
  });
  mapContainer.addEventListener("click", ()=>{ if(activePop){ activePop.remove(); if(activeMarker) activeMarker.classList.remove("is-selected"); activePop=null; } });
}

wireMapWithPopover($("#overviewMap"), LOCATIONS);

/* =========================================================
   RISK MAP (with filters)
   ========================================================= */
const riskMapEl = $("#riskMap");
let riskMapMarkersLayer = null;
const filters = { risk:"all", condition:"all", time:"all", type:"all" };

function renderRiskMap(){
  $$(".marker, .map-popover", riskMapEl).forEach(el=>el.remove());
  const filtered = LOCATIONS.filter(l=>{
    if(filters.risk !== "all" && l.risk !== filters.risk) return false;
    if(filters.type !== "all" && l.ctx.roadType !== filters.type) return false;
    if(filters.condition !== "all"){
      const c = l.condition.toLowerCase();
      if(filters.condition === "Pothole" && !c.includes("pothole")) return false;
      if(filters.condition === "Crack" && !c.includes("crack")) return false;
      if(filters.condition === "Other" && (c.includes("pothole") || c.includes("crack"))) return false;
    }
    return true;
  });
  wireMapWithPopover(riskMapEl, filtered);
  $("#riskmapCount").textContent = filtered.length + (filtered.length === 1 ? " location" : " locations");
}
renderRiskMap();

$$(".filter-options").forEach(group=>{
  const key = group.dataset.filter;
  group.addEventListener("click", (e)=>{
    const btn = e.target.closest(".filter-opt");
    if(!btn) return;
    $$(".filter-opt", group).forEach(b=>b.classList.remove("is-active"));
    btn.classList.add("is-active");
    filters[key] = btn.dataset.val;
    renderRiskMap();
  });
});
$("#resetFiltersBtn").addEventListener("click", ()=>{
  Object.keys(filters).forEach(k=>filters[k]="all");
  $$(".filter-options").forEach(group=>{
    $$(".filter-opt", group).forEach((b,i)=>b.classList.toggle("is-active", i===0));
  });
  renderRiskMap();
  showToast("Filters reset");
});

/* =========================================================
   ANALYZE ROAD — image upload
   ========================================================= */
const dropzone = $("#dropzone"), fileInput = $("#fileInput"), uploadPreview = $("#uploadPreview");
let uploadedFile = null;

dropzone.addEventListener("click", ()=> fileInput.click());
dropzone.addEventListener("keydown", e=>{ if(e.key==="Enter" || e.key===" "){ e.preventDefault(); fileInput.click(); } });
["dragover","dragenter"].forEach(evt=> dropzone.addEventListener(evt, e=>{ e.preventDefault(); dropzone.classList.add("is-dragover"); }));
["dragleave","drop"].forEach(evt=> dropzone.addEventListener(evt, e=>{ e.preventDefault(); dropzone.classList.remove("is-dragover"); }));
dropzone.addEventListener("drop", e=>{
  const f = e.dataTransfer.files[0];
  if(f) handleFile(f);
});
fileInput.addEventListener("change", e=>{
  const f = e.target.files[0];
  if(f) handleFile(f);
});

function handleFile(file){
  if(!/image\/(jpeg|jpg|png)/.test(file.type)){
    showToast("Unable to load the image — please use JPG or PNG", true);
    return;
  }
  uploadedFile = file;
  const url = URL.createObjectURL(file);
  const img = new Image();
  img.onload = ()=>{
    $("#fileDims").textContent = img.naturalWidth + " × " + img.naturalHeight + " px";
  };
  img.src = url;
  $("#previewImg").src = url;
  $("#fileName").textContent = file.name;
  dropzone.style.display = "none";
  uploadPreview.classList.add("is-active");
  showToast("Image uploaded");
}

$("#removeImgBtn").addEventListener("click", ()=>{
  uploadedFile = null;
  fileInput.value = "";
  uploadPreview.classList.remove("is-active");
  dropzone.style.display = "";
});

/* =========================================================
   ANALYZE ROAD — location picker
   ========================================================= */
let selectedLocation = null; // {name, area, x, y}
const pickerOverlay = $("#pickerOverlay"), pickerMap = $("#pickerMap");
let pendingPickerPoint = null;

function openModal(el){ el.classList.add("is-open"); }
function closeModal(el){ el.classList.remove("is-open"); }

$("#useMapBtn").addEventListener("click", ()=>{
  openModal(pickerOverlay);
  buildPickerQuickList();
});
$("#pickerClose").addEventListener("click", ()=> closeModal(pickerOverlay));
pickerOverlay.addEventListener("click", e=>{ if(e.target === pickerOverlay) closeModal(pickerOverlay); });

function buildPickerQuickList(){
  const list = $("#pickerQuickList");
  list.innerHTML = "";
  LOCATIONS.forEach(loc=>{
    const c = document.createElement("button");
    c.type="button"; c.className="chip-option";
    c.textContent = loc.name;
    c.addEventListener("click", ()=>{
      pendingPickerPoint = { name: loc.name, area: loc.area, x: loc.x, y: loc.y };
      highlightPickerPoint();
    });
    list.appendChild(c);
  });
}

function highlightPickerPoint(){
  $$(".marker", pickerMap).forEach(m=>m.remove());
  if(!pendingPickerPoint) return;
  const b = document.createElement("button");
  b.className = "marker med";
  b.style.left = pendingPickerPoint.x + "%";
  b.style.top = pendingPickerPoint.y + "%";
  b.innerHTML = '<span class="pin"></span>';
  pickerMap.appendChild(b);
}

pickerMap.addEventListener("click", e=>{
  const rect = pickerMap.getBoundingClientRect();
  const x = ((e.clientX - rect.left) / rect.width) * 100;
  const y = ((e.clientY - rect.top) / rect.height) * 100;
  // find nearest sample location for a realistic label, else custom
  let nearest = null, best = Infinity;
  LOCATIONS.forEach(loc=>{
    const d = Math.hypot(loc.x - x, loc.y - y);
    if(d < best){ best = d; nearest = loc; }
  });
  if(nearest && best < 6){
    pendingPickerPoint = { name: nearest.name, area: nearest.area, x, y };
  } else {
    pendingPickerPoint = { name: "Custom location", area: "Marked on map — Sector " + (Math.floor(x/10)+1), x, y };
  }
  highlightPickerPoint();
});

$("#pickerConfirm").addEventListener("click", ()=>{
  if(!pendingPickerPoint){
    showToast("Click the map to place a marker first", true);
    return;
  }
  selectedLocation = pendingPickerPoint;
  $("#locRoad").textContent = selectedLocation.name;
  $("#locArea").textContent = selectedLocation.area;
  $("#locDisplay").classList.add("has-value");
  closeModal(pickerOverlay);
  showToast("Location selected");
});

/* =========================================================
   ANALYZE ROAD — form controls
   ========================================================= */
let formState = { traffic:"Medium", weather:"Clear", time:"Current Time", roadType:"Urban Road", clockValue:"" };

$("#trafficSeg").addEventListener("click", e=>{
  const btn = e.target.closest("button"); if(!btn) return;
  $$("button", e.currentTarget).forEach(b=>b.classList.remove("is-active"));
  btn.classList.add("is-active");
  formState.traffic = btn.dataset.val;
});
$("#weatherGroup").addEventListener("click", e=>{
  const btn = e.target.closest("button"); if(!btn) return;
  $$("button", e.currentTarget).forEach(b=>b.classList.remove("is-active"));
  btn.classList.add("is-active");
  formState.weather = btn.dataset.val;
});
$("#roadTypeSelect").addEventListener("change", e=> formState.roadType = e.target.value);

const curTimeBtn = $("#curTimeBtn"), selTimeBtn = $("#selTimeBtn"), timeInput = $("#timeInput");
curTimeBtn.addEventListener("click", ()=>{
  curTimeBtn.classList.add("is-active"); selTimeBtn.classList.remove("is-active");
  timeInput.classList.remove("is-visible");
  formState.time = "Current Time";
});
selTimeBtn.addEventListener("click", ()=>{
  selTimeBtn.classList.add("is-active"); curTimeBtn.classList.remove("is-active");
  timeInput.classList.add("is-visible");
  formState.time = "Select Time";
});
timeInput.addEventListener("change", e=> formState.clockValue = e.target.value);

$("#cancelAnalyzeBtn").addEventListener("click", ()=> goTo("overview"));

/* =========================================================
   ANALYZE → CONDITION → RISK pipeline
   ========================================================= */
function timeOfDayLabel(){
  if(formState.time === "Current Time"){
    const h = new Date().getHours();
    return h < 6 ? "Night" : h < 12 ? "Morning" : h < 18 ? "Day" : h < 21 ? "Evening" : "Night";
  }
  const h = parseInt((formState.clockValue || "18:30").split(":")[0], 10);
  return h < 6 ? "Night" : h < 12 ? "Morning" : h < 18 ? "Day" : h < 21 ? "Evening" : "Night";
}

function computeRiskScore(conditionScore){
  let score = conditionScore;
  score += formState.traffic === "High" ? 10 : formState.traffic === "Medium" ? 4 : -4;
  score += (formState.weather === "Rain" || formState.weather === "Fog") ? 8 : 0;
  const tod = timeOfDayLabel();
  score += (tod === "Night") ? 8 : (tod === "Evening") ? 3 : 0;
  return Math.max(4, Math.min(97, Math.round(score)));
}

let currentResult = null;

$("#analyzeBtn").addEventListener("click", ()=>{
  if(!uploadedFile){ showToast("No image selected", true); return; }
  if(!selectedLocation){ showToast("Please select a location", true); return; }

  const btn = $("#analyzeBtn");
  const originalLabel = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Analyzing road image…";

  setTimeout(()=>{
    btn.disabled = false;
    btn.textContent = originalLabel;

    // Deterministic sample "detection" result for the prototype
    const conditionData = { potholes:3, cracks:2, affected:12, level:"high", label:"High" };
    const baseScore = 62; // condition-derived baseline
    const score = computeRiskScore(baseScore);
    const risk = score >= 65 ? "high" : score >= 35 ? "med" : "low";

    currentResult = {
      name: selectedLocation.name,
      area: selectedLocation.area,
      image: $("#previewImg").src,
      condition: conditionData,
      score, risk,
      ctx: { traffic: formState.traffic, weather: formState.weather, time: timeOfDayLabel(), roadType: formState.roadType }
    };

    showToast("Analysis complete");
    populateConditionScreen(currentResult);
    goTo("condition");
  }, 1200);
});

function populateConditionScreen(result){
  $("#conditionImg").src = result.image;
  $("#potholeCount").textContent = result.condition.potholes;
  $("#crackCount").textContent = result.condition.cracks;
  $("#affectedPct").textContent = result.condition.affected + "%";
  const badge = $("#conditionBadge");
  badge.className = "condition-badge " + result.condition.level;
  badge.textContent = result.condition.label;
  requestAnimationFrame(()=> $("#affectedBar").style.width = Math.min(result.condition.affected*4, 100) + "%");
}

function whyPointsFor(result){
  const pts = [];
  if(result.condition.level === "high") pts.push("Significant road damage detected");
  if(result.condition.potholes > 1) pts.push("Multiple damaged areas present");
  if(result.ctx.traffic === "High") pts.push("High traffic conditions");
  if(result.ctx.weather === "Rain" || result.ctx.weather === "Fog") pts.push("Reduced visibility conditions");
  if(result.ctx.time === "Night") pts.push("Low-light conditions increase risk");
  if(pts.length === 0) pts.push("No significant risk indicators detected");
  return pts;
}
function actionFor(risk){
  if(risk === "high") return "Consider prioritizing this location for inspection or maintenance.";
  if(risk === "med") return "Consider scheduling an inspection and monitoring the road condition.";
  return "No immediate high-risk indicators require attention.";
}

function riskIconSVG(risk){
  const color = risk === "high" ? "var(--risk-high)" : risk === "med" ? "var(--risk-med)" : "var(--risk-low)";
  return `<circle cx="17" cy="17" r="15" fill="none" stroke="${color}" stroke-width="2.4"/><path d="M17 9v10" stroke="${color}" stroke-width="2.6" stroke-linecap="round"/><circle cx="17" cy="23.6" r="1.6" fill="${color}"/>`;
}
function actionIconSVG(risk){
  const color = risk === "high" ? "var(--risk-high)" : risk === "med" ? "var(--risk-med)" : "var(--risk-low)";
  return `<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M10 2.5l7.5 13.5H2.5L10 2.5z" stroke="${color}" stroke-width="1.6" stroke-linejoin="round"/><path d="M10 8v3.5" stroke="${color}" stroke-width="1.6" stroke-linecap="round"/><circle cx="10" cy="13.6" r="1" fill="${color}"/></svg>`;
}

function populateRiskScreen(result){
  const risk = result.risk;
  $("#riskHero").className = "risk-hero " + risk;
  $("#gaugeScore").textContent = "0";
  $("#gaugeFill").setAttribute("data-target", result.score);
  $("#gaugeFill").className = "gauge-fill " + risk;

  $("#riskStatus").className = "risk-status " + risk;
  $("#riskStatusIcon").innerHTML = riskIconSVG(risk);
  $("#riskStatusText").textContent = riskLabel(risk).toUpperCase() + " RISK";
  $("#riskStatusNote").textContent =
    risk === "high" ? "This location shows a strong combination of road damage and conditions associated with higher accident risk."
    : risk === "med" ? "This location shows some conditions worth monitoring. Risk is moderate but not immediately critical."
    : "This location currently shows no strong indicators of elevated accident risk.";

  $("#riCondition").textContent = result.condition.label;
  $("#riTraffic").textContent = result.ctx.traffic;
  $("#riWeather").textContent = result.ctx.weather;
  $("#riTime").textContent = result.ctx.time;
  $("#riType").textContent = result.ctx.roadType.replace(" Road","");

  const whyList = $("#whyList");
  whyList.innerHTML = "";
  whyPointsFor(result).forEach(p=>{
    const li = document.createElement("li");
    li.innerHTML = `<svg width="15" height="15" viewBox="0 0 15 15" fill="none"><circle cx="7.5" cy="7.5" r="6.5" stroke="var(--ink-faint)" stroke-width="1.2"/><path d="M4.8 7.6l1.8 1.8 3.6-4" stroke="var(--ink-soft)" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg><span>${p}</span>`;
    whyList.appendChild(li);
  });

  const actionPanel = $("#actionPanel");
  actionPanel.className = "action-panel " + risk;
  $("#actionIcon").innerHTML = actionIconSVG(risk);
  $("#actionText").textContent = actionFor(risk);
}

function animateGauge(){
  const fill = $("#gaugeFill");
  const target = parseFloat(fill.getAttribute("data-target") || "0");
  const r = 68, c = 2 * Math.PI * r;
  fill.style.strokeDasharray = c;
  fill.style.strokeDashoffset = c;
  requestAnimationFrame(()=>{
    const offset = c - (target/100) * c;
    fill.style.strokeDashoffset = offset;
  });
  // animate number
  const scoreEl = $("#gaugeScore");
  let cur = 0;
  const step = ()=>{
    cur += Math.max(1, Math.round((target-cur)/6));
    if(cur >= target){ scoreEl.textContent = Math.round(target); return; }
    scoreEl.textContent = cur;
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// "View Risk Assessment" from Condition screen
document.querySelectorAll('[data-nav="risk"]').forEach(btn=>{
  btn.addEventListener("click", ()=>{
    if(currentResult){ populateRiskScreen(currentResult); }
  });
});

/* Jump straight from a map marker "View Details" to a fully-populated risk screen */
function openRiskForLocation(loc){
  const result = {
    name: loc.name, area: loc.area, image: ROAD_IMG,
    condition: { potholes: loc.potholes, cracks: loc.cracks, affected: loc.affected, level: loc.conditionLevel, label: riskLabel(loc.conditionLevel==="high"?"high":loc.conditionLevel==="med"?"med":"low") },
    score: loc.score, risk: loc.risk, ctx: loc.ctx
  };
  currentResult = result;
  populateConditionScreen(result);
  populateRiskScreen(result);
  goTo("risk");
}

/* =========================================================
   LIGHTBOX (zoom)
   ========================================================= */
const lightbox = $("#lightbox");
$("#conditionImg").addEventListener("click", ()=>{
  $("#lightboxImg").src = $("#conditionImg").src;
  openModal(lightbox);
});
$("#zoomHint").addEventListener("click", ()=>{
  $("#lightboxImg").src = $("#conditionImg").src;
  openModal(lightbox);
});
$("#lightboxClose").addEventListener("click", ()=> closeModal(lightbox));
lightbox.addEventListener("click", e=>{ if(e.target === lightbox) closeModal(lightbox); });

/* =========================================================
   DARK MODE
   ========================================================= */
const htmlEl = document.documentElement;
const SUN_ICON = '<circle cx="8" cy="8" r="3.2" stroke="currentColor" stroke-width="1.4"/><g stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><path d="M8 1.3v1.6M8 13.1v1.6M1.3 8h1.6M13.1 8h1.6M3.3 3.3l1.2 1.2M11.5 11.5l1.2 1.2M12.7 3.3l-1.2 1.2M4.5 11.5l-1.2 1.2"/></g>';
const MOON_ICON = '<path d="M13.2 9.8A5.6 5.6 0 016.2 2.8a5.6 5.6 0 106.9 7z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/>';

function applyTheme(theme){
  htmlEl.setAttribute("data-theme", theme);
  $("#themeIcon").innerHTML = theme === "dark" ? MOON_ICON : SUN_ICON;
  $("#themeToggleBtn").setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
  try{ localStorage.setItem("roadsafe-theme", theme); }catch(e){}
}
let savedTheme = "light";
try{ savedTheme = localStorage.getItem("roadsafe-theme") || "light"; }catch(e){}
applyTheme(savedTheme);

$("#themeToggleBtn").addEventListener("click", ()=>{
  const next = htmlEl.getAttribute("data-theme") === "dark" ? "light" : "dark";
  applyTheme(next);
  showToast(next === "dark" ? "Dark mode on" : "Light mode on");
});

/* =========================================================
   PROFILE MODAL
   ========================================================= */
const profileOverlay = $("#profileOverlay");
function openProfile(){ openModal(profileOverlay); }
$("#sidebarProfileBtn").addEventListener("click", openProfile);
$("#sidebarSettingsBtn").addEventListener("click", openProfile);
$("#topbarProfileBtn").addEventListener("click", openProfile);
$("#profileClose").addEventListener("click", ()=> closeModal(profileOverlay));
profileOverlay.addEventListener("click", e=>{ if(e.target === profileOverlay) closeModal(profileOverlay); });
$("#profileSignOutBtn").addEventListener("click", ()=>{
  closeModal(profileOverlay);
  showToast("Signed out (demo)");
});

document.addEventListener("keydown", e=>{
  if(e.key === "Escape"){ closeModal(lightbox); closeModal(pickerOverlay); closeModal(profileOverlay); }
});

/* =========================================================
   HISTORY TABLE
   ========================================================= */
let historySort = { key:"date", dir:1 };
let historyRiskFilterVal = "all";
let historySearchVal = "";

function renderHistory(){
  const tbody = $("#historyBody");
  let rows = HISTORY.filter(r=>{
    if(historyRiskFilterVal !== "all" && r.risk !== historyRiskFilterVal) return false;
    if(historySearchVal){
      const q = historySearchVal.toLowerCase();
      if(!r.name.toLowerCase().includes(q) && !r.area.toLowerCase().includes(q)) return false;
    }
    return true;
  });
  rows = rows.slice().sort((a,b)=>{
    let av=a[historySort.key], bv=b[historySort.key];
    if(historySort.key === "risk"){ const order={low:0,med:1,high:2}; av=order[a.risk]; bv=order[b.risk]; }
    if(av < bv) return -1*historySort.dir;
    if(av > bv) return 1*historySort.dir;
    return 0;
  });

  if(rows.length === 0){
    tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state">
      <svg width="34" height="34" viewBox="0 0 34 34" fill="none"><circle cx="17" cy="17" r="14" stroke="currentColor" stroke-width="1.4"/><path d="M12 17h10M17 12v10" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
      <div class="body">No analyses match your search or filters.</div>
    </div></td></tr>`;
    return;
  }

  tbody.innerHTML = rows.map(r=>`
    <tr>
      <td>${r.date}</td>
      <td><div style="font-weight:600;">${r.name}</div><div class="caption">${r.area}</div></td>
      <td><img class="thumb" src="${ROAD_IMG}" alt=""></td>
      <td>${r.condition}</td>
      <td><span class="status-chip ${r.risk}"><span class="dot"></span>${riskLabel(r.risk)}</span></td>
      <td><span class="status-pill ${r.status}">${r.status === "reviewed" ? "Reviewed" : "Pending"}</span></td>
      <td><button class="btn btn-ghost btn-sm" data-view="${r.name}">View</button></td>
    </tr>
  `).join("");

  $$("[data-view]", tbody).forEach(btn=>{
    btn.addEventListener("click", ()=>{
      const loc = LOCATIONS.find(l=>l.name === btn.dataset.view);
      if(loc) openRiskForLocation(loc);
    });
  });
}
renderHistory();

$("#historySearch").addEventListener("input", e=>{ historySearchVal = e.target.value; renderHistory(); });
$("#historyRiskFilter").addEventListener("change", e=>{ historyRiskFilterVal = e.target.value; renderHistory(); });
$$("thead th[data-sort]").forEach(th=>{
  th.addEventListener("click", ()=>{
    const key = th.dataset.sort;
    if(historySort.key === key) historySort.dir *= -1; else { historySort.key = key; historySort.dir = 1; }
    renderHistory();
  });
});

/* Initialize condition/risk screens with a sample so they're never blank if visited directly */
openRiskForLocationSampleInit();
function openRiskForLocationSampleInit(){
  const loc = LOCATIONS[0];
  const result = {
    name: loc.name, area: loc.area, image: ROAD_IMG,
    condition: { potholes: loc.potholes, cracks: loc.cracks, affected: loc.affected, level: loc.conditionLevel, label: "High" },
    score: loc.score, risk: loc.risk, ctx: loc.ctx
  };
  currentResult = result;
  populateConditionScreen(result);
  populateRiskScreen(result);
}

})();

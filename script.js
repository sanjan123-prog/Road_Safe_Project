(function(){
"use strict";

/* =========================================================
   ROADSAFE APPLICATION LOGIC
   Preserves existing UI structure, styles, and interactions
   while connecting to live FastAPI backend & ML pipelines.
   ========================================================= */

const API = window.RoadSafeAPI || null;
const ROAD_FALLBACK_IMG = "https://images.unsplash.com/photo-1515162816999-a0c47dc192f7?q=80&w=1200&auto=format&fit=crop";

// Dynamic state arrays
let LOCATIONS = [];
let HISTORY = [];
let currentResult = null;
let uploadedFile = null;
let selectedLocation = null;
let pendingPickerPoint = null;

const formState = {
  traffic: "Medium",
  weather: "Clear",
  time: "Current Time",
  roadType: "Urban Road",
  clockValue: ""
};

/* =========================================================
   HELPERS & TOAST
   ========================================================= */
const $ = (sel, root=document) => root.querySelector(sel);
const $$ = (sel, root=document) => Array.from(root.querySelectorAll(sel));

function riskLabel(r){
  return r === "high" ? "High" : r === "med" ? "Medium" : "Low";
}
function riskColorClass(r){ return r; }

function showToast(msg, isError, duration=3500){
  const region = $("#toastRegion");
  if(!region) return;
  const t = document.createElement("div");
  t.className = "toast" + (isError ? " error" : "");
  t.innerHTML = (isError
    ? '<svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="6.2" stroke="#fff" stroke-width="1.3"/><path d="M7 4v4" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/><circle cx="7" cy="9.6" r="0.7" fill="#fff"/></svg>'
    : '<svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="6.2" stroke="#fff" stroke-width="1.3"/><path d="M4.3 7.2l1.8 1.8 3.6-4" stroke="#fff" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    + '<span>' + msg + '</span>';
  region.appendChild(t);
  setTimeout(()=>{
    t.style.opacity = "0";
    t.style.transition = "opacity .25s ease";
    setTimeout(()=> t.remove(), 250);
  }, duration);
}

function openModal(el){ if(el) el.classList.add("is-open"); }
function closeModal(el){ if(el) el.classList.remove("is-open"); }

/* =========================================================
   NAVIGATION
   ========================================================= */
const SCREEN_TITLES = {
  overview: "Overview",
  analyze: "Analyze Road",
  condition: "Road Condition",
  risk: "Risk Assessment",
  riskmap: "Risk Map",
  history: "History"
};

function goTo(screenId){
  $$(".screen").forEach(s => s.classList.remove("is-active"));
  const target = $("#screen-" + screenId);
  if(target) target.classList.add("is-active");

  $$(".nav-item, .bottom-nav button").forEach(b=>{
    if(b.dataset.nav === screenId) b.setAttribute("aria-current","page");
    else b.removeAttribute("aria-current");
  });
  const crumb = $("#crumbLabel");
  if(crumb) crumb.textContent = SCREEN_TITLES[screenId] || "RoadSafe";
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
  const el = $("#greetingText");
  if(el) el.textContent = g;
})();

/* =========================================================
   MAP BACKGROUND SVG
   ========================================================= */
function buildMapSVG(){
  return `
  <svg class="map-bg" viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
    <rect width="1000" height="620" fill="#F5F4F0"/>
    <path d="M-20,-20 L130,-20 L118,95 C 66,116 8,96 -20,64 Z" fill="#CFE7CB"/>
    <path d="M540,556 C 592,538 648,558 654,596 L 660,640 L 512,640 L 518,598 C 522,572 522,566 540,556 Z" fill="#CFE7CB"/>
    <path d="M905,-20 L1020,-20 L1020,120 C 986,140 948,132 928,100 C 908,68 900,20 905,-20 Z" fill="#CFE7CB" opacity="0.8"/>
    <path d="M798,468 C 852,446 928,456 962,500 C 996,546 976,594 922,606 C 868,618 812,594 795,556 C 782,528 778,486 798,468 Z" fill="#AEDBF0"/>
    <g fill="none" stroke="#B9C2CC" stroke-width="13" stroke-linecap="round">
      <path d="M-20,608 C 140,478 240,382 372,158 S 470,-4 508,-24"/>
    </g>
    <g fill="none" stroke="#ffffff" stroke-width="2" stroke-dasharray="3 7" opacity="0.9">
      <path d="M-20,608 C 140,478 240,382 372,158 S 470,-4 508,-24"/>
    </g>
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
    <g fill="none" stroke="#F3DFA0" stroke-width="17" stroke-linecap="round" stroke-linejoin="round">
      <path d="M120,42 C 300,164 480,302 620,432 S 850,562 980,602"/>
      <path d="M-20,332 C 250,302 500,352 750,316 S 950,290 1020,302"/>
    </g>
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
   MARKERS + POPOVER
   ========================================================= */
const RISK_HEX = { low:"#16A34A", med:"#D97706", high:"#DC2626" };

function renderMarkers(container, locations, onSelect){
  locations.forEach(loc=>{
    const b = document.createElement("button");
    b.className = "marker " + riskColorClass(loc.risk);
    b.style.left = (loc.x ?? 50) + "%";
    b.style.top = (loc.y ?? 50) + "%";
    b.setAttribute("aria-label", `${loc.name}, ${riskLabel(loc.risk)} risk`);
    b.innerHTML = '<span class="pin"></span>';
    const pin = b.querySelector(".pin");
    if(pin){
      pin.style.background = RISK_HEX[loc.risk] || "#D97706";
      pin.style.borderColor = "#fff";
    }
    b.addEventListener("click", (e)=>{
      e.stopPropagation();
      onSelect(loc, b);
    });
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
    <div class="pop-field"><span class="label">Last updated</span><div class="val">${loc.updated || loc.date || 'Recent'}</div></div>
    <button class="btn btn-primary btn-sm btn-block" data-view-details="${loc.id}">View Details</button>
  `;
  return pop;
}

function wireMapWithPopover(mapContainer, locations){
  let activePop = null, activeMarker = null;
  // remove old markers & popovers
  $$(".marker, .map-popover", mapContainer).forEach(el=>el.remove());

  renderMarkers(mapContainer, locations, (loc, markerEl)=>{
    if(activePop) activePop.remove();
    if(activeMarker) activeMarker.classList.remove("is-selected");
    const pop = buildPopover(loc);
    mapContainer.appendChild(pop);

    const left = Math.min(Math.max(loc.x ?? 50, 14), 78);
    pop.style.left = left + "%";
    pop.style.top = Math.max((loc.y ?? 50) - 6, 4) + "%";
    pop.style.transform = (loc.x ?? 50) > 65 ? "translate(-100%, -6%)" : "translate(4%, -6%)";

    requestAnimationFrame(()=> pop.classList.add("is-open"));
    activePop = pop; activeMarker = markerEl; markerEl.classList.add("is-selected");

    pop.querySelector(".map-popover-close").addEventListener("click", ()=>{
      pop.remove();
      markerEl.classList.remove("is-selected");
      activePop = null;
    });
    pop.querySelector("[data-view-details]").addEventListener("click", ()=>{
      openRiskForLocation(loc);
    });
  });

  mapContainer.addEventListener("click", ()=>{
    if(activePop){
      activePop.remove();
      if(activeMarker) activeMarker.classList.remove("is-selected");
      activePop = null;
    }
  });
}

/* =========================================================
   RISK MAP SCREEN & FILTERS
   ========================================================= */
const riskMapEl = $("#riskMap");
const filters = { risk:"all", condition:"all", time:"all", type:"all" };

function renderRiskMap(){
  const filtered = LOCATIONS.filter(l=>{
    if(filters.risk !== "all" && l.risk !== filters.risk) return false;
    if(filters.type !== "all" && l.ctx && l.ctx.roadType !== filters.type) return false;
    if(filters.condition !== "all"){
      const c = (l.condition || "").toLowerCase();
      if(filters.condition === "Pothole" && !c.includes("pothole")) return false;
      if(filters.condition === "Crack" && !c.includes("crack")) return false;
      if(filters.condition === "Other" && (c.includes("pothole") || c.includes("crack"))) return false;
    }
    return true;
  });
  wireMapWithPopover(riskMapEl, filtered);
  const countEl = $("#riskmapCount");
  if(countEl) countEl.textContent = filtered.length + (filtered.length === 1 ? " location" : " locations");
}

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
   ANALYZE ROAD: DROPZONE & UPLOAD
   ========================================================= */
const dropzone = $("#dropzone"), fileInput = $("#fileInput"), uploadPreview = $("#uploadPreview");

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
  if(!file){
    showToast("No file selected", true);
    return;
  }
  const isImage = (file.type && /^image\//i.test(file.type)) || /\.(jpe?g|png|webp|bmp|gif|jfif)$/i.test(file.name || "");
  if(!isImage){
    showToast("Unsupported file — please upload a JPG, JPEG, or PNG image", true);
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
  showToast("Image ready for analysis");

  // Automatically default location if none selected yet so user is never blocked
  if(!selectedLocation){
    selectedLocation = { name: "Roadway Section", area: "Inspection Sector", x: 50.0, y: 50.0 };
    const rEl = $("#locRoad"), aEl = $("#locArea"), dEl = $("#locDisplay");
    if(rEl) rEl.textContent = selectedLocation.name;
    if(aEl) aEl.textContent = selectedLocation.area;
    if(dEl) dEl.classList.add("has-value");
  }
}

async function loadSampleImage(url, filename){
  try {
    const res = await fetch(url);
    if(!res.ok) throw new Error("Could not load sample");
    const blob = await res.blob();
    const file = new File([blob], filename, { type: blob.type || "image/jpeg" });
    handleFile(file);
  } catch(e) {
    showToast("Unable to load sample image", true);
  }
}

const samplePotholeBtn = $("#samplePotholeBtn");
if(samplePotholeBtn) samplePotholeBtn.addEventListener("click", (e)=>{ e.stopPropagation(); loadSampleImage("/sample_images/road_pothole_sample.jpg", "road_pothole_sample.jpg"); });

const sampleCrackBtn = $("#sampleCrackBtn");
if(sampleCrackBtn) sampleCrackBtn.addEventListener("click", (e)=>{ e.stopPropagation(); loadSampleImage("/sample_images/road_crack_sample.jpg", "road_crack_sample.jpg"); });

const sampleDamageBtn = $("#sampleDamageBtn");
if(sampleDamageBtn) sampleDamageBtn.addEventListener("click", (e)=>{ e.stopPropagation(); loadSampleImage("/sample_images/road_damage_sample.jpg", "road_damage_sample.jpg"); });

const browseBtn = $("#browseFilesBtn");
if(browseBtn) browseBtn.addEventListener("click", (e)=>{ e.stopPropagation(); fileInput.click(); });

$("#removeImgBtn").addEventListener("click", ()=>{
  uploadedFile = null;
  fileInput.value = "";
  uploadPreview.classList.remove("is-active");
  dropzone.style.display = "";
});

/* =========================================================
   ANALYZE ROAD: LOCATION PICKER MODAL
   ========================================================= */
const pickerOverlay = $("#pickerOverlay"), pickerMap = $("#pickerMap");

$("#useMapBtn").addEventListener("click", ()=>{
  openModal(pickerOverlay);
  buildPickerQuickList();
});
$("#pickerClose").addEventListener("click", ()=> closeModal(pickerOverlay));
pickerOverlay.addEventListener("click", e=>{ if(e.target === pickerOverlay) closeModal(pickerOverlay); });

function buildPickerQuickList(){
  const list = $("#pickerQuickList");
  list.innerHTML = "";
  LOCATIONS.slice(0, 6).forEach(loc=>{
    const c = document.createElement("button");
    c.type = "button"; c.className = "chip-option";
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
  const x = Math.round(((e.clientX - rect.left) / rect.width) * 100);
  const y = Math.round(((e.clientY - rect.top) / rect.height) * 100);

  let nearest = null, best = Infinity;
  LOCATIONS.forEach(loc=>{
    const d = Math.hypot((loc.x ?? 50) - x, (loc.y ?? 50) - y);
    if(d < best){ best = d; nearest = loc; }
  });
  if(nearest && best < 8){
    pendingPickerPoint = { name: nearest.name, area: nearest.area, x, y };
  } else {
    pendingPickerPoint = { name: "Inspection Sector", area: `Marked Zone (${x}%, ${y}%)`, x, y };
  }
  highlightPickerPoint();
});

$("#pickerConfirm").addEventListener("click", ()=>{
  if(!pendingPickerPoint){
    showToast("Click on the map or select a quick location first", true);
    return;
  }
  selectedLocation = pendingPickerPoint;
  $("#locRoad").textContent = selectedLocation.name;
  $("#locArea").textContent = selectedLocation.area;
  $("#locDisplay").classList.add("has-value");
  closeModal(pickerOverlay);
  showToast("Inspection location confirmed");
});

/* =========================================================
   FORM CONTROLS
   ========================================================= */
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

function timeOfDayLabel(){
  if(formState.time === "Current Time"){
    const h = new Date().getHours();
    return h < 6 ? "Night" : h < 12 ? "Morning" : h < 18 ? "Day" : h < 21 ? "Evening" : "Night";
  }
  const h = parseInt((formState.clockValue || "18:30").split(":")[0], 10);
  return h < 6 ? "Night" : h < 12 ? "Morning" : h < 18 ? "Day" : h < 21 ? "Evening" : "Night";
}

/* =========================================================
   CONNECT ANALYZE BUTTON TO REAL BACKEND API
   ========================================================= */
const analyzeBtn = $("#analyzeBtn");

analyzeBtn.addEventListener("click", async ()=>{
  if(!uploadedFile){
    showToast("Please upload or select a road image first", true);
    return;
  }
  // Auto-assign default location if user didn't open the map picker
  if(!selectedLocation){
    selectedLocation = {
      name: "Roadway Section",
      area: "Inspection Sector",
      x: 50.0,
      y: 50.0
    };
    const rEl = $("#locRoad"), aEl = $("#locArea"), dEl = $("#locDisplay");
    if(rEl) rEl.textContent = selectedLocation.name;
    if(aEl) aEl.textContent = selectedLocation.area;
    if(dEl) dEl.classList.add("has-value");
  }

  const origText = analyzeBtn.textContent;
  analyzeBtn.disabled = true;
  analyzeBtn.textContent = "Running YOLO Road Damage Analysis…";

  const formData = new FormData();
  formData.append("file", uploadedFile);
  formData.append("road_name", selectedLocation.name);
  formData.append("area", selectedLocation.area);
  formData.append("road_type", formState.roadType);
  formData.append("traffic", formState.traffic);
  formData.append("weather", formState.weather);
  formData.append("time_of_day", timeOfDayLabel());
  formData.append("map_x", selectedLocation.x || 50.0);
  formData.append("map_y", selectedLocation.y || 50.0);
  formData.append("save_to_history", "true");

  try {
    let result = null;
    if(API){
      result = await API.analyzeRoad(formData);
    } else {
      throw new Error("RoadSafe API client unavailable");
    }

    currentResult = result;
    populateConditionScreen(result);
    populateRiskScreen(result);
    goTo("condition");
    showToast("Road damage analysis completed successfully!");

    // Refresh history, risk map, and KPIs
    loadInitialData();

  } catch(err){
    console.error("Analysis request failed:", err);
    let errMsg = err.message || "Failed to analyze road image";
    
    // Check if error is due to missing model weights
    if(err.data && err.data.detail && typeof err.data.detail === "object" && err.data.detail.error === "MODEL_WEIGHTS_NOT_FOUND"){
      errMsg = "Model Weights Not Found: Train with 'python ml/src/train_detector.py' or check weights folder.";
      showToast(errMsg, true, 6000);
      alert(
        "ROAD DAMAGE DETECTOR WEIGHTS MISSING:\n\n" +
        "No trained weights were found at ml/artifacts/weights/best.pt.\n\n" +
        "To train a YOLO detector on RDD2022:\n" +
        "  1. Run: python ml/src/train_detector.py\n\n" +
        "Per project specifications, RoadSafe does not fabricate fake detections when model weights are missing."
      );
    } else {
      showToast(errMsg, true, 5000);
    }
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.textContent = origText;
  }
});

/* =========================================================
   POPULATE CONDITION & RISK SCREENS
   ========================================================= */
function populateConditionScreen(result){
  if(!result) return;
  const imgEl = $("#conditionImg");
  if(imgEl) imgEl.src = result.image || ROAD_FALLBACK_IMG;
  
  const cond = result.condition || {};
  const potholes = cond.potholes ?? 0;
  const cracks = cond.cracks ?? 0;
  const affected = cond.affected ?? 0;

  const potEl = $("#potholeCount");
  if(potEl) potEl.textContent = potholes;
  const crkEl = $("#crackCount");
  if(crkEl) crkEl.textContent = cracks;
  const affEl = $("#affectedPct");
  if(affEl) affEl.textContent = `${affected}%`;

  const badge = $("#conditionBadge");
  if(badge){
    badge.className = "condition-badge " + (cond.level || "low");
    badge.textContent = cond.label || riskLabel(cond.level || "low");
  }

  requestAnimationFrame(()=>{
    const affBar = $("#affectedBar");
    if(affBar) affBar.style.width = Math.min(affected * 3.5, 100) + "%";
  });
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
  if(!result) return;
  const risk = result.risk || "low";
  const riskHero = $("#riskHero");
  if(riskHero) riskHero.className = "risk-hero " + risk;

  const gaugeScore = $("#gaugeScore");
  if(gaugeScore) gaugeScore.textContent = "0";

  // SVG elements use setAttribute("class", ...) — assigning .className directly throws TypeError in SVG DOM
  const gaugeFill = $("#gaugeFill");
  if(gaugeFill){
    gaugeFill.setAttribute("data-target", result.score ?? 20);
    gaugeFill.setAttribute("class", "gauge-fill " + risk);
  }

  const riskStatus = $("#riskStatus");
  if(riskStatus) riskStatus.className = "risk-status " + risk;

  const riskStatusIcon = $("#riskStatusIcon");
  if(riskStatusIcon) riskStatusIcon.innerHTML = riskIconSVG(risk);

  const riskStatusText = $("#riskStatusText");
  if(riskStatusText) riskStatusText.textContent = riskLabel(risk).toUpperCase() + " RISK";

  const riskStatusNote = $("#riskStatusNote");
  if(riskStatusNote){
    riskStatusNote.textContent =
      risk === "high" ? "This location shows a strong combination of road damage and conditions associated with higher accident risk."
      : risk === "med" ? "This location shows moderate wear or conditions worth monitoring before further deterioration."
      : "This location currently shows no strong indicators of elevated road safety risk.";
  }

  const cond = result.condition || {};
  const riCondition = $("#riCondition");
  if(riCondition) riCondition.textContent = cond.label || riskLabel(cond.level || "low");

  const riTraffic = $("#riTraffic");
  if(riTraffic) riTraffic.textContent = result.ctx ? result.ctx.traffic : "Medium";

  const riWeather = $("#riWeather");
  if(riWeather) riWeather.textContent = result.ctx ? result.ctx.weather : "Clear";

  const riTime = $("#riTime");
  if(riTime) riTime.textContent = result.ctx ? result.ctx.time : "Day";

  const riType = $("#riType");
  if(riType) riType.textContent = (result.ctx && result.ctx.roadType) ? result.ctx.roadType.replace(" Road","") : "Urban";

  const whyList = $("#whyList");
  if(whyList){
    whyList.innerHTML = "";
    const points = result.why && result.why.length ? result.why : ["Pavement in acceptable condition"];
    points.forEach(p=>{
      const li = document.createElement("li");
      li.innerHTML = `<svg width="15" height="15" viewBox="0 0 15 15" fill="none"><circle cx="7.5" cy="7.5" r="6.5" stroke="var(--ink-faint)" stroke-width="1.2"/><path d="M4.8 7.6l1.8 1.8 3.6-4" stroke="var(--ink-soft)" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg><span>${p}</span>`;
      whyList.appendChild(li);
    });
  }

  const actionPanel = $("#actionPanel");
  if(actionPanel) actionPanel.className = "action-panel " + risk;

  const actionIcon = $("#actionIcon");
  if(actionIcon) actionIcon.innerHTML = actionIconSVG(risk);

  const actionText = $("#actionText");
  if(actionText) actionText.textContent = result.action || "No immediate high-risk indicators require intervention.";
}

function animateGauge(){
  const fill = $("#gaugeFill");
  if(!fill) return;
  const target = parseFloat(fill.getAttribute("data-target") || "0");
  const r = 68, c = 2 * Math.PI * r;
  fill.style.strokeDasharray = c;
  fill.style.strokeDashoffset = c;
  requestAnimationFrame(()=>{
    fill.style.strokeDashoffset = c - (target/100) * c;
  });

  const scoreEl = $("#gaugeScore");
  let cur = 0;
  const step = ()=>{
    cur += Math.max(1, Math.round((target - cur) / 5));
    if(cur >= target){
      scoreEl.textContent = Math.round(target);
      return;
    }
    scoreEl.textContent = cur;
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

document.querySelectorAll('[data-nav="risk"]').forEach(btn=>{
  btn.addEventListener("click", ()=>{
    if(currentResult) populateRiskScreen(currentResult);
  });
});

function openRiskForLocation(loc, navigate=true){
  currentResult = {
    id: loc.id,
    name: loc.name,
    area: loc.area,
    image: loc.image || loc.annotated_image_path || ROAD_FALLBACK_IMG,
    condition: {
      potholes: loc.potholes ?? 0,
      cracks: loc.cracks ?? 0,
      affected: loc.affected ?? 0,
      level: loc.conditionLevel || "low",
      label: (typeof loc.condition === "object" ? loc.condition.label : loc.condition) || "Inspection record"
    },
    score: loc.score ?? 20,
    risk: loc.risk || "low",
    ctx: loc.ctx || { traffic: "Medium", weather: "Clear", time: "Day", roadType: "Urban Road" },
    why: loc.why || [],
    action: loc.action || "Continue routine monitoring."
  };
  populateConditionScreen(currentResult);
  populateRiskScreen(currentResult);
  if(navigate) goTo("risk");
}

/* =========================================================
   DOWNLOAD REPORT & ANNOTATED IMAGE
   ========================================================= */
const downloadImgBtn = $("#downloadAnnotatedBtn");
if(downloadImgBtn){
  downloadImgBtn.addEventListener("click", ()=>{
    if(!currentResult || !currentResult.image){
      showToast("No analyzed image available to download", true);
      return;
    }
    const a = document.createElement("a");
    a.href = currentResult.image;
    a.download = `roadsafe_${(currentResult.name || 'analysis').toLowerCase().replace(/\s+/g, '_')}_annotated.jpg`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    showToast("Downloading annotated road image...");
  });
}

const downloadReportBtn = $("#downloadReportBtn");
if(downloadReportBtn){
  downloadReportBtn.addEventListener("click", ()=>{
    if(!currentResult){
      showToast("No analysis result available to export", true);
      return;
    }
    const reportData = {
      platform: "RoadSafe AI - Road Damage & Accident Risk Assessment",
      exported_at: new Date().toISOString(),
      location: {
        name: currentResult.name,
        area: currentResult.area
      },
      road_context: currentResult.ctx,
      defect_analysis: currentResult.condition,
      risk_assessment: {
        category: currentResult.risk,
        score: currentResult.score,
        reasons: currentResult.why,
        recommended_action: currentResult.action
      },
      disclaimer: "Preliminary engineering assessment heuristic. 2D RGB imagery cannot determine physical pothole depth."
    };

    const blob = new Blob([JSON.stringify(reportData, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `roadsafe_report_${(currentResult.name || 'inspection').toLowerCase().replace(/\s+/g, '_')}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast("Inspection report exported");
  });
}

/* =========================================================
   LIGHTBOX (ZOOM)
   ========================================================= */
const lightbox = $("#lightbox");
const conditionImg = $("#conditionImg");
const zoomHint = $("#zoomHint");
const lightboxClose = $("#lightboxClose");

if(conditionImg) conditionImg.addEventListener("click", ()=>{ $("#lightboxImg").src = conditionImg.src; openModal(lightbox); });
if(zoomHint) zoomHint.addEventListener("click", ()=>{ $("#lightboxImg").src = conditionImg.src; openModal(lightbox); });
if(lightboxClose) lightboxClose.addEventListener("click", ()=> closeModal(lightbox));
if(lightbox) lightbox.addEventListener("click", e=>{ if(e.target === lightbox) closeModal(lightbox); });

/* =========================================================
   THEME TOGGLER (DARK / LIGHT)
   ========================================================= */
const htmlEl = document.documentElement;
const SUN_ICON = '<circle cx="8" cy="8" r="3.2" stroke="currentColor" stroke-width="1.4"/><g stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><path d="M8 1.3v1.6M8 13.1v1.6M1.3 8h1.6M13.1 8h1.6M3.3 3.3l1.2 1.2M11.5 11.5l1.2 1.2M12.7 3.3l-1.2 1.2M4.5 11.5l-1.2 1.2"/></g>';
const MOON_ICON = '<path d="M13.2 9.8A5.6 5.6 0 016.2 2.8a5.6 5.6 0 106.9 7z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/>';

function applyTheme(theme){
  htmlEl.setAttribute("data-theme", theme);
  const icon = $("#themeIcon");
  if(icon) icon.innerHTML = theme === "dark" ? MOON_ICON : SUN_ICON;
  $("#themeToggleBtn").setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
  try{ localStorage.setItem("roadsafe-theme", theme); }catch(e){}
}
let savedTheme = "light";
try{ savedTheme = localStorage.getItem("roadsafe-theme") || "light"; }catch(e){}
applyTheme(savedTheme);

$("#themeToggleBtn").addEventListener("click", ()=>{
  const next = htmlEl.getAttribute("data-theme") === "dark" ? "light" : "dark";
  applyTheme(next);
  showToast(next === "dark" ? "Dark mode enabled" : "Light mode enabled");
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
  showToast("Demo profile session active");
});

document.addEventListener("keydown", e=>{
  if(e.key === "Escape"){ closeModal(lightbox); closeModal(pickerOverlay); closeModal(profileOverlay); }
});

/* =========================================================
   HISTORY TABLE
   ========================================================= */
let historySort = { key: "date", dir: 1 };
let historyRiskFilterVal = "all";
let historySearchVal = "";

function renderHistory(){
  const tbody = $("#historyBody");
  if(!tbody) return;

  let rows = HISTORY.filter(r=>{
    if(historyRiskFilterVal !== "all" && r.risk !== historyRiskFilterVal) return false;
    if(historySearchVal){
      const q = historySearchVal.toLowerCase();
      if(!r.name.toLowerCase().includes(q) && !r.area.toLowerCase().includes(q)) return false;
    }
    return true;
  });

  rows = rows.slice().sort((a,b)=>{
    let av = a[historySort.key], bv = b[historySort.key];
    if(historySort.key === "risk"){
      const order = { low: 0, med: 1, high: 2 };
      av = order[a.risk]; bv = order[b.risk];
    }
    if(av < bv) return -1 * historySort.dir;
    if(av > bv) return 1 * historySort.dir;
    return 0;
  });

  if(rows.length === 0){
    tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state">
      <svg width="34" height="34" viewBox="0 0 34 34" fill="none"><circle cx="17" cy="17" r="14" stroke="currentColor" stroke-width="1.4"/><path d="M12 17h10M17 12v10" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
      <div class="body">No inspection records match your search or filters.</div>
    </div></td></tr>`;
    return;
  }

  tbody.innerHTML = rows.map(r=>`
    <tr>
      <td>${r.date || 'Recent'}</td>
      <td><div style="font-weight:600;">${r.name}</div><div class="caption">${r.area}</div></td>
      <td><img class="thumb" src="${r.image || ROAD_FALLBACK_IMG}" alt="thumbnail" onerror="this.src='${ROAD_FALLBACK_IMG}'"></td>
      <td>${r.condition}</td>
      <td><span class="status-chip ${r.risk}"><span class="dot"></span>${riskLabel(r.risk)}</span></td>
      <td><span class="status-pill ${r.status || 'reviewed'}">${(r.status === "pending") ? "Pending" : "Reviewed"}</span></td>
      <td><button class="btn btn-ghost btn-sm" data-view="${r.id || r.name}">View</button></td>
    </tr>
  `).join("");

  $$("[data-view]", tbody).forEach(btn=>{
    btn.addEventListener("click", ()=>{
      const targetId = btn.dataset.view;
      const rec = LOCATIONS.find(l=> (l.id === targetId || l.name === targetId));
      if(rec) openRiskForLocation(rec);
    });
  });
}

$("#historySearch").addEventListener("input", e=>{
  historySearchVal = e.target.value;
  renderHistory();
});
$("#historyRiskFilter").addEventListener("change", e=>{
  historyRiskFilterVal = e.target.value;
  renderHistory();
});
$$("thead th[data-sort]").forEach(th=>{
  th.addEventListener("click", ()=>{
    const key = th.dataset.sort;
    if(historySort.key === key) historySort.dir *= -1;
    else { historySort.key = key; historySort.dir = 1; }
    renderHistory();
  });
});

/* =========================================================
   INITIAL DATA LOADING FROM REAL API
   ========================================================= */
async function loadInitialData(){
  try {
    if(!API) return;

    // 1. Fetch live KPI stats
    const stats = await API.getAnalyticsSummary();
    if(stats){
      const elInspected = $("#statInspected");
      const elAttention = $("#statAttention");
      const elHighRisk = $("#statHighRisk");
      const elRecent = $("#statRecent");
      if(elInspected) elInspected.textContent = stats.total_inspected ?? 0;
      if(elAttention) elAttention.textContent = stats.attention_required ?? 0;
      if(elHighRisk) elHighRisk.textContent = stats.high_risk_count ?? 0;
      if(elRecent) elRecent.textContent = stats.recent_reports_count ?? 0;
    }

    // 2. Fetch live Risk Map locations
    const mapData = await API.getRiskMap();
    if(mapData && mapData.locations && mapData.locations.length > 0){
      LOCATIONS = mapData.locations;
      wireMapWithPopover($("#overviewMap"), LOCATIONS);
      renderRiskMap();
    }

    // 3. Fetch History list
    const histData = await API.getInspections({ limit: 100 });
    if(histData && histData.inspections){
      HISTORY = histData.inspections;
      renderHistory();
    }

    // Set first record as initial sample on Condition/Risk screen without leaving Overview
    if(LOCATIONS.length > 0 && !currentResult){
      openRiskForLocation(LOCATIONS[0], false);
    }

  } catch(err){
    console.warn("Could not fetch data from live backend API:", err.message);
  }
}

// Initial bootstrap
loadInitialData();

})();

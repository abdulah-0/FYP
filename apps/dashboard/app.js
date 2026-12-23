// Forest Fire Guardian - Edge Dashboard Application Logic (Phase 9 & 10)

let telemetryChart = null;
let gisMap = null;
let nodeMarker = null;
let dangerPerimeter = null;
let nodeMarker2 = null;
let dangerPerimeter2 = null;
let ndviLayerGroup = null;
let webSocket = null;
let pollingTimer = null;
let secondaryPollingTimer = null;

const POLLING_INTERVAL_MS = 2000;
let apiBaseUrl = localStorage.getItem("fg_gateway_url") || "";
let apiBaseUrl2 = localStorage.getItem("fg_gateway_url_2") || "";
let activeNodeIndex = 1; // 1 = Pi 1, 2 = Pi 2

// Initialize Dashboard
document.addEventListener("DOMContentLoaded", () => {
  initChart();
  initGISMap();
  setupSettingsModal();
  initWebSocketOrPolling();

  document.getElementById("btn-refresh").addEventListener("click", () => {
    fetchDashboardData(true);
    fetchAlertIncidents();
  });
});

function setupSettingsModal() {
  const modal = document.getElementById("settings-modal");
  const btnSettings = document.getElementById("btn-settings");
  const btnClose = document.getElementById("btn-close-settings");
  const btnSave = document.getElementById("btn-save-gateway-url");
  const btnReset = document.getElementById("btn-reset-gateway-url");
  const inputUrl = document.getElementById("input-gateway-url");
  const inputUrl2 = document.getElementById("input-gateway-url-2");

  inputUrl.value = apiBaseUrl;
  if (inputUrl2) inputUrl2.value = apiBaseUrl2;
  syncDualNodeUI();

  btnSettings.addEventListener("click", () => {
    inputUrl.value = apiBaseUrl;
    if (inputUrl2) inputUrl2.value = apiBaseUrl2;
    modal.classList.remove("hidden");
  });

  btnClose.addEventListener("click", () => modal.classList.add("hidden"));

  btnSave.addEventListener("click", () => {
    let val = inputUrl.value.trim();
    if (val.endsWith("/")) val = val.slice(0, -1);
    apiBaseUrl = val;
    localStorage.setItem("fg_gateway_url", apiBaseUrl);

    if (inputUrl2) {
      let val2 = inputUrl2.value.trim();
      if (val2.endsWith("/")) val2 = val2.slice(0, -1);
      apiBaseUrl2 = val2;
      if (apiBaseUrl2) {
        localStorage.setItem("fg_gateway_url_2", apiBaseUrl2);
      } else {
        localStorage.removeItem("fg_gateway_url_2");
      }
    }

    if (!apiBaseUrl2 && activeNodeIndex === 2) activeNodeIndex = 1;
    syncDualNodeUI();
    modal.classList.add("hidden");
    initWebSocketOrPolling();
  });

  btnReset.addEventListener("click", () => {
    apiBaseUrl = "";
    apiBaseUrl2 = "";
    activeNodeIndex = 1;
    localStorage.removeItem("fg_gateway_url");
    localStorage.removeItem("fg_gateway_url_2");
    inputUrl.value = "";
    if (inputUrl2) inputUrl2.value = "";
    syncDualNodeUI();
    modal.classList.add("hidden");
    initWebSocketOrPolling();
  });
}

function syncDualNodeUI() {
  const switcher = document.getElementById("node-switcher");
  const camCard2 = document.getElementById("camera-card-2");
  const hasNode2 = Boolean(apiBaseUrl2);

  if (switcher) switcher.classList.toggle("hidden", !hasNode2);
  if (camCard2) camCard2.classList.toggle("hidden", !hasNode2);

  const btn1 = document.getElementById("btn-select-node-1");
  const btn2 = document.getElementById("btn-select-node-2");
  if (btn1 && btn2) {
    if (activeNodeIndex === 1) {
      btn1.className = "px-2.5 py-1 rounded-md bg-emerald-600 text-slate-950 font-semibold transition";
      btn2.className = "px-2.5 py-1 rounded-md text-slate-300 hover:text-white transition";
    } else {
      btn2.className = "px-2.5 py-1 rounded-md bg-emerald-600 text-slate-950 font-semibold transition";
      btn1.className = "px-2.5 py-1 rounded-md text-slate-300 hover:text-white transition";
    }
  }
}

function selectActiveNode(nodeIdx) {
  if (nodeIdx === 2 && !apiBaseUrl2) return;
  activeNodeIndex = nodeIdx;
  syncDualNodeUI();
  initWebSocketOrPolling();
}

function getBaseForNode(nodeIdx = activeNodeIndex) {
  if (nodeIdx === 2 && apiBaseUrl2) return apiBaseUrl2;
  return apiBaseUrl;
}

function getApiUrl(path, nodeIdx = activeNodeIndex) {
  return `${getBaseForNode(nodeIdx)}${path}`;
}

// 1. Initialize Interactive Leaflet GIS Map (Margalla Hills)
function initGISMap() {
  const defaultLat = 33.7431;
  const defaultLon = 73.0232;

  gisMap = L.map("gis-map", {
    zoomControl: true,
    attributionControl: false
  }).setView([defaultLat, defaultLon], 13);

  // CartoDB Dark Matter / OSM Tile Layer
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    minZoom: 11
  }).addTo(gisMap);

  // Layer group for Sentinel-2 NDVI grid cells
  ndviLayerGroup = L.layerGroup().addTo(gisMap);
  renderNDVIGridMock(defaultLat, defaultLon);

  // IoT Sensor Node Station Marker
  const stationIcon = L.divIcon({
    className: "custom-pin",
    html: `<div class="w-5 h-5 rounded-full bg-emerald-500 border-2 border-white shadow-lg flex items-center justify-center text-[10px] animate-pulse">📡</div>`,
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  });

  nodeMarker = L.marker([defaultLat, defaultLon], { icon: stationIcon }).addTo(gisMap);
  nodeMarker.bindPopup(`<b>Node 1 (Pi 1)</b><br>Margalla Ridge Surveillance`).openPopup();

  // Dynamic Fire Threat Perimeter Circle (Node 1)
  dangerPerimeter = L.circle([defaultLat, defaultLon], {
    color: "#10b981",
    fillColor: "#10b981",
    fillOpacity: 0.15,
    radius: 300
  }).addTo(gisMap);

  // Node 2 Marker & Perimeter (shown when Node 2 Gateway URL is configured)
  const stationIcon2 = L.divIcon({
    className: "custom-pin",
    html: `<div class="w-5 h-5 rounded-full bg-sky-500 border-2 border-white shadow-lg flex items-center justify-center text-[10px] animate-pulse">📡</div>`,
    iconSize: [20, 20],
    iconAnchor: [10, 10]
  });
  nodeMarker2 = L.marker([defaultLat + 0.008, defaultLon + 0.008], { icon: stationIcon2 });
  nodeMarker2.bindPopup(`<b>Node 2 (Pi 2)</b><br>Secondary Sector Surveillance`);
  dangerPerimeter2 = L.circle([defaultLat + 0.008, defaultLon + 0.008], {
    color: "#0ea5e9",
    fillColor: "#0ea5e9",
    fillOpacity: 0.15,
    radius: 300
  });
}

// Visualizes sample Sentinel-2 NDVI spatial grid around Margalla Hills
function renderNDVIGridMock(centerLat, centerLon) {
  if (!ndviLayerGroup) return;
  ndviLayerGroup.clearLayers();

  const gridOffsets = [
    { dLat: 0.005, dLon: 0.005, ndvi: 0.52, label: "Dense Pine Canopy" },
    { dLat: 0.005, dLon: -0.005, ndvi: 0.44, label: "Healthy Forest" },
    { dLat: -0.005, dLon: 0.005, ndvi: 0.28, label: "Dry Understory Scrub" },
    { dLat: -0.005, dLon: -0.005, ndvi: 0.18, label: "Deforested Ridge / Fuel" }
  ];

  gridOffsets.forEach(g => {
    const lat = centerLat + g.dLat;
    const lon = centerLon + g.dLon;
    const color = g.ndvi > 0.4 ? "#10b981" : g.ndvi > 0.25 ? "#f59e0b" : "#ef4444";

    const square = L.rectangle([
      [lat - 0.003, lon - 0.003],
      [lat + 0.003, lon + 0.003]
    ], {
      color: color,
      weight: 1,
      fillColor: color,
      fillOpacity: 0.25
    });

    square.bindPopup(`<b>Sentinel-2 Spatial Node</b><br>NDVI: ${g.ndvi.toFixed(3)}<br>Type: ${g.label}`);
    ndviLayerGroup.addLayer(square);
  });
}

// Update Map Position & Threat Radius
function updateMapSurveillance(lat, lon, tierId, nodeIdx = activeNodeIndex) {
  const marker = nodeIdx === 2 ? nodeMarker2 : nodeMarker;
  const perimeter = nodeIdx === 2 ? dangerPerimeter2 : dangerPerimeter;
  if (!gisMap || !marker || !perimeter) return;

  if (nodeIdx === 2 && !gisMap.hasLayer(marker)) {
    marker.addTo(gisMap);
    perimeter.addTo(gisMap);
  }

  marker.setLatLng([lat, lon]);
  perimeter.setLatLng([lat, lon]);
  if (nodeIdx === activeNodeIndex) {
    document.getElementById("map-gps-coord").textContent = `${lat.toFixed(4)}° N, ${lon.toFixed(4)}° E`;
  }

  if (tierId === 3) { // Fire Detected
    perimeter.setStyle({ color: "#ef4444", fillColor: "#ef4444", fillOpacity: 0.4 });
    perimeter.setRadius(700);
  } else if (tierId === 2) { // High Risk
    perimeter.setStyle({ color: "#f97316", fillColor: "#f97316", fillOpacity: 0.3 });
    perimeter.setRadius(500);
  } else if (tierId === 1) { // Warning
    perimeter.setStyle({ color: "#eab308", fillColor: "#eab308", fillOpacity: 0.2 });
    perimeter.setRadius(350);
  } else { // Safe
    perimeter.setStyle({ color: "#10b981", fillColor: "#10b981", fillOpacity: 0.15 });
    perimeter.setRadius(250);
  }
}

// 2. Initialize Real-Time Telemetry Graph (Chart.js)
function initChart() {
  const ctx = document.getElementById("telemetryChart").getContext("2d");
  telemetryChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: [],
      datasets: [
        {
          label: "Temperature (°C)",
          data: [],
          borderColor: "#f97316",
          backgroundColor: "rgba(249, 115, 22, 0.1)",
          borderWidth: 2,
          tension: 0.3,
          yAxisID: "y"
        },
        {
          label: "Humidity (%)",
          data: [],
          borderColor: "#06b6d4",
          backgroundColor: "rgba(6, 182, 212, 0.1)",
          borderWidth: 2,
          tension: 0.3,
          yAxisID: "y"
        },
        {
          label: "MQ-2 Gas (ppm)",
          data: [],
          borderColor: "#eab308",
          backgroundColor: "rgba(234, 179, 8, 0.1)",
          borderWidth: 2,
          borderDash: [4, 4],
          tension: 0.3,
          yAxisID: "y1"
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          labels: { color: "#94a3b8", font: { family: "Inter", size: 12 } }
        }
      },
      scales: {
        x: {
          grid: { color: "rgba(51, 65, 85, 0.3)" },
          ticks: { color: "#64748b", font: { family: "JetBrains Mono", size: 10 } }
        },
        y: {
          type: "linear",
          display: true,
          position: "left",
          min: 0,
          max: 60,
          title: { display: true, text: "Temp / RH", color: "#64748b" },
          grid: { color: "rgba(51, 65, 85, 0.3)" },
          ticks: { color: "#94a3b8" }
        },
        y1: {
          type: "linear",
          display: true,
          position: "right",
          min: 0,
          max: 600,
          title: { display: true, text: "Gas (ppm)", color: "#eab308" },
          grid: { drawOnChartArea: false },
          ticks: { color: "#eab308" }
        }
      }
    }
  });
}

// 3. WebSocket Real-time Push with HTTP Polling Fallback
function initWebSocketOrPolling() {
  if (webSocket) {
    webSocket.close();
    webSocket = null;
  }
  if (pollingTimer) {
    clearInterval(pollingTimer);
    pollingTimer = null;
  }
  if (secondaryPollingTimer) {
    clearInterval(secondaryPollingTimer);
    secondaryPollingTimer = null;
  }

  const base = getBaseForNode(activeNodeIndex) || window.location.origin;
  const wsProto = base.startsWith("https") ? "wss:" : "ws:";
  const host = base.replace(/^https?:\/\//, "");
  const wsUrl = `${wsProto}//${host}/ws/telemetry`;

  // Always poll the background node (e.g. Node 2 when viewing Node 1) for dual camera + map
  if (apiBaseUrl2) {
    const bgIdx = activeNodeIndex === 1 ? 2 : 1;
    fetchSecondaryNodeFeed(bgIdx);
    secondaryPollingTimer = setInterval(() => fetchSecondaryNodeFeed(bgIdx), 4000);
  }

  try {
    webSocket = new WebSocket(wsUrl);

    webSocket.onopen = () => {
      setConnectionStatus(true, "Live (WebSocket Push)");
      fetchDashboardData();
      fetchAlertIncidents();
      // Keep sensor/fusion cards synced every 3s even if a WS broadcast is missed
      if (!pollingTimer) {
        pollingTimer = setInterval(() => {
          fetchDashboardData();
          fetchAlertIncidents();
        }, 3000);
      }
    };

    webSocket.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        handleIncomingWebSocketMessage(payload);
      } catch (err) {
        console.warn("WebSocket parse error:", err);
      }
    };

    webSocket.onerror = () => {
      startHttpPollingFallback();
    };

    webSocket.onclose = () => {
      startHttpPollingFallback();
    };
  } catch (e) {
    startHttpPollingFallback();
  }
}

function startHttpPollingFallback() {
  if (pollingTimer) return;
  setConnectionStatus(false, "Polling (2s fallback)");
  fetchDashboardData();
  fetchAlertIncidents();
  pollingTimer = setInterval(() => {
    fetchDashboardData();
    fetchAlertIncidents();
  }, POLLING_INTERVAL_MS);
}

function handleIncomingWebSocketMessage(msg) {
  if (msg.type === "SNAPSHOT") {
    if (msg.fusion) updateFusionBanner(msg.fusion.fusion || msg.fusion);
    if (msg.sensor) updateHardwareStatus(msg.sensor);
    fetchDashboardData();
  } else if (msg.type === "SENSOR_UPDATE") {
    if (msg.fusion) updateFusionBanner(msg.fusion.fusion || msg.fusion);
    if (msg.record) {
      updateHardwareStatus(msg.record);
      appendLiveChartPoint(msg.record);
      if (msg.record.telemetry) {
        const tel = msg.record.telemetry;
        document.getElementById("val-temp").textContent = `${tel.temperature_c.toFixed(1)} °C`;
        document.getElementById("val-rh").textContent = `${tel.humidity_percent.toFixed(1)} %`;
        document.getElementById("val-gas").textContent = `${tel.gas_ppm.toFixed(1)} ppm`;
        const flameEl = document.getElementById("val-flame");
        if (tel.flame_detected) {
          flameEl.textContent = "🔥 FLAME DETECTED";
          flameEl.className = "font-mono text-red-400 font-bold animate-pulse";
        } else {
          flameEl.textContent = "Normal (No Flame)";
          flameEl.className = "font-mono text-emerald-400 font-medium";
        }
      }
      if (msg.fusion) {
        updatePillars(msg.fusion, { sensor: msg.record });
      }
    }
  } else if (msg.type === "VISION_UPDATE") {
    if (msg.fusion) updateFusionBanner(msg.fusion.fusion || msg.fusion);
    if (msg.vision) {
      updateVisionPillar(msg.vision);
    }
  }
}

// 4. Fetch live gateway endpoints
async function fetchDashboardData(manual = false) {
  try {
    const [resFusion, resLatest, resHistory] = await Promise.all([
      fetch(getApiUrl("/api/v1/fusion/score")),
      fetch(getApiUrl("/api/v1/telemetry/latest")),
      fetch(getApiUrl("/api/v1/telemetry/history?limit=30"))
    ]);

    if (resFusion.ok && resLatest.ok) {
      const fusionData = await resFusion.json();
      const latestData = await resLatest.json();
      const historyData = resHistory.ok ? await resHistory.json() : { records: [] };

      const f = fusionData.fusion || fusionData;
      updateFusionBanner(f);
      updatePillars(fusionData, latestData);
      updateHardwareStatus(latestData.sensor);
      updateChart(historyData.records);

      const lat = (latestData.sensor && latestData.sensor.latitude) || 33.7431;
      const lon = (latestData.sensor && latestData.sensor.longitude) || 73.0232;
      updateMapSurveillance(lat, lon, f.tier_id);

      setConnectionStatus(true, webSocket && webSocket.readyState === WebSocket.OPEN ? "Live (WebSocket Push)" : "Live (Connected)");
    } else {
      useDemoFallback();
    }
  } catch (err) {
    useDemoFallback();
  }
}

// Fetch Incident Alerts from Gateway Database
async function fetchAlertIncidents() {
  try {
    const res = await fetch(getApiUrl("/api/v1/alerts/history?limit=10"));
    if (res.ok) {
      const data = await res.json();
      renderIncidentLogs(data.alerts || []);
    }
  } catch (e) {
    // ignore in demo fallback
  }
}

function renderIncidentLogs(alerts) {
  const container = document.getElementById("incident-log-container");
  const badge = document.getElementById("alert-count-badge");
  badge.textContent = `${alerts.length} Recorded`;

  if (alerts.length === 0) {
    container.innerHTML = `<div class="text-center py-10 text-slate-500 font-mono">No critical alert incidents dispatched yet. System operational.</div>`;
    return;
  }

  let html = "";
  alerts.forEach(a => {
    const timeStr = new Date(a.timestamp * 1000).toLocaleTimeString();
    const isFire = a.severity_tier === "Fire Detected";
    const bgClass = isFire ? "bg-red-950/40 border-red-800/60" : "bg-amber-950/40 border-amber-800/60";
    const textClass = isFire ? "text-red-400" : "text-amber-400";

    html += `
      <div class="p-2.5 rounded-lg border ${bgClass} space-y-1">
        <div class="flex items-center justify-between font-mono">
          <span class="font-bold ${textClass}">${a.severity_tier} (${(a.confidence_score * 100).toFixed(1)}%)</span>
          <span class="text-slate-400 text-[10px]">${timeStr}</span>
        </div>
        <div class="text-[11px] text-slate-300 font-mono truncate">${a.message.split("\n")[0]}</div>
        <div class="text-[10px] text-slate-500 font-mono">Channel: ${a.channel || "System Dispatcher"}</div>
      </div>
    `;
  });
  container.innerHTML = html;
}

// Update Master Fusion Banner
function updateFusionBanner(fusion) {
  const banner = document.getElementById("fusion-banner");
  const badge = document.getElementById("tier-badge");
  const label = document.getElementById("tier-label");
  const desc = document.getElementById("tier-desc");
  const confScore = document.getElementById("confidence-score");
  const confBar = document.getElementById("confidence-bar");
  const overrideBadge = document.getElementById("badge-override");
  const modeBadge = document.getElementById("badge-mode");

  const scorePct = (fusion.confidence_score * 100).toFixed(1);
  confScore.textContent = `${scorePct}%`;
  confBar.style.width = `${scorePct}%`;

  badge.textContent = fusion.tier_badge;
  label.textContent = fusion.severity_tier;

  if (fusion.mode) {
    modeBadge.textContent = fusion.mode;
  }

  if (fusion.weights) {
    document.getElementById("weight-sensor-badge").textContent = `${Math.round(fusion.weights.sensor * 100)}% Weight`;
    document.getElementById("weight-vision-badge").textContent = `${Math.round(fusion.weights.vision * 100)}% Weight`;
    document.getElementById("weight-weather-badge").textContent = `${Math.round(fusion.weights.weather * 100)}% Weight`;
    document.getElementById("weight-deforest-badge").textContent = `${Math.round(fusion.weights.deforestation * 100)}% Weight`;
  }

  if (fusion.is_override) {
    overrideBadge.classList.remove("hidden");
  } else {
    overrideBadge.classList.add("hidden");
  }

  banner.className = "glass-card p-6 rounded-2xl border transition-all duration-500";

  if (fusion.tier_id === 3) {
    banner.classList.add("fire-alert-pulse");
    desc.textContent = "CRITICAL ALERT: Active flame / critical combustion gas signature confirmed. Emergency protocols active.";
    confScore.className = "text-3xl font-bold font-mono text-red-400";
    confBar.className = "bg-red-500 h-2 rounded-full transition-all duration-500";
  } else if (fusion.tier_id === 2) {
    banner.classList.add("warning-pulse");
    desc.textContent = "HIGH WILDFIRE THREAT: Thermal, gas, or dried vegetation indices suggest imminent fire risk.";
    confScore.className = "text-3xl font-bold font-mono text-amber-400";
    confBar.className = "bg-amber-500 h-2 rounded-full transition-all duration-500";
  } else if (fusion.tier_id === 1) {
    banner.classList.add("border-amber-500/40", "bg-gradient-to-r", "from-amber-950/20", "to-slate-900/60");
    desc.textContent = "ELEVATED CONDITIONS: Low humidity or high ambient temperatures detected.";
    confScore.className = "text-3xl font-bold font-mono text-amber-300";
    confBar.className = "bg-amber-400 h-2 rounded-full transition-all duration-500";
  } else {
    banner.classList.add("border-emerald-500/30", "bg-gradient-to-r", "from-emerald-950/40", "via-slate-900/60", "to-slate-900/40");
    desc.textContent = "Normal environmental parameters across IoT ground sensors, optical vision classifier, atmospheric conditions, and satellite vegetation index.";
    confScore.className = "text-3xl font-bold font-mono text-emerald-400";
    confBar.className = "bg-emerald-500 h-2 rounded-full transition-all duration-500";
  }
}

// Update 4 Modality Pillars
function updatePillars(fusionData, latestData) {
  const f = fusionData.fusion || fusionData;
  const sub = f.sub_scores || {};

  if (sub.sensor_score !== undefined) {
    document.getElementById("score-sensor").textContent = sub.sensor_score.toFixed(3);
    document.getElementById("bar-sensor").style.width = `${(sub.sensor_score * 100).toFixed(1)}%`;
  }

  if (latestData.sensor && latestData.sensor.telemetry) {
    const tel = latestData.sensor.telemetry;
    document.getElementById("val-temp").textContent = `${tel.temperature_c.toFixed(1)} °C`;
    document.getElementById("val-rh").textContent = `${tel.humidity_percent.toFixed(1)} %`;
    document.getElementById("val-gas").textContent = `${tel.gas_ppm.toFixed(1)} ppm`;

    const flameEl = document.getElementById("val-flame");
    if (tel.flame_detected) {
      flameEl.textContent = "🔥 FLAME DETECTED";
      flameEl.className = "font-mono text-red-400 font-bold animate-pulse";
    } else {
      flameEl.textContent = "Normal (No Flame)";
      flameEl.className = "font-mono text-emerald-400 font-medium";
    }
  }

  if (sub.vision_score !== undefined) {
    document.getElementById("score-vision").textContent = sub.vision_score.toFixed(3);
    document.getElementById("bar-vision").style.width = `${(sub.vision_score * 100).toFixed(1)}%`;
  }
  if (latestData.vision) {
    updateVisionPillar(latestData.vision);
  }

  if (sub.weather_score !== undefined) {
    document.getElementById("score-weather").textContent = sub.weather_score.toFixed(3);
    document.getElementById("bar-weather").style.width = `${(sub.weather_score * 100).toFixed(1)}%`;
  }
  if (fusionData.weather) {
    const w = fusionData.weather;
    document.getElementById("val-wind").textContent = `${w.wind_speed_kmh} km/h`;
    document.getElementById("val-rain").textContent = `${w.rain_mm} mm`;
    document.getElementById("val-cond").textContent = w.condition;
    document.getElementById("val-w-source").textContent = w.source;
  }

  if (sub.deforestation_score !== undefined) {
    document.getElementById("score-deforest").textContent = sub.deforestation_score.toFixed(3);
    document.getElementById("bar-deforest").style.width = `${(sub.deforestation_score * 100).toFixed(1)}%`;
  }
  if (fusionData.deforestation) {
    const d = fusionData.deforestation;
    document.getElementById("val-ndvi").textContent = d.ndvi.toFixed(3);
    document.getElementById("val-canopy").textContent = d.vegetation_desc;
    document.getElementById("val-grid").textContent = `${d.matched_lat}, ${d.matched_lon}`;
  }
}

async function fetchSecondaryNodeFeed(nodeIdx) {
  const base = getBaseForNode(nodeIdx);
  if (!base) return;
  try {
    const [resFusion, resLatest] = await Promise.all([
      fetch(getApiUrl("/api/v1/fusion/score", nodeIdx)),
      fetch(getApiUrl("/api/v1/telemetry/latest", nodeIdx))
    ]);
    if (!resFusion.ok || !resLatest.ok) return;
    const fusionData = await resFusion.json();
    const latestData = await resLatest.json();
    const f = fusionData.fusion || fusionData;

    const lat = (latestData.sensor && latestData.sensor.latitude) || (nodeIdx === 2 ? 33.7511 : 33.7431);
    const lon = (latestData.sensor && latestData.sensor.longitude) || (nodeIdx === 2 ? 73.0312 : 73.0232);
    updateMapSurveillance(lat, lon, f.tier_id, nodeIdx);

    if (latestData.vision) {
      updateCameraSlot(nodeIdx, latestData.vision);
    }
  } catch (e) {
    // Secondary node offline
  }
}

function updateCameraSlot(nodeIdx, vis) {
  const isNode2 = nodeIdx === 2;
  const imgEl = document.getElementById(isNode2 ? "camera-frame-2" : "camera-frame");
  const idEl = document.getElementById(isNode2 ? "cam-node-id-2" : "cam-node-id");
  const statusEl = document.getElementById(isNode2 ? "cam-node-2-status" : "cam-node-1-status");

  if (idEl) idEl.textContent = vis.node_id || (isNode2 ? "ESP32_CAM_02" : "ESP32_CAM_01");
  if (statusEl && vis.predicted_label) {
    statusEl.textContent = `(${vis.predicted_label} ${(vis.confidence * 100).toFixed(0)}%)`;
  }
  if (imgEl) {
    imgEl.src = `${getApiUrl("/api/v1/telemetry/camera/latest_image", nodeIdx)}?t=${Date.now()}`;
  }
}

function updateVisionPillar(vis) {
  const visClassEl = document.getElementById("val-vis-class");
  visClassEl.textContent = vis.predicted_label;
  if (vis.predicted_label === "Fire") {
    visClassEl.className = "font-mono text-red-400 font-bold";
  } else if (vis.predicted_label === "Smoke") {
    visClassEl.className = "font-mono text-amber-400 font-semibold";
  } else {
    visClassEl.className = "font-mono text-emerald-400 font-semibold";
  }

  document.getElementById("val-vis-conf").textContent = `${(vis.confidence * 100).toFixed(1)}%`;
  document.getElementById("val-vis-lat").textContent = `${vis.latency_ms} ms`;
  updateCameraSlot(activeNodeIndex, vis);
  document.getElementById("cam-timestamp").textContent = new Date().toLocaleTimeString();
}

function updateHardwareStatus(sensorRecord) {
  if (!sensorRecord) return;

  const nodeEl = document.getElementById("node-id-badge");
  nodeEl.textContent = sensorRecord.node_id;

  if (sensorRecord.power) {
    const p = sensorRecord.power;
    document.getElementById("val-vbat").textContent = `${p.battery_voltage_v.toFixed(2)} V`;
    document.getElementById("val-soc").textContent = `${p.battery_percent}%`;
    document.getElementById("bar-soc").style.width = `${p.battery_percent}%`;

    const solarEl = document.getElementById("val-solar");
    if (p.solar_charging) {
      solarEl.innerHTML = `<span>☀️</span><span>Charging (${p.battery_voltage_v > 3.35 ? 'Full' : 'Active'})</span>`;
      solarEl.className = "text-sm font-semibold text-amber-400 mt-1.5 flex items-center space-x-1";
    } else {
      solarEl.innerHTML = `<span>🔋</span><span>Battery Discharge</span>`;
      solarEl.className = "text-sm font-semibold text-slate-400 mt-1.5 flex items-center space-x-1";
    }
  }

  if (sensorRecord.latitude && sensorRecord.longitude) {
    document.getElementById("val-gps").textContent = `${sensorRecord.latitude.toFixed(4)}° N, ${sensorRecord.longitude.toFixed(4)}° E`;
  }
}

function updateChart(records) {
  if (!telemetryChart || !records || records.length === 0) return;

  const labels = [];
  const tempData = [];
  const rhData = [];
  const gasData = [];

  records.forEach((r) => {
    const d = new Date(r.timestamp * 1000);
    labels.push(d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }));
    if (r.telemetry) {
      tempData.push(r.telemetry.temperature_c);
      rhData.push(r.telemetry.humidity_percent);
      gasData.push(r.telemetry.gas_ppm);
    }
  });

  telemetryChart.data.labels = labels;
  telemetryChart.data.datasets[0].data = tempData;
  telemetryChart.data.datasets[1].data = rhData;
  telemetryChart.data.datasets[2].data = gasData;
  telemetryChart.update();
}

function appendLiveChartPoint(record) {
  if (!telemetryChart || !record.telemetry) return;
  const d = new Date(record.timestamp * 1000);
  const timeLabel = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

  telemetryChart.data.labels.push(timeLabel);
  telemetryChart.data.datasets[0].data.push(record.telemetry.temperature_c);
  telemetryChart.data.datasets[1].data.push(record.telemetry.humidity_percent);
  telemetryChart.data.datasets[2].data.push(record.telemetry.gas_ppm);

  if (telemetryChart.data.labels.length > 30) {
    telemetryChart.data.labels.shift();
    telemetryChart.data.datasets[0].data.shift();
    telemetryChart.data.datasets[1].data.shift();
    telemetryChart.data.datasets[2].data.shift();
  }
  telemetryChart.update();
}

function setConnectionStatus(online, label) {
  const dot = document.getElementById("conn-dot");
  const text = document.getElementById("conn-status");
  if (online) {
    dot.className = "w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse";
    text.textContent = label || "Live (Connected)";
  } else {
    dot.className = "w-2.5 h-2.5 rounded-full bg-amber-500";
    text.textContent = label || "Cloud Preview (Simulated Telemetry)";
  }
}

// Fallback Demo Data for Cloud Deployments without Live Gateway
let demoHistory = [];
function generateDemoData() {
  const now = Date.now() / 1000;
  if (demoHistory.length === 0) {
    for (let i = 20; i >= 0; i--) {
      demoHistory.push({
        timestamp: now - (i * 5),
        telemetry: {
          temperature_c: 24.5 + Math.sin(i * 0.5) * 2,
          humidity_percent: 58.0 + Math.cos(i * 0.5) * 4,
          gas_ppm: 22.0 + Math.random() * 5,
          smoke_ppm: 12.0,
          flame_detected: false
        }
      });
    }
  }

  return {
    fusion: {
      confidence_score: 0.142,
      severity_tier: "Safe",
      tier_badge: "🟢",
      tier_id: 0,
      mode: "Standard Daylight Mode",
      weights: { sensor: 0.40, vision: 0.30, weather: 0.20, deforestation: 0.10 },
      is_override: false,
      sub_scores: {
        sensor_score: 0.128,
        vision_score: 0.050,
        weather_score: 0.280,
        deforestation_score: 0.250
      }
    },
    latest: {
      sensor: {
        node_id: "ESP32_SENSOR_NODE_01",
        latitude: 33.7431,
        longitude: 73.0232,
        telemetry: {
          temperature_c: 25.4,
          humidity_percent: 56.2,
          gas_ppm: 24.8,
          smoke_ppm: 14.1,
          flame_detected: false
        },
        power: {
          battery_voltage_v: 3.34,
          battery_percent: 85,
          solar_charging: true
        }
      },
      vision: {
        node_id: "ESP32_CAM_01",
        predicted_label: "Normal",
        confidence: 0.992,
        latency_ms: 45.2
      }
    },
    weather: {
      temperature_c: 32.0,
      humidity_percent: 42.0,
      wind_speed_kmh: 14.5,
      rain_mm: 0.0,
      condition: "Clear Sky / Light Breeze",
      source: "OpenWeatherMap Live API"
    },
    deforestation: {
      ndvi: 0.478,
      vegetation_desc: "Dense Healthy Forest Canopy",
      matched_lat: 33.74,
      matched_lon: 73.02
    },
    history: { records: demoHistory }
  };
}

function useDemoFallback() {
  const demo = generateDemoData();
  updateFusionBanner(demo.fusion);
  updatePillars(demo, demo.latest);
  updateHardwareStatus(demo.latest.sensor);
  updateChart(demo.history.records);
  updateMapSurveillance(33.7431, 73.0232, 0);
  setConnectionStatus(false);
}

// Simulated Ingestion for Supervisor Demo
async function simulateTelemetry(scenario) {
  let payload = {
    node_id: "ESP32_DEMO_NODE",
    seq: Math.floor(Math.random() * 1000),
    timestamp_ms: Date.now(),
    latitude: 33.7431,
    longitude: 73.0232,
    telemetry: {},
    power: { battery_voltage_v: 3.33, battery_percent: 85, solar_charging: true }
  };

  if (scenario === "safe") {
    payload.telemetry = {
      temperature_c: 22.0 + Math.random() * 3,
      humidity_percent: 65.0 + Math.random() * 5,
      gas_ppm: 20.0 + Math.random() * 5,
      smoke_ppm: 10.0 + Math.random() * 3,
      flame_detected: false
    };
  } else if (scenario === "warning") {
    payload.telemetry = {
      temperature_c: 36.0 + Math.random() * 2,
      humidity_percent: 32.0 - Math.random() * 5,
      gas_ppm: 110.0 + Math.random() * 15,
      smoke_ppm: 60.0 + Math.random() * 10,
      flame_detected: false
    };
  } else if (scenario === "fire") {
    payload.telemetry = {
      temperature_c: 48.0 + Math.random() * 5,
      humidity_percent: 12.0,
      gas_ppm: 480.0 + Math.random() * 50,
      smoke_ppm: 350.0 + Math.random() * 40,
      flame_detected: true
    };
  }

  try {
    await fetch(getApiUrl("/api/v1/telemetry/sensor"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    fetchDashboardData(true);
    fetchAlertIncidents();
  } catch (err) {
    demoHistory.push({
      timestamp: Date.now() / 1000,
      telemetry: payload.telemetry
    });
    if (demoHistory.length > 30) demoHistory.shift();

    const fusionScores = {
      safe: { score: 0.14, tier: "Safe", badge: "🟢", id: 0, override: false },
      warning: { score: 0.52, tier: "Warning", badge: "🟡", id: 1, override: false },
      fire: { score: 0.95, tier: "Fire Detected", badge: "🔴", id: 3, override: true }
    }[scenario];

    updateFusionBanner({
      confidence_score: fusionScores.score,
      severity_tier: fusionScores.tier,
      tier_badge: fusionScores.badge,
      tier_id: fusionScores.id,
      is_override: fusionScores.override
    });
    updateChart(demoHistory);
    updateMapSurveillance(33.7431, 73.0232, fusionScores.id);
  }
}

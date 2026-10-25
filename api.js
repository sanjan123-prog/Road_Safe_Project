/**
 * RoadSafe Reusable API Client
 * Automatically resolves API base URL:
 * - If running from http://localhost:8000: uses relative ""
 * - If running from file:/// or another port (e.g. Live Server :5500): points to http://localhost:8000
 */
(function(window) {
  "use strict";

  let BASE_URL = window.ROADSAFE_API_BASE || "";
  if (!BASE_URL) {
    if (window.location.protocol === "file:") {
      BASE_URL = "http://localhost:8000";
    } else if (window.location.hostname === "localhost" && window.location.port !== "8000") {
      BASE_URL = "http://localhost:8000";
    } else if (window.location.hostname === "127.0.0.1" && window.location.port !== "8000") {
      BASE_URL = "http://127.0.0.1:8000";
    }
  }

  async function request(endpoint, options = {}) {
    const url = `${BASE_URL}${endpoint}`;
    try {
      const response = await fetch(url, options);
      const contentType = response.headers.get("content-type") || "";
      const isJson = contentType.includes("application/json");
      const data = isJson ? await response.json() : await response.text();

      if (!response.ok) {
        let errorMsg = `HTTP ${response.status}: ${response.statusText}`;
        if (data && data.detail) {
          if (typeof data.detail === "object") {
            errorMsg = data.detail.message || JSON.stringify(data.detail);
          } else {
            errorMsg = data.detail;
          }
        }
        const err = new Error(errorMsg);
        err.status = response.status;
        err.data = data;
        throw err;
      }
      return data;
    } catch (err) {
      if (err.name === "TypeError" && (err.message.includes("fetch") || err.message.includes("network") || err.message.includes("Failed"))) {
        throw new Error("Cannot connect to RoadSafe backend at " + (BASE_URL || window.location.origin) + ". Please ensure 'python run.py' is running.");
      }
      throw err;
    }
  }

  const API = {
    getBaseUrl() {
      return BASE_URL;
    },

    getHealth() {
      return request("/api/health");
    },

    getModelStatus() {
      return request("/api/model-status");
    },

    getAnalyticsSummary() {
      return request("/api/analytics/summary");
    },

    getRiskMap() {
      return request("/api/risk-map");
    },

    getInspections(params = {}) {
      const query = new URLSearchParams();
      if (params.risk && params.risk !== "all") query.set("risk", params.risk);
      if (params.road_type && params.road_type !== "all") query.set("road_type", params.road_type);
      if (params.search) query.set("search", params.search);
      if (params.limit) query.set("limit", params.limit);
      if (params.offset) query.set("offset", params.offset);
      const qs = query.toString() ? `?${query.toString()}` : "";
      return request(`/api/inspections${qs}`);
    },

    getInspectionDetail(id) {
      return request(`/api/inspections/${encodeURIComponent(id)}`);
    },

    deleteInspection(id) {
      return request(`/api/inspections/${encodeURIComponent(id)}`, { method: "DELETE" });
    },

    analyzeRoad(formData) {
      return request("/api/analyze", {
        method: "POST",
        body: formData
      });
    }
  };

  window.RoadSafeAPI = API;
})(window);

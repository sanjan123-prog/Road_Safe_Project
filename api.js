/**
 * RoadSafe Reusable API Client
 * Uses relative API base paths by default, configurable via window.ROADSAFE_API_BASE.
 */
(function(window) {
  "use strict";

  const BASE_URL = window.ROADSAFE_API_BASE || "";

  async function request(endpoint, options = {}) {
    const url = `${BASE_URL}${endpoint}`;
    try {
      const response = await fetch(url, options);
      const isJson = (response.headers.get("content-type") || "").includes("application/json");
      const data = isJson ? await response.json() : await response.text();

      if (!response.ok) {
        const errorMsg = (data && data.detail) 
          ? (typeof data.detail === "object" ? (data.detail.message || JSON.stringify(data.detail)) : data.detail)
          : `HTTP ${response.status}: ${response.statusText}`;
        const err = new Error(errorMsg);
        err.status = response.status;
        err.data = data;
        throw err;
      }
      return data;
    } catch (err) {
      if (err.name === "TypeError" && err.message.includes("fetch")) {
        throw new Error("Cannot connect to RoadSafe backend server. Please verify the Python service is running.");
      }
      throw err;
    }
  }

  const API = {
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

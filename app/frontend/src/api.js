export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";
export const ERP_USER_ID = "USR_ERP_CONTROLLER";

function newId() {
  if (globalThis.crypto?.randomUUID) {
    return globalThis.crypto.randomUUID();
  }

  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function erpApiPath(path) {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `/ERP${normalized}`;
}

export async function postErpEvent(event) {
  const response = await fetch(`${API_BASE_URL}${erpApiPath("/api/erp/events")}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": event?.actorUserId || ERP_USER_ID,
      "X-Correlation-Id": event?.correlationId || event?.correlation_id || newId()
    },
    body: JSON.stringify(event)
  });

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(payload?.error || `${response.status} ${response.statusText}`);
  }

  return payload;
}

export function sendErpEvent(event) {
  postErpEvent(event).catch((error) => {
    console.warn("ERP event write failed", error);
  });
}

export async function getErpHealth() {
  const response = await fetch(`${API_BASE_URL}${erpApiPath("/api/erp/health")}`, {
    method: "GET",
    headers: {
      "Accept": "application/json"
    }
  });

  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }

  return response.json();
}

export async function getErpRecentEvents(limit = 20) {
  const response = await fetch(`${API_BASE_URL}${erpApiPath(`/api/erp/events/recent?limit=${encodeURIComponent(limit)}`)}`, {
    method: "GET",
    headers: {
      "Accept": "application/json"
    }
  });

  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }

  return response.json();
}

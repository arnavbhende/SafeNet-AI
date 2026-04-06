const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

async function requestJson(path, payload) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await response.json() : null;

  if (!response.ok) {
    const errorCode = data?.error?.code || "REQUEST_FAILED";
    const errorMessage = data?.error?.message || `Request failed with status ${response.status}`;
    const error = new Error(errorMessage);
    error.code = errorCode;
    throw error;
  }

  return data;
}

export async function evaluateOutput(payload) {
  return requestJson("/api/v1/evaluate", payload);
}

export async function optimizePrompt(payload) {
  return requestJson("/api/v1/optimize", payload);
}

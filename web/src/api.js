const API_BASE = import.meta.env.VITE_API_BASE || "";

export function assetUrl(path) {
  if (!path) return "";
  if (/^https?:\/\//.test(path)) return path;
  return `${API_BASE}${path}`;
}

async function readError(response) {
  let detail = `HTTP ${response.status}`;
  try {
    const body = await response.json();
    detail = body.detail || detail;
  } catch {
    // ignore
  }
  return detail;
}

export async function ocrContract(file) {
  const form = new FormData();
  form.append("file", file);

  const response = await fetch(`${API_BASE}/api/ocr`, {
    method: "POST",
    body: form,
  });

  if (!response.ok) {
    throw new Error(await readError(response));
  }

  return response.json();
}

export async function reviewContract(text, fields, focus = []) {
  const response = await fetch(`${API_BASE}/api/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, fields, focus, contract_id: "upload" }),
  });

  if (!response.ok) {
    throw new Error(await readError(response));
  }

  return response.json();
}

export async function negotiate(findings, goal = "让房东修改最关键的 2-3 条") {
  const response = await fetch(`${API_BASE}/api/negotiate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ findings, goal }),
  });

  if (!response.ok) {
    throw new Error(await readError(response));
  }

  return response.json();
}

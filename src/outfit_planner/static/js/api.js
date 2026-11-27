// Thin fetch wrapper around the REST API (see docs/api.md).
async function request(method, url, body) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error(`${method} ${url}: ${res.status}`);
  return res.json();
}

function qs(params) {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "" && v !== null) p.set(k, v);
  const s = p.toString();
  return s ? `?${s}` : "";
}

export const api = {
  categories: () => request("GET", "/api/categories"),
  outfits: (params = {}) => request("GET", `/api/outfits${qs(params)}`),
  outfit: (id) => request("GET", `/api/outfits/${id}`),
  setFavorite: (id, favorite) => request("PATCH", `/api/outfits/${id}`, { favorite }),
  items: (params = {}) => request("GET", `/api/items${qs(params)}`),
  item: (id) => request("GET", `/api/items/${id}`),
  setStatus: (id, status) => request("PATCH", `/api/items/${id}`, { status }),
  sync: () => request("POST", "/api/sync"),
};

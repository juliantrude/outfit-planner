// Small DOM helpers, toast and fullscreen viewer.
export function h(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === false || v == null) continue;
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (k === "class") node.className = v;
    else if (v === true) node.setAttribute(k, "");
    else node.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    node.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return node;
}

export function img(url, alt = "") {
  return h("img", { src: url, alt, loading: "lazy", decoding: "async", draggable: "false" });
}

let toastTimer;
export function toast(text, ms = 4000) {
  const t = document.getElementById("toast");
  t.textContent = text;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.hidden = true), ms);
}

export function showError(text) {
  const e = document.getElementById("error");
  e.textContent = text || "";
  e.hidden = !text;
}

export function openViewer(url, alt = "") {
  const v = document.getElementById("viewer");
  const i = document.getElementById("viewer-img");
  i.src = url;
  i.alt = alt;
  v.hidden = false;
}

export function closeViewer() {
  document.getElementById("viewer").hidden = true;
  document.getElementById("viewer-img").removeAttribute("src");
}

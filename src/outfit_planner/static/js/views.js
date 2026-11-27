// Views: each returns a DOM node (or fills the container) for a route.
import { api } from "./api.js";
import { h, img, openViewer } from "./ui.js";

const STATUS_LABEL = { ok: "OK", waesche: "Wäsche", kaputt: "Kaputt" };
const SOURCE_LABEL = { zukauf: "Zukauf", geplant: "geplant" };

export function home() {
  return h("div", { class: "home" },
    h("a", { href: "#/outfits" }, "Outfits"),
    h("a", { href: "#/items" }, "Meine Kleidung"));
}

function unavailableText(list) {
  const part = (s) => list.filter((u) => u.status === s).map((u) => u.name).join(", ");
  const parts = [];
  if (part("waesche")) parts.push(`Gerade in der Wäsche: ${part("waesche")}`);
  if (part("kaputt")) parts.push(`Kaputt: ${part("kaputt")}`);
  return parts.join(" · ");
}

function outfitTile(o, extra) {
  const dim = o.unavailable_items.length > 0;
  return h("a", { class: "tile" + (dim ? " dim" : ""), href: `#/outfit/${o.id}` },
    img(o.thumb_url, o.name),
    o.favorite && h("span", { class: "fav", "aria-label": "Favorit" }, "★"),
    dim && h("div", { class: "badges" }, h("span", { class: "badge waesche" }, "Teile nicht verfügbar")),
    h("div", { class: "name" }, o.name),
    extra && h("div", { class: "note" }, extra));
}

function itemTile(it, note) {
  const badges = [];
  if (SOURCE_LABEL[it.source]) badges.push(h("span", { class: `badge ${it.source}` }, SOURCE_LABEL[it.source]));
  if (it.status !== "ok") badges.push(h("span", { class: `badge ${it.status}` }, STATUS_LABEL[it.status]));
  return h("a", { class: "tile", href: `#/item/${it.id}` },
    img(it.thumb_url, it.name),
    badges.length > 0 && h("div", { class: "badges" }, badges),
    h("div", { class: "name" }, it.name),
    note && h("div", { class: "note" }, note));
}

export async function outfitsView(category) {
  // category: undefined → first category; "__fav" → favourites
  const cats = await api.categories();
  const favCount = cats.reduce((n, c) => n + c.favorite_count, 0);
  const current = category ?? (cats[0] ? cats[0].name : "__fav");
  const tab = (key, label, count) => h("a", { class: "btn" + (current === key ? " active" : ""), href: `#/outfits/${encodeURIComponent(key)}` },
    label, h("span", { class: "count" }, count));
  const tabs = h("div", { class: "tabs" },
    cats.map((c) => tab(c.name, c.name, c.count)),
    tab("__fav", "★ Favoriten", favCount));
  const params = current === "__fav" ? { favorite: "true" } : { category: current };
  const outfits = await api.outfits(params);
  return h("div", {}, tabs,
    outfits.length ? h("div", { class: "grid" }, outfits.map((o) => outfitTile(o)))
      : h("p", { class: "empty" }, current === "__fav" ? "Noch keine Favoriten." : "Keine Outfits."));
}

export async function outfitView(id) {
  const o = await api.outfit(id);
  const hint = unavailableText(o.unavailable_items);
  const star = h("button", { class: "btn", type: "button", "aria-pressed": String(o.favorite) }, o.favorite ? "★ Favorit" : "☆ Favorit");
  star.addEventListener("click", async () => {
    const upd = await api.setFavorite(o.id, !(star.getAttribute("aria-pressed") === "true"));
    star.setAttribute("aria-pressed", String(upd.favorite));
    star.textContent = upd.favorite ? "★ Favorit" : "☆ Favorit";
  });
  const hero = img(o.full_url, o.name);
  hero.loading = "eager";
  hero.className = "hero";
  hero.addEventListener("click", () => openViewer(o.full_url, o.name));
  return h("div", {},
    h("h2", {}, o.name, " ", h("small", { class: "count" }, `· ${o.category}`)),
    hint && h("p", { class: "hint" }, hint),
    h("div", { class: "detail" },
      h("div", {}, hero, h("div", { class: "row" }, star)),
      h("div", {}, h("h3", {}, "Kleidungsstücke"),
        o.items.length ? h("div", { class: "grid" }, o.items.map((it) => itemTile(it, it.note)))
          : h("p", { class: "empty" }, "Für dieses Outfit sind keine Kleidungsstücke hinterlegt."))));
}

const FILTERS = [
  ["alle", "Alle", {}],
  ["besitz", "Besitz", { source: "besitz" }],
  ["zukauf", "Zukauf", { source: "zukauf" }],
  ["waesche", "Wäsche", { status: "waesche" }],
  ["kaputt", "Kaputt", { status: "kaputt" }],
];

export async function itemsView(filter = "alle", q = "", onChange) {
  const spec = FILTERS.find((f) => f[0] === filter) ?? FILTERS[0];
  let items;
  if (spec[0] === "zukauf") {
    // "Zukauf" also includes planned items.
    const [a, b] = await Promise.all([api.items({ source: "zukauf", q }), api.items({ source: "geplant", q })]);
    items = [...b, ...a];
  } else {
    items = await api.items({ ...spec[2], q });
  }
  const grid = h("div", { class: "grid" }, items.map((it) => itemTile(it)));
  const chips = h("div", { class: "chips" },
    FILTERS.map(([key, label]) => h("button", { class: "btn" + (key === spec[0] ? " active" : ""), type: "button", onclick: () => onChange(key, search.value) }, label)));
  const search = h("input", { type: "search", placeholder: "Suchen…", value: q, "aria-label": "Suchen" });
  let timer;
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => onChange(spec[0], search.value, true), 300);
  });
  chips.append(search);
  return h("div", {}, chips, items.length ? grid : h("p", { class: "empty" }, "Nichts gefunden."));
}

export async function itemView(id) {
  const it = await api.item(id);
  const hero = img(it.full_url, it.name);
  hero.loading = "eager";
  hero.className = "hero";
  hero.addEventListener("click", () => openViewer(it.full_url, it.name));
  const statusBtns = h("div", { class: "row status-btns" });
  const render = (status) => {
    statusBtns.replaceChildren(...Object.entries(STATUS_LABEL).map(([s, label]) =>
      h("button", { class: `btn s-${s}` + (s === status ? " active" : ""), type: "button", "aria-pressed": String(s === status),
        onclick: async () => { const u = await api.setStatus(it.id, s); render(u.status); } }, label)));
  };
  render(it.status);
  const byCat = new Map();
  for (const o of it.outfits) {
    if (!byCat.has(o.category)) byCat.set(o.category, []);
    byCat.get(o.category).push(o);
  }
  const groups = [...byCat].map(([cat, list]) =>
    h("section", {}, h("h3", {}, cat), h("div", { class: "grid" }, list.map((o) => outfitTile(o, o.note)))));
  return h("div", {},
    h("h2", {}, it.name, SOURCE_LABEL[it.source] && h("span", { class: `badge ${it.source}` }, SOURCE_LABEL[it.source])),
    h("div", { class: "detail" },
      h("div", {}, hero, statusBtns),
      h("div", {}, h("h3", {}, "Outfits mit diesem Teil"),
        groups.length ? groups : h("p", { class: "empty" }, "Dieses Teil kommt in keinem Outfit vor."))));
}

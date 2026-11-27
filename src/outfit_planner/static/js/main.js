// Entry point: hash router, top bar, sync button.
import { api } from "./api.js";
import { closeViewer, showError, toast } from "./ui.js";
import { home, itemView, itemsView, outfitView, outfitsView } from "./views.js";

const view = document.getElementById("view");
let token = 0;

function parse(hash) {
  const parts = hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decodeURIComponent);
  return parts;
}

async function render() {
  const my = ++token;
  closeViewer();
  const [page, arg] = parse(location.hash);
  document.getElementById("mode-outfits").classList.toggle("active", page === "outfits" || page === "outfit");
  document.getElementById("mode-items").classList.toggle("active", page === "items" || page === "item");
  document.getElementById("back").hidden = !page;
  try {
    let node;
    if (page === "outfits") node = await outfitsView(arg);
    else if (page === "outfit") node = await outfitView(arg);
    else if (page === "items") node = await itemsView(...itemsState(), onItemsChange);
    else if (page === "item") node = await itemView(arg);
    else node = home();
    if (my !== token) return;
    view.replaceChildren(node);
    showError("");
    if (!(page === "items" && searchFocus)) window.scrollTo(0, 0);
  } catch (err) {
    if (my !== token) return;
    console.error(err);
    showError("Der Server ist gerade nicht erreichbar. Bitte später erneut versuchen.");
  }
}

// Items filter/search state lives in memory so the back button restores it.
let filter = "alle", query = "", searchFocus = false;
const itemsState = () => [filter, query];
async function onItemsChange(f, q, fromSearch = false) {
  filter = f;
  query = q;
  searchFocus = fromSearch;
  await render();
  if (fromSearch) {
    const input = view.querySelector("input[type=search]");
    input.focus();
    input.setSelectionRange(q.length, q.length);
  }
  searchFocus = false;
}

document.getElementById("back").addEventListener("click", () => {
  if (history.length > 1) history.back();
  else location.hash = "#/";
});
document.getElementById("viewer").addEventListener("click", closeViewer);
document.getElementById("viewer-close").addEventListener("click", closeViewer);

const syncBtn = document.getElementById("sync");
syncBtn.addEventListener("click", async () => {
  syncBtn.disabled = true;
  try {
    const r = await api.sync();
    let text = `Eingelesen: ${r.items_present} Kleidungsstücke (+${r.items_added}/−${r.items_removed}), ${r.outfits_present} Outfits (+${r.outfits_added}/−${r.outfits_removed})`;
    if (r.problems.length) text += `, ${r.problems.length} Probleme`;
    toast(text);
    await render();
  } catch (err) {
    console.error(err);
    showError("Neu einlesen fehlgeschlagen – der Server ist nicht erreichbar.");
  } finally {
    syncBtn.disabled = false;
  }
});

window.addEventListener("hashchange", render);
render();

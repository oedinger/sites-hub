#!/usr/bin/env python3
"""Build the Personal Hub preview (spec v1.0, 30.11.2026) from the verified live
catalog. Output: preview/index.html + manifest + PNG icons.
Icons: local Lucide SVGs in preview/icons/ (lucide-static 0.469.0), inlined.
No external requests at runtime, no framework, static only.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(HERE, "icons")

# Catalog extracted from the live site (verified 30/11 23:15, HTTP 200).
# Order = the live site's display order. Descriptions = the live site's text.
CATALOG = [
    {"id": "portfolio", "title": "תיק ההשקעות",
     "description": "מצב התיק, פוזיציות, GARP ודוח יומי",
     "href": "https://portfolio.oedinger.stream/",
     "icon": "chart-no-axes-combined", "accent": "#059669", "iconBackground": "#DCFCE7",
     "category": "כספים", "en": "portfolio investments stocks garp"},
    {"id": "homework", "title": "שיעורי בית",
     "description": "מעקב שיעורי הבית של הילדים",
     "href": "https://homework.oedinger.stream/",
     "icon": "book-open", "accent": "#2563EB", "iconBackground": "#DBEAFE",
     "category": "ילדים", "en": "homework school kids tasks"},
    {"id": "workout", "title": "אימונים",
     "description": "מעקב אימוני כוח — A ו־C",
     "href": "https://workout.oedinger.stream/",
     "icon": "dumbbell", "accent": "#EA580C", "iconBackground": "#FFEDD5",
     "category": "בריאות", "en": "workout gym training strength"},
    {"id": "hotels", "title": "מלונות בחו״ל",
     "description": "מלונות משפחתיים בחו״ל — ויליניה בסלובניה בראש",
     "href": "https://hotels-d71.pages.dev/",
     "icon": "plane", "accent": "#0284C7", "iconBackground": "#E0F2FE",
     "category": "נסיעות", "en": "hotels travel vacation family"},
    {"id": "homes", "title": "חיפוש דירות",
     "description": "בתי קרקע ומגרשים ברעננה, הרצליה וכפר סבא — כרטיסים עם תמונות ומפה לכל עיר, סריקה יומית",
     "href": "https://homes.oedinger.stream/",
     "icon": "house", "accent": "#7C3AED", "iconBackground": "#EDE9FE",
     "category": "נדל״ן", "en": "homes houses real estate search"},
    {"id": "restaurants", "title": "מסעדות מומלצות",
     "description": "שבע מסעדות מומלצות — בל עמי בראש, עם סינון לפי סוג",
     "href": "https://restaurants.oedinger.stream/",
     "icon": "utensils", "accent": "#D97706", "iconBackground": "#FEF3C7",
     "category": "אוכל", "en": "restaurants food recommended"},
    {"id": "movies", "title": "סרטים לראות",
     "description": "רשימת הסרטים — Highest 2 Lowest בראש, עם תקציר ואיפה רואים",
     "href": "https://movies-3gc.pages.dev/",
     "icon": "clapperboard", "accent": "#9333EA", "iconBackground": "#F3E8FF",
     "category": "בידור", "en": "movies watch list films"},
    {"id": "weight", "title": "מעקב משקל",
     "description": "גרף משקל יומי — נמצא באפליקציית Muse",
     "href": None,
     "icon": "scale", "accent": "#DB2777", "iconBackground": "#FCE7F3",
     "category": "בריאות", "en": "weight scale health tracking"},
    {"id": "smarthome", "title": "הבית החכם",
     "description": "Home Assistant — תריסים, דוד, שואב ומצלמות",
     "href": "https://ha.oedinger.stream/",
     "icon": "lamp-ceiling", "accent": "#0891B2", "iconBackground": "#CFFAFE",
     "category": "בית", "en": "smart home assistant devices"},
]


def svg(name, cls=""):
    with open(os.path.join(ICONS, name + ".svg"), encoding="utf-8") as f:
        text = f.read()
    # strip the license comment + lucide class, keep the paths
    text = text.replace("<!-- @license lucide-static v0.469.0 - ISC -->\n", "")
    text = text.replace('class="lucide lucide-%s"' % name,
                        'class="lucide %s" aria-hidden="true"' % cls)
    return text


HTML = """<!DOCTYPE html>
<html lang="he" dir="rtl" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="כל מה שחשוב, במקום אחד">
<meta name="theme-color" content="#F3F5F9" id="theme-color-meta">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="My Hub">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icon-180.png">
<title>My Hub — כל העולם שלי</title>
<script>
/* Theme before first paint: stored choice, else OS. No flash. */
(function () {
  var stored = null;
  try { stored = localStorage.getItem("hub:theme"); } catch (e) {}
  var mode = stored || "system";
  var dark = mode === "dark" || (mode === "system" &&
    window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  document.documentElement.setAttribute("data-theme-mode", mode);
  var meta = document.getElementById("theme-color-meta");
  if (meta) meta.setAttribute("content", dark ? "#101827" : "#F3F5F9");
})();
</script>
<style>
:root{
  --bg:#F3F5F9; --card:#FFFFFF; --text:#172033; --secondary:#64748B;
  --border:#E2E8F0; --shadow:0 1px 3px rgba(23,32,51,.08);
  --shadow-hover:0 6px 18px rgba(23,32,51,.12);
  --focus:#2563EB; --chip:#E2E8F0;
}
html[data-theme="dark"]{
  --bg:#101827; --card:#1D293B; --text:#F1F5F9; --secondary:#A4B1C5;
  --border:#344258; --shadow:0 1px 3px rgba(0,0,0,.35);
  --shadow-hover:0 6px 18px rgba(0,0,0,.45);
  --focus:#7DB4F9; --chip:#344258;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--bg); color:var(--text);
  font-family:system-ui,-apple-system,"Segoe UI",Arial,"Noto Sans Hebrew",sans-serif;
  min-height:100vh;
}
.wrap{max-width:1120px;margin:0 auto;padding:24px 16px 48px}
@media (min-width:900px){.wrap{padding:32px 32px 64px}}
header{display:flex;align-items:center;gap:12px;margin-bottom:20px}
.logo{
  width:44px;height:44px;min-width:44px;border-radius:12px;
  background:var(--text);color:var(--bg);
  display:flex;align-items:center;justify-content:center;
  font-size:24px;font-weight:800;line-height:1;
}
header h1{font-size:22px;font-weight:700;margin:0;flex:1}
.theme-toggle{
  width:44px;height:44px;min-width:44px;border-radius:12px;
  border:1px solid var(--border);background:var(--card);color:var(--text);
  display:flex;align-items:center;justify-content:center;cursor:pointer;
  padding:0;transition:box-shadow 150ms ease,transform 150ms ease;
}
.theme-toggle:hover{box-shadow:var(--shadow-hover)}
.theme-toggle:active{transform:scale(.96)}
.theme-toggle svg{width:22px;height:22px}
.hero{margin:4px 0 20px}
.hero h2{font-size:28px;line-height:1.25;font-weight:800;margin:0 0 4px}
@media (min-width:900px){.hero h2{font-size:32px}}
.hero p{font-size:15px;color:var(--secondary);margin:0}
.search{position:relative;margin-bottom:18px}
.search .search-icon{
  position:absolute;top:50%;inset-inline-start:14px;transform:translateY(-50%);
  width:20px;height:20px;color:var(--secondary);pointer-events:none;
}
.search input{
  width:100%;height:48px;border:1px solid var(--border);border-radius:14px;
  background:var(--card);color:var(--text);font:inherit;font-size:16px;
  padding:0 44px;
}
.search input::placeholder{color:var(--secondary)}
.search .clear{
  position:absolute;top:50%;inset-inline-end:6px;transform:translateY(-50%);
  width:36px;height:36px;border:0;border-radius:10px;background:transparent;
  color:var(--secondary);display:none;align-items:center;justify-content:center;cursor:pointer;
}
.search .clear.visible{display:flex}
.search .clear svg{width:18px;height:18px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
@media (min-width:600px){.grid{grid-template-columns:repeat(3,1fr)}}
@media (min-width:900px){.grid{grid-template-columns:repeat(4,1fr);gap:18px}}
.card{
  position:relative;min-height:120px;background:var(--card);
  border:1px solid var(--border);border-radius:16px;padding:14px 16px;
  box-shadow:var(--shadow);
  transition:box-shadow 150ms ease,transform 150ms ease;
}
@media (min-width:900px){.card{padding:16px}}
.card:hover{box-shadow:var(--shadow-hover);transform:translateY(-2px)}
.card:active{transform:scale(.98)}
.card:focus-within{outline:2px solid var(--focus);outline-offset:2px}
.card-link{
  position:absolute;inset:0;border-radius:16px;text-decoration:none;color:inherit;
}
.card-link:focus{outline:none}
.card-top{display:flex;align-items:flex-start;justify-content:space-between;margin-bottom:10px}
.app-icon{
  width:44px;height:44px;min-width:44px;border-radius:12px;
  display:flex;align-items:center;justify-content:center;
}
.app-icon svg{width:24px;height:24px}
.exit-arrow{width:20px;height:20px;color:var(--secondary);margin-top:2px}
.card h3{font-size:16px;font-weight:600;margin:0 0 4px;line-height:1.35}
.card p{font-size:13px;line-height:1.5;color:var(--secondary);margin:0}
@media (min-width:900px){.card p{font-size:14px}}
.fav{
  position:absolute;top:10px;inset-inline-start:10px;z-index:2;
  width:36px;height:36px;border:0;border-radius:10px;background:transparent;
  color:var(--secondary);display:flex;align-items:center;justify-content:center;cursor:pointer;
}
.fav svg{width:20px;height:20px}
.fav[aria-pressed="true"]{color:#D97706}
.fav[aria-pressed="true"] svg{fill:#D97706}
.card.muted{opacity:.75}
.card.muted .app-icon{filter:grayscale(.4)}
.empty{display:none;text-align:center;padding:48px 16px}
.empty.visible{display:block}
.empty p{font-size:16px;color:var(--secondary);margin:0 0 16px}
.empty button{
  height:44px;padding:0 20px;border-radius:12px;border:1px solid var(--border);
  background:var(--card);color:var(--text);font:inherit;font-size:15px;cursor:pointer;
}
footer{text-align:center;color:var(--secondary);font-size:13px;margin-top:36px}
.visually-hidden{
  position:absolute;width:1px;height:1px;overflow:hidden;
  clip:rect(0 0 0 0);white-space:nowrap;
}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
@media (prefers-reduced-motion:reduce){
  *{transition:none !important;transform:none !important}
}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="logo" aria-hidden="true">O</div>
    <h1>My Hub</h1>
    <button class="theme-toggle" id="theme-toggle" type="button"
      aria-label="החלפת ערכת נושא"></button>
  </header>
  <div class="hero">
    <h2>כל העולם שלי.</h2>
    <p>כל מה שחשוב, במקום אחד</p>
  </div>
  <div class="search" role="search">
    <label class="visually-hidden" for="search-input">חיפוש אפליקציות</label>
    <span class="search-icon">__SEARCH_ICON__</span>
    <input id="search-input" type="search" placeholder="חיפוש אפליקציה…"
      autocomplete="off" enterkeyhint="search">
    <button class="clear" id="search-clear" type="button" aria-label="ניקוי חיפוש">__X_ICON__</button>
  </div>
  <main class="grid" id="app-grid" aria-live="polite"></main>
  <div class="empty" id="empty-state">
    <p>לא נמצאו אפליקציות</p>
    <button id="empty-clear" type="button">ניקוי חיפוש</button>
  </div>
  <footer>דף מרכזי לכל האתרים של אורן</footer>
</div>
<script>
var CATALOG = __CATALOG__;
var ICONS = __ICONS__;
var THEME_ICONS = __THEME_ICONS__;

function storeGet(key) {
  try { return localStorage.getItem(key); } catch (e) { return null; }
}
function storeSet(key, value) {
  try { localStorage.setItem(key, value); } catch (e) {}
}

var favorites = {};
try {
  (JSON.parse(storeGet("hub:favorites") || "[]") || []).forEach(function (id) {
    favorites[id] = true;
  });
} catch (e) {}

var themeMode = document.documentElement.getAttribute("data-theme-mode") || "system";

function applyTheme(mode) {
  themeMode = mode;
  var dark = mode === "dark" || (mode === "system" &&
    window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  document.documentElement.setAttribute("data-theme-mode", mode);
  var meta = document.getElementById("theme-color-meta");
  if (meta) meta.setAttribute("content", dark ? "#101827" : "#F3F5F9");
  renderThemeButton();
  storeSet("hub:theme", mode);
}

function renderThemeButton() {
  var btn = document.getElementById("theme-toggle");
  var next = themeMode === "light" ? "dark" : themeMode === "dark" ? "system" : "light";
  var names = {light: "בהיר", dark: "כהה", system: "לפי המערכת"};
  btn.innerHTML = THEME_ICONS[themeMode];
  btn.setAttribute("aria-label", "ערכת נושא: " + names[themeMode] + " — לחיצה מחליפה ל" + names[next]);
  btn.setAttribute("title", "ערכת נושא: " + names[themeMode]);
  btn.dataset.next = next;
}

document.getElementById("theme-toggle").addEventListener("click", function () {
  applyTheme(this.dataset.next || "dark");
});
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
  if (themeMode === "system") applyTheme("system");
});

function matches(app, q) {
  if (!q) return true;
  q = q.trim().toLowerCase();
  var hay = [app.title, app.description, app.category, app.en || ""].join(" ").toLowerCase();
  return q.split(/\\s+/).every(function (w) { return hay.indexOf(w) !== -1; });
}

function render() {
  var q = document.getElementById("search-input").value || "";
  var grid = document.getElementById("app-grid");
  var list = CATALOG.filter(function (app) { return matches(app, q); });
  var favs = list.filter(function (app) { return favorites[app.id]; });
  var rest = list.filter(function (app) { return !favorites[app.id]; });
  var ordered = favs.concat(rest);
  grid.innerHTML = "";
  ordered.forEach(function (app) {
    var card = document.createElement("article");
    card.className = "card" + (app.href ? "" : " muted");
    var top = document.createElement("div");
    top.className = "card-top";
    var icon = document.createElement("div");
    icon.className = "app-icon";
    icon.style.background = app.iconBackground;
    icon.style.color = app.accent;
    icon.innerHTML = ICONS[app.icon];
    top.appendChild(icon);
    if (app.href) {
      var arrow = document.createElement("span");
      arrow.className = "exit-arrow";
      arrow.innerHTML = ICONS["arrow-up-left"];
      top.appendChild(arrow);
    }
    card.appendChild(top);
    var h = document.createElement("h3");
    h.textContent = app.title;
    card.appendChild(h);
    var p = document.createElement("p");
    p.textContent = app.description + (app.href ? "" : " — אין קישור");
    card.appendChild(p);
    if (app.href) {
      var a = document.createElement("a");
      a.className = "card-link";
      a.href = app.href;
      a.setAttribute("aria-label", app.title + " — " + app.description);
      card.appendChild(a);
    } else {
      card.setAttribute("aria-label", app.title + " — " + app.description + " — אין קישור");
    }
    var fav = document.createElement("button");
    fav.className = "fav";
    fav.type = "button";
    fav.setAttribute("aria-pressed", favorites[app.id] ? "true" : "false");
    fav.setAttribute("aria-label", (favorites[app.id] ? "הסרת " : "סימון ") + app.title + " כמועדף");
    fav.innerHTML = ICONS["star"];
    fav.addEventListener("click", function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (favorites[app.id]) { delete favorites[app.id]; }
      else { favorites[app.id] = true; }
      storeSet("hub:favorites", JSON.stringify(Object.keys(favorites)));
      render();
    });
    card.appendChild(fav);
    grid.appendChild(card);
  });
  document.getElementById("empty-state").classList.toggle("visible", ordered.length === 0);
  var clear = document.getElementById("search-clear");
  clear.classList.toggle("visible", q.trim().length > 0);
}

document.getElementById("search-input").addEventListener("input", render);
function clearSearch() {
  document.getElementById("search-input").value = "";
  render();
  document.getElementById("search-input").focus();
}
document.getElementById("search-clear").addEventListener("click", clearSearch);
document.getElementById("empty-clear").addEventListener("click", clearSearch);

renderThemeButton();
render();
</script>
</body>
</html>
"""

theme_icons = {"light": svg("sun"), "dark": svg("moon"), "system": svg("monitor")}
app_icons = {a["icon"]: svg(a["icon"]) for a in CATALOG}
app_icons["arrow-up-left"] = svg("arrow-up-left")
app_icons["star"] = svg("star")

html = (HTML
        .replace("__SEARCH_ICON__", svg("search"))
        .replace("__X_ICON__", svg("x"))
        .replace("__CATALOG__", json.dumps(CATALOG, ensure_ascii=False))
        .replace("__ICONS__", json.dumps(app_icons, ensure_ascii=False))
        .replace("__THEME_ICONS__", json.dumps(theme_icons, ensure_ascii=False)))

with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
    f.write(html)

manifest = {
    "name": "My Hub",
    "short_name": "Hub",
    "description": "כל מה שחשוב, במקום אחד",
    "start_url": "/",
    "display": "standalone",
    "dir": "rtl",
    "lang": "he",
    "theme_color": "#F3F5F9",
    "background_color": "#F3F5F9",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
    ],
}
with open(os.path.join(HERE, "manifest.webmanifest"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print("built index.html:", len(html), "bytes")

// Around the Year(s): one photo from the same spot, shown on a year circle.
// No dependencies, just Node (>= 18).
//
//   data/config.json            password, secret, owner's name - never committed
//   data/photos/YYYY-MM-DD.jpg  the photos (YYYY-MM-DD-2.jpg, -3 ... for more on one day) - never committed
//   data/house/house-pencil.svg the house drawing in the circle - never committed
//
// One shared password. A device that entered it once stays logged in (signed cookie,
// renewed on every visit). Without it nothing but the login page is served.
// The photo folder is read on each request (short cache), so new uploads need no restart.

const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const ROOT = __dirname;
const DATA_DIR = process.env.DATA_DIR || path.join(ROOT, "data");
const PUBLIC_DIR = path.join(ROOT, "public");
const PHOTO_DIR = path.join(DATA_DIR, "photos");
const HOUSE_FILE = path.join(DATA_DIR, "house", "house-pencil.svg");
const PORT = Number(process.env.PORT || 3000);
const COOKIE = "aty_auth";
const COOKIE_DAYS = 400; // browsers keep a cookie at most 400 days; it is renewed on every visit

// ---------- config ----------

const CONFIG_FILE = path.join(DATA_DIR, "config.json");
const config = fs.existsSync(CONFIG_FILE) ? JSON.parse(fs.readFileSync(CONFIG_FILE, "utf8")) : {};
if (process.env.PASSWORD) config.password = process.env.PASSWORD;
if (process.env.SECRET) config.secret = process.env.SECRET;
if (process.env.OWNER_NAME) config.ownerName = process.env.OWNER_NAME;
if (!config.password || String(config.password).length < 8) throw new Error("No password (min. 8 characters): data/config.json 'password' (see config.example.json) or PASSWORD");
if (!config.secret || config.secret.length < 16) throw new Error("No secret (min. 16 characters): data/config.json 'secret' or SECRET");
const OWNER = String(config.ownerName || "").trim().slice(0, 40);

// ---------- reference codes: the user sees the code, the log has the details ----------

function refCode() {
  return crypto.randomBytes(3).toString("hex").toUpperCase();
}
function logRef(ref, what, detail) {
  console.error(`[${new Date().toISOString()}] ref ${ref}: ${what}${detail ? " | " + detail : ""}`);
}

// ---------- login cookie ----------

function sign(text) {
  return crypto.createHmac("sha256", config.secret).update(text).digest("base64url");
}
function safeEqual(a, b) {
  const ha = crypto.createHash("sha256").update(String(a)).digest();
  const hb = crypto.createHash("sha256").update(String(b)).digest();
  return crypto.timingSafeEqual(ha, hb);
}
const pwTag = () => sign("pw:" + config.password).slice(0, 12); // new password = logged out everywhere
const AUTH_VALUE = sign("auth." + pwTag());
function cookies(req) {
  const out = {};
  for (const c of (req.headers.cookie || "").split(";")) {
    const i = c.indexOf("=");
    if (i > 0) out[c.slice(0, i).trim()] = c.slice(i + 1).trim();
  }
  return out;
}
function authCookie(req, value, days = COOKIE_DAYS) {
  const secure = req.headers["x-forwarded-proto"] === "https" ? "; Secure" : "";
  return `${COOKIE}=${value}; Path=/; Max-Age=${days * 86400}; HttpOnly; SameSite=Lax${secure}`;
}
function isLoggedIn(req) {
  const v = cookies(req)[COOKIE];
  return !!v && safeEqual(v, AUTH_VALUE);
}

// Brute-force protection: 10 wrong passwords per 15 min per IP.
const attempts = new Map();
function clientIp(req) {
  const fwd = req.headers["x-forwarded-for"];
  return (fwd ? fwd.split(",")[0] : req.socket.remoteAddress || "").trim();
}
function tooManyAttempts(ip) {
  const a = attempts.get(ip);
  return a && a.reset > Date.now() && a.count >= 10;
}
function noteFailure(ip) {
  const a = attempts.get(ip);
  if (!a || a.reset < Date.now()) attempts.set(ip, { count: 1, reset: Date.now() + 15 * 60e3 });
  else a.count++;
}
setInterval(() => {
  for (const [ip, a] of attempts) if (a.reset < Date.now()) attempts.delete(ip);
}, 3600e3).unref();

// ---------- photos ----------
// File names: YYYY-MM-DD.jpg, then YYYY-MM-DD-2.jpg, -3 ... for more photos of the same day.
// Anything else is ignored and logged once (hidden files like .DS_Store silently).

const PHOTO_NAME = /^(\d{4})-(\d{2})-(\d{2})(?:-(\d{1,2}))?\.(jpe?g)$/i;
const loggedNames = new Set();
function logOnce(key, text) {
  if (loggedNames.has(key)) return;
  loggedNames.add(key);
  console.warn(`[${new Date().toISOString()}] ${text}`);
}
function realDate(y, m, d) {
  const t = new Date(Date.UTC(y, m - 1, d));
  return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d;
}
let photoCache = { at: 0, list: null };
function scanPhotos() {
  if (photoCache.list && Date.now() - photoCache.at < 3000) return photoCache.list;
  let names = [];
  try {
    names = fs.readdirSync(PHOTO_DIR);
  } catch (err) {
    if (err.code !== "ENOENT") throw err;
    logOnce("nodir", `photos folder ${PHOTO_DIR} does not exist yet: showing no photos`);
  }
  const list = [];
  for (const name of names) {
    if (name.startsWith(".")) continue;
    const m = PHOTO_NAME.exec(name);
    if (!m) { logOnce("name:" + name, `ignored photo file "${name}": the name is not YYYY-MM-DD.jpg or YYYY-MM-DD-2.jpg`); continue; }
    const [y, mo, d, n] = [Number(m[1]), Number(m[2]), Number(m[3]), Number(m[4] || 1)];
    if (!realDate(y, mo, d)) { logOnce("date:" + name, `ignored photo file "${name}": ${m[1]}-${m[2]}-${m[3]} is not a real date`); continue; }
    if (m[4] && (n < 2 || m[4].startsWith("0"))) { logOnce("num:" + name, `ignored photo file "${name}": the number after the date must be 2 or more`); continue; }
    list.push({ file: name, year: y, month: mo, day: d, n });
  }
  list.sort((a, b) => a.month - b.month || a.day - b.day || a.year - b.year || a.n - b.n || (a.file < b.file ? -1 : 1));
  photoCache = { at: Date.now(), list };
  return list;
}

// ---------- responses ----------

const TYPES = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8",
};
const CSP = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";

function send(res, status, body, headers = {}) {
  res.writeHead(status, {
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
    "Content-Security-Policy": CSP, "X-Robots-Tag": "noindex, nofollow", ...headers,
  });
  res.end(body);
}
const json = (res, obj, status = 200, headers = {}) =>
  send(res, status, JSON.stringify(obj), { "Content-Type": "application/json", "Cache-Control": "no-store", ...headers });
function sendFile(res, file, headers = {}) {
  fs.readFile(file, (err, buf) => {
    if (err) {
      const ref = refCode();
      logRef(ref, "file could not be read", `${file}: ${err.code || err.message}`);
      return send(res, 404, "Not found (code " + ref + ")", { "Content-Type": "text/plain; charset=utf-8", "X-Ref": ref });
    }
    send(res, 200, buf, { "Content-Type": TYPES[path.extname(file).toLowerCase()] || "application/octet-stream", ...headers });
  });
}
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
function sendPage(res, name, headers = {}) {
  const html = fs.readFileSync(path.join(PUBLIC_DIR, name), "utf8").replaceAll("{{OWNER}}", esc(OWNER));
  send(res, 200, html, { "Content-Type": TYPES[".html"], "Cache-Control": "no-store", ...headers });
}
function readBody(req, limit = 2000) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (c) => {
      data += c;
      if (data.length > limit) { reject(new Error("too big")); req.destroy(); }
    });
    req.on("end", () => resolve(data));
    req.on("error", reject);
  });
}

// Problems seen in the browser (a photo that doesn't load, ...) are logged here under the
// code the user sees. Small and limited, only for logged-in devices.
let reports = { minute: 0, count: 0 };
function acceptReport() {
  const minute = Math.floor(Date.now() / 60e3);
  if (reports.minute !== minute) reports = { minute, count: 0 };
  return ++reports.count <= 30;
}

// ---------- routes ----------
//   /assets/<file>          styles, fonts, login script, icon (public, no data)
//   /                       login page, or the year circle once logged in
//   POST /login             {password}
//   /app.js                 the page logic (logged in)
//   /api/photos             the list of photos (logged in)
//   /photos/<file>          one photo (logged in)
//   /house.svg              the house drawing (logged in)
//   POST /api/report        {ref, what, detail}: a problem seen in the browser (logged in)

const ASSET = /^[\w-]+\.(css|js|svg|woff2|txt)$/;

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, "http://x");
    const p = url.pathname;

    if (p.startsWith("/assets/")) {
      const name = p.slice("/assets/".length);
      const sub = name.startsWith("fonts/") ? name.slice(6) : name;
      if (!ASSET.test(sub) || name === "app.js") return send(res, 404, "Not found");
      const cache = name.startsWith("fonts/") ? "public, max-age=31536000, immutable" : "no-cache";
      return sendFile(res, path.join(PUBLIC_DIR, ...name.split("/")), { "Cache-Control": cache });
    }

    if (p === "/login" && req.method === "POST") {
      const ip = clientIp(req);
      if (tooManyAttempts(ip)) return json(res, { error: "too-many" }, 429);
      let pw = "";
      try { pw = String(JSON.parse(await readBody(req)).password || ""); } catch { return json(res, { error: "bad-request" }, 400); }
      if (!safeEqual(pw.trim(), String(config.password).trim())) { noteFailure(ip); return json(res, { error: "wrong" }, 401); }
      return send(res, 204, "", { "Set-Cookie": authCookie(req, AUTH_VALUE) });
    }
    if (p === "/logout" && req.method === "POST") {
      return send(res, 204, "", { "Set-Cookie": authCookie(req, "", 0) });
    }

    const loggedIn = isLoggedIn(req);
    if (p === "/" && req.method === "GET") {
      if (!loggedIn) return sendPage(res, "login.html");
      return sendPage(res, "app.html", { "Set-Cookie": authCookie(req, AUTH_VALUE) }); // renewed: stays logged in
    }
    if (!loggedIn) return json(res, { error: "login" }, 401);

    if (p === "/app.js") return sendFile(res, path.join(PUBLIC_DIR, "app.js"), { "Cache-Control": "no-cache" });

    if (p === "/api/photos") {
      const list = scanPhotos().map(({ file, year, month, day }) => ({ file, year, month, day }));
      return json(res, { photos: list });
    }

    if (p.startsWith("/photos/")) {
      const name = decodeURIComponent(p.slice("/photos/".length));
      const m = PHOTO_NAME.exec(name);
      if (!m || name.includes("/")) return send(res, 404, "Not found");
      return sendFile(res, path.join(PHOTO_DIR, name), { "Cache-Control": "private, max-age=86400" });
    }

    if (p === "/house.svg") {
      return sendFile(res, HOUSE_FILE, { "Cache-Control": "private, max-age=3600" });
    }

    if (p === "/api/report" && req.method === "POST") {
      if (!acceptReport()) return send(res, 204, "");
      let b = {};
      try { b = JSON.parse(await readBody(req, 1500)); } catch { return send(res, 204, ""); }
      const clean = (v, n) => String(v ?? "").replace(/[\u0000-\u001f]/g, " ").slice(0, n);
      const ref = /^[0-9A-F]{6}$/.test(b.ref) ? b.ref : refCode();
      logRef(ref, "in the browser: " + clean(b.what, 80), clean(b.detail, 300) + " | " + clean(req.headers["user-agent"], 120));
      return send(res, 204, "");
    }

    return send(res, 404, "Not found");
  } catch (err) {
    const ref = refCode();
    logRef(ref, `${req.method} ${req.url} failed`, err && err.stack ? err.stack : String(err));
    if (!res.headersSent) json(res, { error: "server", ref }, 500);
    else res.end();
  }
});

if (require.main === module) {
  server.listen(PORT, () => {
    let n = "?";
    try { n = scanPhotos().length; } catch (err) { logRef(refCode(), "photos folder can't be read", String(err)); }
    console.log(`Around the Year on http://localhost:${PORT}  (${n} photo${n === 1 ? "" : "s"} in ${PHOTO_DIR})`);
  });
}
module.exports = { server, PHOTO_NAME };

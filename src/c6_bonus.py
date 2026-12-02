from dg import *

BONUS = [

L("oauth", "B1 · OAuth", "U9V4fBgfd1Q", "OAuth 2.0: Authorization Code Flow",
  "<b>OAuth 2.0</b> lets an app access your data on another service (Google, GitHub) <b>without ever seeing your password</b>. You log in at Google, approve the permissions, and the app gets a limited, expiring <b>access token</b>.",
  [
  h("The problem"),
  p("A photo-printing app wants your Google Photos. The bad old way: give the app your Google password. Then it has full access to everything, forever, and you can't revoke it without changing your password. OAuth fixes this with <b>delegated, scoped, revocable</b> access."),
  analogy("A hotel key card. Reception (Google) checks your ID once and gives the valet (the app) a card that opens only the parking garage (scope), and only until checkout (expiry). The valet never gets your passport."),
  h("Roles"),
  concepts(
    ("Resource Owner", "You, the user who owns the data."),
    ("Client", "The app that wants access (photo-printing app)."),
    ("Authorization Server", "Logs you in, asks for consent, issues tokens (accounts.google.com)."),
    ("Resource Server", "API holding the data; accepts access tokens (photos.googleapis.com)."),
    ("Scope", "What exactly is allowed: <code>photos.readonly</code>, <code>email</code>."),
    ("Redirect URI", "Pre-registered URL of the app where the user is sent back with the code."),
    ("Client ID / Client Secret", "App's identity at Google. The secret lives only on the app's <b>backend</b>."),
  ),
  h("Authorization Code flow"),
  seq(["User (browser)", "App backend", "Google Auth Server", "Google API"], [
    (0, 1, "click “Login with Google”"),
    (1, 0, "302 → accounts.google.com/authorize?\nclient_id, redirect_uri, scope, state", "dash"),
    (0, 2, "login + consent screen"),
    (2, 0, "302 → app.com/callback?code=XYZ&state=…", "dash"),
    (0, 1, "GET /callback?code=XYZ"),
    (1, 2, "POST /token  code + client_id + client_secret\n(back channel, server to server)", "acc"),
    (2, 1, "access_token (+ refresh_token, id_token)", "ok"),
    (1, 3, "GET /photos   Bearer access_token"),
    (3, 1, "photos", "ok"),
  ], 900, "The code travels through the browser (front channel); the token is fetched server-to-server (back channel)"),
  concepts(
    ("Why a code first, not the token directly?", "The browser redirect URL can leak (history, logs, extensions). The short-lived, one-time code is useless without the <b>client secret</b>, which only the backend has. Tokens never touch the browser."),
    ("state parameter", "Random value the app sends and checks on return → prevents CSRF (attacker injecting their own code)."),
    ("Refresh token", "Get new access tokens without asking the user again."),
    ("OpenID Connect (OIDC)", "Layer on top of OAuth for <b>login</b>: adds an <code>id_token</code> (a JWT with who the user is). OAuth alone = authorization; OIDC = authentication. “Login with Google” is OIDC."),
  ),
  table(["Grant type", "Use", "Status"], [
    ["Authorization Code (+ PKCE)", "Web, mobile, SPA apps with a user", "Recommended"],
    ["Client Credentials", "Machine-to-machine, no user (service A → service B)", "Recommended"],
    ["Device Code", "TVs, CLIs (enter code on phone)", "Recommended"],
    ["Implicit", "Token returned directly in URL to SPAs", "Deprecated (leaky)"],
    ["Password (ROPC)", "App collects user's password", "Deprecated"],
  ]),
  ],
  ["OAuth 2.0 = delegated, scoped, expiring access without sharing passwords.",
   "Roles: resource owner, client, authorization server, resource server.",
   "Auth Code flow: browser gets a one-time code; backend swaps code + client secret for tokens.",
   "state param prevents CSRF; OIDC adds id_token for login.",
   "Implicit and password grants are deprecated."]),

L("pkce", "B2 · PKCE", "70McJVBPndM", "OAuth Is Broken Without PKCE",
  "Mobile apps and SPAs can't keep a client secret. So if an attacker steals the authorization code, they could exchange it for tokens. <b>PKCE</b> (Proof Key for Code Exchange) fixes this: the app proves it's the same app that started the login by revealing a secret it generated at the start.",
  [
  h("The problem: public clients"),
  ul("A <b>public client</b> (mobile app, SPA) ships its code to users; any “secret” inside can be extracted. So the code-for-token exchange has no real proof of identity.",
     "<b>Authorization code interception</b>: on mobile, a malicious app can register the same custom URL scheme (<code>myapp://callback</code>) and receive the redirect with the code. Without PKCE, it swaps the code for tokens."),
  flow(860, 170, {
    "g": (100, 85, "Google\nredirects with code", "ext"),
    "ok": (470, 40, "Real app  (myapp://callback)", "client"),
    "bad": (470, 130, "Malicious app (same scheme)", "hot"),
    "t": (770, 130, "POST /token code=XYZ\n→ tokens stolen!", "note"),
  }, [("g","ok","code"), ("g","bad","code intercepted","bad")],
     "Code interception attack without PKCE"),
  h("How PKCE works"),
  ol("App creates a random <b>code_verifier</b> (43–128 chars) and keeps it in memory.",
     "App computes <b>code_challenge = BASE64URL(SHA256(code_verifier))</b>.",
     "Authorize request includes <code>code_challenge</code> + <code>code_challenge_method=S256</code>. Server stores it with the code.",
     "Token request includes the original <b>code_verifier</b>.",
     "Server hashes it and checks it equals the stored challenge. Match → tokens. No match → rejected."),
  seq(["App", "Auth Server", "Attacker"], [
    (0, 0, "verifier = random()\nchallenge = SHA256(verifier)"),
    (0, 1, "/authorize?…&code_challenge=abc&method=S256"),
    (1, 0, "code=XYZ (also seen by attacker)", "dash"),
    (2, 1, "POST /token code=XYZ  (no verifier)", "bad"),
    (1, 2, "400 invalid_grant ✗", "bad"),
    (0, 1, "POST /token code=XYZ + code_verifier"),
    (1, 1, "SHA256(verifier) == abc ✓"),
    (1, 0, "access_token", "ok"),
  ], 760, "The attacker has the code but not the verifier, and can't reverse the hash"),
  concepts(
    ("Why it's secure", "Only the hash travels in the first (interceptable) step. SHA-256 can't be reversed, so seeing the challenge doesn't reveal the verifier."),
    ("Use S256, not plain", "<code>plain</code> sends the verifier itself as the challenge; only for clients that can't hash."),
    ("Now recommended for everyone", "OAuth 2.1 requires PKCE for all clients using the Authorization Code flow, even confidential backends, as defence in depth."),
  ),
  code("""
const verifier  = base64url(crypto.getRandomValues(new Uint8Array(32)));
const challenge = base64url(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)));

location = `https://auth.example.com/authorize?response_type=code&client_id=app
  &redirect_uri=${cb}&scope=openid%20email&state=${state}
  &code_challenge=${challenge}&code_challenge_method=S256`;

// later, on the callback:
fetch('https://auth.example.com/token', { method: 'POST', body: new URLSearchParams({
  grant_type: 'authorization_code', code, redirect_uri: cb, client_id: 'app', code_verifier: verifier }) });
""", "PKCE in a browser app", "javascript"),
  ],
  ["Public clients (mobile/SPA) can't hide a client secret → codes can be stolen.",
   "PKCE: code_verifier (secret, random) → code_challenge = SHA256(verifier) sent first.",
   "Token exchange must include the verifier; server checks the hash.",
   "Stolen code alone is useless. OAuth 2.1 makes PKCE mandatory."]),

L("proxy", "B3 · Proxy", "H0Nlt4uiAOY", "Forward Proxy vs Reverse Proxy",
  "A <b>proxy</b> is a middleman for traffic. A <b>forward proxy</b> sits in front of <b>clients</b> and hides them from the internet. A <b>reverse proxy</b> sits in front of <b>servers</b> and hides them from clients.",
  [
  flow(920, 250, {
    "c1": (70, 60, "Employee 1", "client"), "c2": (70, 130, "Employee 2", "client"), "c3": (70, 200, "Employee 3", "client"),
    "fp": (250, 130, "Forward\nproxy", "hot"),
    "net": (440, 130, "Internet\n(sites see the\nproxy's IP)", "ext", 120, 90),
    "u": (590, 130, "Users", "client", 70),
    "rp": (720, 130, "Reverse\nproxy", "hot"),
    "s1": (860, 60, "Server 1", "svc", 90), "s2": (860, 130, "Server 2", "svc", 90), "s3": (860, 200, "Server 3", "svc", 90),
  }, [("c1","fp"), ("c2","fp"), ("c3","fp"), ("fp","net"), ("u","rp"), ("rp","s1"), ("rp","s2"), ("rp","s3")],
     "Forward proxy acts for clients (left). Reverse proxy acts for servers (right)."),
  table(["", "Forward proxy", "Reverse proxy"], [
    ["Sits in front of", "Clients", "Servers"],
    ["Who configures it", "Client side / company network", "Server owner"],
    ["Hides", "Client's identity/IP from websites", "Servers' identity/IPs from clients"],
    ["Main uses", "Content filtering & blocking sites, corporate access control and logging, caching shared downloads, bypassing geo-restrictions, anonymity", "Load balancing, SSL termination, caching static content, compression, security (WAF, DDoS shield, hides internal topology), routing to microservices"],
    ["Examples", "Squid, corporate proxies, VPN-like services", "Nginx, HAProxy, Envoy, Cloudflare, AWS ALB"],
  ]),
  analogy("Forward proxy = your personal assistant who makes calls on your behalf, so the other side only sees the assistant. Reverse proxy = a company receptionist who receives all calls and transfers them to the right employee; callers never get the direct number."),
  h("How it relates to other terms"),
  ul("A <b>load balancer</b> is a reverse proxy specialised in spreading load.",
     "An <b>API gateway</b> is a reverse proxy with API-management features (auth, rate limits) (L25).",
     "A <b>CDN</b> is a globally distributed caching reverse proxy (L4).",
     "A <b>VPN</b> encrypts all your device traffic through a tunnel; a forward proxy usually handles specific app traffic (e.g. HTTP)."),
  code("""
server {
  listen 443 ssl;
  server_name api.example.com;
  ssl_certificate     /etc/ssl/cert.pem;          # SSL termination
  ssl_certificate_key /etc/ssl/key.pem;

  location /api/   { proxy_pass http://backend_pool; }   # load balance
  location /static { root /var/www; expires 30d; }       # serve/cache static files
}
upstream backend_pool { least_conn; server 10.0.0.11:3000; server 10.0.0.12:3000; }
""", "Nginx as a reverse proxy", "nginx"),
  ],
  ["Forward proxy = acts for clients (hides clients): filtering, anonymity, corporate control.",
   "Reverse proxy = acts for servers (hides servers): LB, SSL termination, caching, security.",
   "LB, API gateway and CDN are all specialised reverse proxies.",
   "Nginx/HAProxy/Envoy are typical reverse proxies; Squid is a typical forward proxy."]),

L("indexing", "B4 · Indexing", "XuLQtv90e6k", "Database Indexing: Searching 10 Million Rows Fast",
  "Without an index, the DB reads <b>every row</b> to find a match (full table scan). An <b>index</b> is a separate sorted structure (usually a <b>B+ tree</b>) that points to rows, so lookups take a few steps instead of millions.",
  [
  h("Full scan vs index"),
  table(["", "No index (full scan)", "B+ tree index"], [
    ["Find email = 'a@b.com' in 10M rows", "Check up to 10,000,000 rows: O(N)", "~3–4 page reads: O(log N)"],
    ["Typical time", "Seconds", "Milliseconds"],
  ]),
  h("B+ tree in one picture"),
  flow(900, 260, {
    "r": (450, 40, "Root:  [ 40 | 80 ]", "hot"),
    "i1": (180, 125, "[ 10 | 25 ]", "svc"), "i2": (450, 125, "[ 50 | 65 ]", "svc"), "i3": (720, 125, "[ 90 | 120 ]", "svc"),
    "l1": (100, 215, "leaf 1–24 → row ptrs", "cache"), "l2": (300, 215, "leaf 25–39 →", "cache"),
    "l3": (480, 215, "leaf 50–64 →", "cache"), "l4": (660, 215, "leaf 65–79 →", "cache"), "l5": (830, 215, "leaf 90+ →", "cache", 120),
  }, [("r","i1","< 40"), ("r","i2","40–80"), ("r","i3","≥ 80"), ("i1","l1"), ("i1","l2"), ("i2","l3"), ("i2","l4"), ("i3","l5"),
      ("l1","l2","","dash"), ("l3","l4","","dash")],
     "Each node holds hundreds of keys (one disk page), so even 10M rows are only 3–4 levels deep. Leaves are linked for range scans."),
  concepts(
    ("Why B+ trees", "Balanced (every lookup same depth), high fan-out (few disk reads), sorted leaves linked together → great for <code>=</code>, <code>&lt;</code>, <code>&gt;</code>, <code>BETWEEN</code>, <code>ORDER BY</code>."),
    ("Hash index", "O(1) for exact match only; no range queries (Postgres hash, Redis, in-memory engines)."),
    ("Clustered index", "Table rows are physically stored in index order (InnoDB primary key). Only one per table."),
    ("Non-clustered / secondary index", "Separate structure storing key → pointer/primary key; may need an extra lookup to fetch the row."),
    ("Composite index", "Index on (a, b, c). Works for queries on <code>a</code>, <code>a,b</code>, <code>a,b,c</code> (<b>leftmost prefix rule</b>), not on <code>b</code> alone."),
    ("Covering index", "Index contains all columns the query needs → answered from the index alone, no table lookup."),
    ("Full-text / inverted index", "Word → list of documents. For text search (Elasticsearch, Postgres GIN)."),
  ),
  code("""
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_orders_user_date ON orders(user_id, created_at);   -- composite

EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'a@b.com';
-- before:  Seq Scan on users  (rows=10000000)  time=1450 ms
-- after:   Index Scan using idx_users_email   time=0.08 ms
""", "Create and check an index", "sql"),
  h("The cost of indexes"),
  ul("Every INSERT/UPDATE/DELETE must also update each index → <b>slower writes</b>.",
     "Extra disk and memory.",
     "Index only what you query: WHERE, JOIN, ORDER BY columns with high selectivity.",
     "Low-cardinality columns (gender, boolean) rarely benefit.",
     "Index may be skipped if you wrap the column in a function (<code>WHERE LOWER(email)=…</code>) or use leading wildcards (<code>LIKE '%abc'</code>)."),
  ],
  ["Index = sorted lookup structure (B+ tree) → O(log N) instead of full scan O(N).",
   "B+ tree: balanced, high fan-out, linked leaves → great for ranges.",
   "Composite index follows the leftmost-prefix rule; covering index avoids table lookups.",
   "Indexes speed reads but slow writes and use space; use EXPLAIN to verify."]),

L("circuit", "B5 · Circuit Breaker", "NO3Gi1_YtaQ", "Circuit Breaker Pattern",
  "If a downstream service is slow or down, calling it again and again makes things worse: threads pile up and the failure <b>cascades</b> to everything. A <b>circuit breaker</b> notices repeated failures and <b>stops calling</b> for a while, failing fast with a fallback.",
  [
  h("How one slow API crashes everything"),
  flow(940, 170, {
    "u": (60, 85, "Users", "client"),
    "o": (330, 85, "Order svc\nthreads: 200/200 busy", "hot"),
    "p": (640, 85, "Payment svc\n(slow: 30 s timeouts)", "hot"),
    "x": (855, 85, "Everything that calls\nOrder svc now hangs too", "note"),
  }, [("u","o","requests pile up","bad"), ("o","p","waiting…","bad")],
     "Cascading failure: threads wait on the slow service until the caller runs out of resources"),
  h("The three states"),
  flow(900, 320, {
    "c": (130, 70, "CLOSED\nrequests flow normally\ncount failures", "svc", 200, 80),
    "o": (770, 70, "OPEN\nfail fast immediately\n(return fallback)", "hot", 200, 80),
    "h": (450, 255, "HALF-OPEN\nlet a few test\nrequests through", "cache", 180, 76),
  }, [("c","o","failures ≥ threshold (e.g. 50% of last 20)","bad"), ("o","h","after wait time (30 s)","off+"), ("h","o","test call fails","bad off+"), ("h","c","test calls succeed","ok")],
     "Closed → Open → Half-open → Closed (or back to Open)"),
  concepts(
    ("Closed", "Normal. Calls go through; failures/slow calls are counted in a sliding window."),
    ("Open", "Threshold crossed. Calls are rejected immediately (no waiting) → return fallback: cached data, default value, “try later”, queue the request."),
    ("Half-open", "After a cool-down, allow a few trial calls. Success → Closed. Failure → Open again."),
  ),
  h("Settings you tune"),
  table(["Setting", "Example"], [
    ["Failure rate threshold", "Open if ≥ 50% of calls fail"],
    ["Slow call threshold", "Calls slower than 2 s count as failures"],
    ["Sliding window", "Last 20 calls or last 60 s"],
    ["Minimum calls", "Need at least 10 calls before judging"],
    ["Wait duration in Open", "30 s"],
    ["Permitted calls in Half-open", "3"],
  ]),
  h("Works together with"),
  concepts(
    ("Timeouts", "Never wait forever; always set a timeout on network calls."),
    ("Retries with exponential backoff + jitter", "Retry transient failures (100 ms, 200 ms, 400 ms + random). Too many retries amplify load; the breaker stops them when the service is truly down."),
    ("Bulkhead", "Separate thread/connection pools per dependency, so one slow dependency can't use all threads."),
    ("Fallbacks", "Show cached recommendations, “payment pending”, default content."),
    ("Rate limiting", "Protect services from too much incoming traffic."),
  ),
  code("""
const breaker = new CircuitBreaker(callPaymentService, {   // npm i opossum
  timeout: 2000,                 // slow call = failure
  errorThresholdPercentage: 50,  // open at 50% failures
  resetTimeout: 30000,           // try half-open after 30 s
});
breaker.fallback(() => ({ status: 'PENDING', message: 'Payment will be confirmed shortly' }));
breaker.on('open', () => log.warn('payment circuit OPEN'));

const result = await breaker.fire(orderId);
""", "Circuit breaker in Node.js (opossum); Java uses Resilience4j", "javascript"),
  ],
  ["Circuit breaker stops calling a failing service → prevents cascading failures.",
   "States: Closed (normal) → Open (fail fast + fallback) → Half-open (test) → Closed.",
   "Combine with timeouts, retries with backoff + jitter, bulkheads, fallbacks.",
   "Libraries: Resilience4j (Java), opossum (Node), Polly (.NET); service meshes can do it too."]),

L("bms", "B6 · BookMyShow", "BoF90fA3H78", "BookMyShow: Ticket Booking System Design",
  "The hard part of ticket booking is <b>concurrency</b>: thousands of people clicking the same seat at the same second. The design uses a <b>temporary seat lock with a timeout</b> (Redis), a <b>strongly consistent</b> booking DB, idempotent payments, and a <b>virtual waiting queue</b> for blockbuster releases.",
  [
  h("Requirements"),
  table(["Functional", "Non-functional"], [
    ["Search movies/events by city, date", "No double booking (strong consistency for seats)"],
    ["View shows and the seat map", "High availability for browsing/search (eventual is fine)"],
    ["Select seats → hold them for a few minutes", "Low latency search and seat map"],
    ["Pay and confirm booking; get ticket", "Handle huge spikes (big movie release / concert sale)"],
  ]),
  p("<b>Entities</b>: City, Theatre, Screen, Seat, Movie, Show (movie + screen + time), ShowSeat (seat status per show), Booking, Payment."),
  h("High-level design"),
  flow(940, 330, {
    "u": (70, 165, "User", "client"),
    "cdn": (220, 50, "CDN\n(posters)", "ext"),
    "gw": (220, 165, "API\nGateway", "svc"),
    "wq": (220, 280, "Virtual\nwaiting queue", "q"),
    "srch": (450, 50, "Search svc", "svc"),
    "es": (690, 50, "Elasticsearch", "db"),
    "bk": (450, 165, "Booking svc", "hot"),
    "rd": (690, 140, "Redis\nseat locks (TTL)", "cache"),
    "db": (690, 230, "Postgres\nShowSeat · Booking", "db"),
    "pay": (450, 290, "Payment svc", "svc"),
    "pg": (690, 310, "Payment gateway", "ext"),
    "nt": (870, 230, "Notify\n(queue)", "q", 90),
  }, [("u","cdn"), ("u","gw"), ("gw","srch"), ("srch","es"), ("gw","bk"), ("gw","wq","high demand","dash"), ("bk","rd","lock seats"), ("bk","db","confirm"),
      ("bk","pay"), ("pay","pg"), ("db","nt","","dash")],
     "Search scales separately (eventually consistent); booking path is strongly consistent"),
  h("Booking flow"),
  seq(["User", "Booking svc", "Redis", "DB", "Payment"], [
    (0, 1, "select seats A5, A6 for show 77"),
    (1, 2, "SET lock:77:A5 user1 NX EX 600\nSET lock:77:A6 user1 NX EX 600"),
    (2, 1, "OK (or FAIL → seat taken)", "dash"),
    (1, 0, "seats held for 10 min", "ok"),
    (0, 4, "pay (Idempotency-Key = bookingId)"),
    (4, 1, "payment success (webhook)", "acc"),
    (1, 3, "txn: UPDATE show_seat SET status='BOOKED'\nWHERE show=77 AND seat IN (A5,A6) AND status='AVAILABLE'"),
    (1, 0, "booking confirmed + ticket", "ok"),
    ("note", (1, 2), "lock expires without payment → seats free again"),
  ], 900, "Hold seats with a TTL lock, then confirm inside a DB transaction"),
  h("Preventing double booking"),
  table(["Approach", "How", "Notes"], [
    ["Pessimistic lock", "<code>SELECT … FOR UPDATE</code> on seat rows", "Safe, but holding DB locks during a 10-min payment is not possible; ok for the short confirm step"],
    ["Optimistic lock", "<code>version</code> column; <code>UPDATE … WHERE version = 5</code>; 0 rows updated → someone else won", "No long locks; loser retries / picks other seats"],
    ["Conditional update", "<code>UPDATE … WHERE status='AVAILABLE'</code> and check affected rows", "Simple and atomic in the DB"],
    ["Distributed lock with TTL (Redis)", "<code>SET NX EX</code> per seat during the hold", "Fast; auto-expires if user leaves; DB stays the final source of truth"],
  ]),
  concepts(
    ("Seat status", "AVAILABLE → LOCKED (temporary, with expiry) → BOOKED. Seat map reads Redis locks + DB status."),
    ("Unique constraint", "Extra safety: unique index on (show_id, seat_id) in the bookings table, so a second booking insert fails."),
    ("Payments", "Idempotency key so retries don't double-charge; payment gateway webhooks (L16); if payment succeeds but lock expired → auto-refund."),
    ("Virtual waiting room", "For a huge sale, put users in a queue and let in N per minute, so the booking service isn't crushed."),
    ("Live seat map", "Push seat changes via WebSocket/SSE or short polling."),
    ("Search", "Movies/shows indexed in Elasticsearch; cache popular queries; posters via CDN."),
  ),
  ],
  ["Core challenge: concurrent booking of the same seat.",
   "Hold seats with Redis SET NX EX (TTL ~5–10 min); confirm with a DB transaction / conditional update.",
   "Optimistic locking or WHERE status='AVAILABLE' + unique constraint = no double booking.",
   "Booking = strong consistency; search/browse = eventual + cache + Elasticsearch.",
   "Idempotent payments, webhook confirmation, waiting queue for spikes."]),

L("crash", "B7 · Crash Course", "-VjhilWDLtU", "System Design Crash Course: The Whole Playlist on One Page",
  "A quick revision of everything: how a request travels through a system, which building block solves which problem, and the numbers you need for back-of-the-envelope estimates.",
  [
  h("Life of a request"),
  flow(940, 220, {
    "u": (60, 110, "User", "client", 70),
    "d": (170, 40, "DNS", "ext", 70), "c": (170, 180, "CDN", "ext", 70),
    "lb": (300, 110, "LB", "svc", 70),
    "g": (430, 110, "API\nGateway", "svc", 90),
    "s": (580, 110, "Service", "svc", 90),
    "ca": (730, 30, "Cache", "cache", 90), "db": (730, 110, "DB", "db", 90), "q": (730, 190, "Queue", "q", 90),
    "w": (880, 190, "Worker", "svc", 80),
  }, [("u","d","1"), ("u","c","2 static"), ("u","lb","3"), ("lb","g"), ("g","s"), ("s","ca","4"), ("s","db","5"), ("s","q","6 async"), ("q","w")],
     "DNS → CDN for static → LB → Gateway → Service → Cache/DB → async work via queue"),
  h("Problem → building block"),
  table(["If the problem is…", "Use…", "Lecture"], [
    ["One server can't handle traffic", "Horizontal scaling + load balancer", "L3"],
    ["Reads are slow / DB overloaded", "Cache (Redis), read replicas, CDN, indexes", "L4, L23, B4"],
    ["Slow side tasks make users wait", "Async processing with a message queue", "L14, L15"],
    ["Many services need to react to one action", "Event-driven pub/sub (Kafka, RabbitMQ)", "L17–L19"],
    ["Data too big / too many writes for one DB", "Sharding + consistent hashing", "L21, L22"],
    ["Big files", "Object storage + pre-signed URLs + CDN", "L27"],
    ["Real-time two-way updates", "WebSockets (+ Redis pub/sub to scale)", "L28, L30"],
    ["Real-time audio/video", "WebRTC + SFU", "L31"],
    ["Many clients, many services", "API gateway", "L25"],
    ["One slow dependency breaks everything", "Timeouts, retries, circuit breaker, bulkhead", "B5"],
    ["Who is the user / what can they do", "Sessions, JWT, OAuth 2.0 + PKCE", "L7, L32, L33, B1, B2"],
    ["Strong vs eventual consistency choice", "CAP / PACELC reasoning", "L24"],
    ["Concurrent updates to the same item", "Locks (optimistic/pessimistic, Redis SET NX)", "B6"],
  ]),
  h("Numbers worth remembering"),
  table(["Operation", "Approx. time"], [
    ["L1 cache / RAM read", "~1 ns / ~100 ns"],
    ["Redis GET (same data centre)", "~0.2–1 ms"],
    ["SSD random read", "~100 µs"],
    ["DB query (indexed, same DC)", "~1–10 ms"],
    ["Round trip within a data centre", "~0.5 ms"],
    ["Round trip India ↔ US", "~200–250 ms"],
  ]),
  table(["Back-of-the-envelope", "Value"], [
    ["Seconds in a day", "~86,400 ≈ 10⁵"],
    ["1M requests/day", "≈ 12 requests/sec (peak ≈ 2–3× average)"],
    ["100M DAU × 10 requests each", "≈ 1B/day ≈ 12K req/sec"],
    ["1 KB × 1B rows", "≈ 1 TB"],
    ["Availability 99.9% / 99.99% / 99.999%", "≈ 8.7 h / 52 min / 5 min downtime per year"],
  ]),
  h("Interview template"),
  ol("Functional + non-functional requirements (ask, don't assume).",
     "Estimates: users, QPS (read vs write), storage.",
     "Core entities and APIs.",
     "High-level diagram for the main flows.",
     "Deep dives: bottlenecks, scaling, consistency, failure handling, trade-offs.",
     "Wrap up: monitoring, security, what you'd improve next."),
  ],
  ["Request path: DNS → CDN → LB → Gateway → Service → Cache/DB/Queue.",
   "Map each problem to its building block (table above).",
   "1M req/day ≈ 12 RPS; a day ≈ 10⁵ s; 99.9% ≈ 8.7 h down/year.",
   "Always state trade-offs and justify choices."]),
]

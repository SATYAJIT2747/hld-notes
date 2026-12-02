from dg import *

DESIGNS = [

L("l25", "L25", "QHltnrEw58w", "API Gateway",
  "An <b>API Gateway</b> is the single front door for all clients in a microservices system. It routes each request to the right service and handles cross-cutting work: auth, rate limiting, SSL, logging, caching, aggregation.",
  [
  flow(900, 280, {
    "w": (80, 60, "Web", "client"), "m": (80, 140, "Mobile", "client"), "t": (80, 220, "3rd-party", "client"),
    "g": (360, 140, "API Gateway\n─────────────\nauth · rate limit · routing\nSSL · logging · caching\naggregation · transform", "hot", 230, 150),
    "u": (700, 50, "User svc  (/users)", "svc"), "o": (700, 120, "Order svc  (/orders)", "svc"),
    "p": (700, 190, "Payment svc  (/pay)", "svc"), "s": (700, 255, "Search svc  (/search)", "svc"),
  }, [("w","g"), ("m","g"), ("t","g"), ("g","u"), ("g","o"), ("g","p"), ("g","s")],
     "Clients know only the gateway; services stay private"),
  h("Without a gateway"),
  ul("Clients must know every service's address; any change breaks apps.",
     "Every service re-implements auth, rate limiting, logging, CORS.",
     "Mobile app makes 5 calls to render one screen; internal services are exposed publicly."),
  h("What a gateway does"),
  concepts(
    ("Request routing", "<code>/users/*</code> → User svc, <code>/orders/*</code> → Order svc (path, header, version based)."),
    ("Authentication", "Validates JWT/API key once at the edge; forwards user identity (e.g. <code>X-User-Id</code>) to services."),
    ("Rate limiting / throttling", "e.g. 100 req/min per user (token bucket in Redis) → 429 Too Many Requests."),
    ("SSL termination", "HTTPS ends at the gateway; internal traffic can be plain HTTP or mTLS."),
    ("Request aggregation", "One client call → gateway calls 3 services → merges into one response (Backend-for-Frontend)."),
    ("Protocol translation", "REST from clients ↔ gRPC to services; WebSocket upgrades."),
    ("Caching, compression, CORS", "Common response caching at the edge."),
    ("Observability", "Central access logs, metrics, request IDs for tracing."),
    ("Resilience", "Timeouts, retries, circuit breakers, load balancing across instances."),
  ),
  h("Gateway vs load balancer vs reverse proxy"),
  table(["", "Load balancer", "Reverse proxy", "API gateway"], [
    ["Main job", "Spread traffic across identical instances", "Front a server: SSL, caching, compression", "Manage APIs: routing to many services + auth, limits, aggregation"],
    ["Knows about", "Servers' health", "HTTP", "APIs, users, plans, versions"],
    ["Examples", "AWS ELB/NLB, HAProxy", "Nginx, Envoy", "Kong, AWS API Gateway, Apigee, Spring Cloud Gateway"],
  ]),
  p("In practice: Client → (CDN) → Load balancer → API Gateway (several instances) → services (each with its own internal LB)."),
  h("Things to watch out for"),
  ul("Gateway can become a <b>single point of failure</b> → run multiple instances behind an LB.",
     "Adds a network hop (latency) → keep it thin; no business logic inside.",
     "Can become a bottleneck/“god service” if every team adds custom logic.",
     "<b>BFF pattern</b>: separate gateways per client type (web BFF, mobile BFF)."),
  ],
  ["API gateway = single entry point: routing + auth + rate limit + SSL + logging + aggregation.",
   "Keeps services private and removes duplicated cross-cutting code.",
   "Not business logic; run multiple instances (avoid SPOF).",
   "LB spreads load; gateway manages APIs; BFF = gateway per client type."]),

L("l26", "L26", "pouPFIVPnYc", "URL Shortener System Design (TinyURL)",
  "Turn a long URL into a short code (<code>tinyurl.com/abc123</code>) and redirect fast. It's <b>read-heavy</b> (redirects ≫ creations), so the design is about <b>unique short codes</b>, a <b>cache</b> in front of the DB, and scaling reads and writes separately.",
  [
  h("Requirements"),
  table(["Functional", "Non-functional"], [
    ["Shorten a long URL → unique short URL", "Low latency redirects (~200 ms or lower)"],
    ["Redirect short URL → original URL", "Scale: 100M DAU, ~1 billion URLs, very high read traffic"],
    ["Custom alias (optional): <code>tinyurl.com/aniket</code>", "Uniqueness: each short code maps to exactly one long URL"],
    ["Link expiration (optional): fixed time, one-time, manual delete", "High availability; eventual consistency is acceptable"],
  ]),
  h("Core entities & APIs"),
  code("""
POST /api/v1/urls
{ "long_url": "https://example.com/long/path", "custom_alias": "aniket", "expires_at": "2026-01-01T00:00:00Z" }
-> 201 { "short_url": "https://short.tiny/abc123", "expires_at": "2026-01-01T00:00:00Z" }

GET /{short_code}
-> 302 Found
   Location: https://example.com/long/path
""", "APIs", "http"),
  p("Table <b>URL_Mapping</b>: <code>short_code (PK)</code>, <code>long_url</code>, <code>created_at</code>, <code>expires_at</code>, <code>custom_alias</code>, <code>user_id</code>. Table <b>User</b>: <code>user_id</code> + metadata."),
  h("301 vs 302 redirect"),
  table(["", "301 Moved Permanently", "302 Found (temporary)"], [
    ["Browser caching", "Browser caches; later clicks may skip your server", "Not cached permanently; every click hits your server"],
    ["Analytics/logging", "Clicks missed", "Every click recorded (IP, time, user-agent)"],
    ["Server load", "Lower", "Higher"],
    ["Choice", "", "<b>302</b> (we want analytics)"],
  ]),
  h("Basic design"),
  flow(780, 170, {
    "c": (90, 85, "Client", "client"), "s": (390, 85, "Server", "svc"), "d": (680, 85, "DB", "db"),
  }, [("c","s","POST /urls  ·  GET /{code}","off+"), ("s","c","short URL  ·  302 redirect","off+ ok"), ("s","d")],
     "Create: generate code → save → return. Redirect: lookup → 302."),
  concepts(
    ("Custom alias", "Use the alias directly as the short code; DB primary key guarantees uniqueness. If taken → 409 Conflict (or fall back to a generated code)."),
    ("Expired links", "On redirect compare now with <code>expires_at</code>; if expired return <b>410 Gone</b>. A background job deletes expired rows."),
  ),
  h("Deep dive 1: make redirects fast"),
  ol("<b>Index</b>: <code>short_code</code> is the primary key → B-tree index, O(log N) lookup, uniqueness guaranteed. Enough at low traffic.",
     "<b>Redis cache</b> (cache-aside): <code>short_code → {long_url, expires_at}</code>, sub-ms. 99% of traffic is reads, popular links stay hot (LRU).",
     "<b>CDN / edge redirects</b>: CDN caches the redirect response and answers at the edge. Trade-off: harder analytics."),
  code("""
def redirect(short_code):
    rec = redis.get(short_code)
    if not rec:
        rec = db.get(short_code)             # PK lookup
        if not rec: return 404
        redis.set(short_code, rec, ex=TTL)
    if rec.expires_at and rec.expires_at < now(): return 410
    return 302, rec.long_url
""", "Redirect with cache-aside", "python"),
  h("Deep dive 2: generating unique short codes"),
  p("Base62 = <code>[0-9 A-Z a-z]</code> = 62 characters. 6 chars → 62⁶ ≈ <b>56 billion</b>; 7 chars → 62⁷ ≈ <b>3.5 trillion</b>. Plenty for 1 billion URLs."),
  table(["Approach", "How", "Pros", "Cons"], [
    ["1. Random + Base62", "Random number → Base62 → insert; if exists, retry", "Simple, non-guessable", "Collisions possible (need check + retry)"],
    ["2. Hash the long URL", "MD5(long_url) → number → Base62 → first 6 chars; on collision add salt and retry", "Same URL → same code (dedupe)", "Collisions after truncation; still needs DB check"],
    ["3. Counter + Base62", "Global auto-increment counter → Base62", "Guaranteed unique, no collision checks, very fast, shortest codes", "Predictable/enumerable → rate limit, don't shorten private URLs"],
  ]),
  h("Scaling: separate read and write paths"),
  flow(920, 330, {
    "c": (70, 165, "Client", "client"),
    "g": (220, 165, "API\nGateway", "svc", 90, 120),
    "ws": (420, 70, "Write service\n(local counter range)", "svc"),
    "rs": (420, 260, "Read service", "svc"),
    "gc": (680, 40, "Global counter\n(Redis INCRBY)", "cache"),
    "db": (680, 165, "DB (primary +\nreplicas)", "db"),
    "rc": (680, 285, "Redis cache\ncode → long_url", "cache"),
  }, [("c","g","POST / GET"), ("g","ws","POST /urls"), ("g","rs","GET /{code}"), ("ws","gc","get range"), ("ws","db","insert"),
      ("rs","rc","1. cache"), ("rs","db","2. on miss","dash")],
     "Write and read services scale independently; Redis gives fast reads and coordinates IDs"),
  concepts(
    ("Why split", "Redirect traffic ≫ creation traffic. Scale read service to many instances, write service to a few."),
    ("Global counter in Redis", "<code>INCR global_counter</code> is atomic and fast, works across many write servers."),
    ("Counter batching (range allocation)", "Each write server calls <code>INCRBY global_counter 1000</code> once and gets a range, e.g. 10,000,001 → 10,001,000, then hands out IDs locally with no Redis call per request. When the batch runs out, fetch another. Typical batch: 1K–10K."),
    ("Server crashes mid-batch?", "Some IDs are lost (gaps). No duplicates. Shorteners care about <b>uniqueness, not continuity</b>."),
  ),
  h("Keeping the Redis counter safe (HA + AOF + WAIT)"),
  p("The one thing we must prevent is <b>re-issuing the same range after a failure</b>."),
  ul("<b>HA</b>: primary–replica with Sentinel / managed Redis → automatic failover.",
     "<b>AOF</b> persistence: every INCRBY is logged to disk → after restart the counter never goes backwards.",
     "<b>WAIT</b> command: replication is async, so a failover could promote a replica that's slightly behind (counter rewinds!). <code>WAIT 1</code> after allocating a block ensures at least one replica has it.",
     "With batching, Redis is off the hot path: short Redis outages don't stop URL creation; worst case is skipped IDs, never duplicates."),
  h("Alternatives considered"),
  table(["Option", "Verdict", "Why"], [
    ["Snowflake IDs", "Good, but longer URLs", "timestamp + worker_id + sequence generated locally; no coordination, scales linearly. But a 64-bit ID in Base62 is ~10–11 chars vs 6–7 with a counter; needs worker-ID management"],
    ["ZooKeeper sequential nodes", "Not a good fit", "Built for coordination, not data-path ops; writes go through a leader with quorum → higher latency; heavy to operate"],
    ["UUID", "Not a good fit", "Unique and coordination-free, but 128 bits → ~22 Base62 chars. Too long for a <i>short</i> URL"],
  ]),
  h("Database sizing & choice"),
  p("Row ≈ short_code 8 B + long_url ~150 B + timestamps 16 B + metadata ~100 B + index/overhead ~150 B → assume <b>~700 B/row</b>. 1 B rows × 700 B ≈ <b>700 GB</b>: fine for SSD-backed databases."),
  p("Postgres/MySQL, DynamoDB or Cassandra all work: simple key-value access, low write throughput, the cache absorbs reads. Pick what you can defend. For failures: primary + replicas (promote on failure) and periodic snapshots to object storage."),
  ],
  ["Read-heavy → Redis cache in front of DB, 302 redirect to keep analytics.",
   "Base62: 6 chars ≈ 56B, 7 chars ≈ 3.5T codes.",
   "Counter + Base62 with batched ranges (INCRBY 1000) = unique, short, fast.",
   "Protect counter with Redis HA + AOF + WAIT; gaps OK, duplicates never.",
   "Snowflake = no coordination but longer codes; UUID too long; ZooKeeper overkill.",
   "Expired → 410 Gone; custom alias conflict → 409."]),

L("l27", "L27", "Ouh5Pi9ymgY", "Object Storage (Why DBs Shouldn't Store Big Files)",
  "Store big files (images, videos, PDFs, backups) in <b>object storage</b> like Amazon S3, and keep only the <b>metadata + URL</b> in the database. Clients upload and download directly using <b>pre-signed URLs</b>.",
  [
  h("Why not store files in the database?"),
  ul("Databases are optimized for small, structured rows, not multi-MB blobs.",
     "Big blobs bloat tables, slow queries, backups and replication.",
     "DB storage is expensive compared to object storage (~$0.023/GB/month on S3).",
     "Serving files through the DB and app server wastes their CPU, memory and bandwidth."),
  h("What is object storage?"),
  concepts(
    ("Object", "File bytes + metadata + a unique key, e.g. <code>users/42/avatar.jpg</code>."),
    ("Bucket", "Top-level container of objects (like a folder at the root)."),
    ("Flat namespace", "No real folders; “/” in keys just looks like folders. Scales to trillions of objects."),
    ("Access", "HTTP API: PUT, GET, DELETE an object by key."),
    ("Durability", "S3 is designed for 99.999999999% (11 nines) durability: copies across multiple data centres."),
    ("Immutable objects", "You replace the whole object; no editing bytes in the middle."),
    ("Examples", "Amazon S3, Google Cloud Storage, Azure Blob Storage, MinIO (self-hosted)."),
  ),
  table(["", "Block storage", "File storage", "Object storage"], [
    ["Unit", "Fixed-size blocks (disk)", "Files in folder hierarchy", "Objects with key + metadata"],
    ["Access", "Mounted to one VM", "Shared network drive (NFS)", "HTTP API from anywhere"],
    ["Example", "AWS EBS", "AWS EFS", "AWS S3"],
    ["Best for", "Databases, OS disks", "Shared files between servers", "Images, videos, backups, logs, static sites"],
  ]),
  h("Upload with pre-signed URLs (the standard pattern)"),
  seq(["Client", "App server", "S3", "DB"], [
    (0, 1, "I want to upload photo.jpg (2 MB)"),
    (1, 1, "auth check, create key\nusers/42/abc.jpg"),
    (1, 0, "pre-signed PUT URL (valid 5 min)", "ok"),
    (0, 2, "PUT bytes directly to S3", "acc"),
    (2, 0, "200 OK", "dash"),
    (0, 1, "upload done: key = users/42/abc.jpg"),
    (1, 3, "save metadata (owner, key, size, type)"),
  ], 800, "File bytes never pass through the app server"),
  concepts(
    ("Pre-signed URL", "A temporary URL signed with the server's credentials that allows one specific action (PUT or GET) on one object until it expires. The client needs no AWS keys."),
    ("Download", "Server checks permission and returns a pre-signed GET URL, or files are served publicly via a CDN (CloudFront) in front of S3."),
    ("Large files", "<b>Multipart upload</b>: split into parts (e.g. 5–100 MB), upload in parallel, retry only failed parts, then complete."),
    ("Processing", "S3 event → queue → worker (make thumbnails, transcode video, virus scan)."),
    ("Storage classes", "Standard → Infrequent Access → Glacier (archive) with lifecycle rules to cut cost."),
  ),
  ],
  ["Files go to object storage (S3); DB stores metadata + object key.",
   "Pre-signed URLs let clients upload/download directly → app server stays light.",
   "Multipart upload for big files; CDN in front for fast downloads.",
   "Object = key + bytes + metadata in a bucket; 11-nines durability."]),

L("l28", "L28", "ud0W7kLzpJI", "WebSockets",
  "A <b>WebSocket</b> is a persistent, <b>full-duplex</b> connection between client and server over one TCP connection. After a one-time HTTP <b>upgrade</b>, both sides can send messages any time: perfect for chat, live scores, collaborative editing and trading.",
  [
  h("Ways to get “real-time” data"),
  table(["Technique", "How", "Downside"], [
    ["Short polling", "Client asks every N seconds", "Wasteful; delay up to N seconds"],
    ["Long polling", "Server holds the request open until there's data (or timeout), then client re-asks", "Better, but a new HTTP request per message; header overhead"],
    ["SSE (Server-Sent Events)", "One long HTTP response; server streams events", "Server → client only; text only"],
    ["WebSocket", "Persistent two-way connection", "Stateful connections are harder to scale/load-balance"],
  ]),
  h("The handshake"),
  seq(["Browser", "Server"], [
    (0, 1, "GET /chat HTTP/1.1\nUpgrade: websocket\nConnection: Upgrade\nSec-WebSocket-Key: dGhl…"),
    (1, 0, "101 Switching Protocols\nSec-WebSocket-Accept: s3pP…", "ok"),
    ("note", (0, 1), "same TCP connection, now speaking WebSocket frames"),
    (0, 1, "\"hi\""), (1, 0, "\"hello!\"", "acc"), (1, 0, "\"new message from Ravi\"", "acc"), (0, 1, "ping / pong (heartbeat)", "dash"),
  ], 640, "HTTP Upgrade → 101 → full-duplex frames (ws:// or secure wss://)"),
  h("Key properties"),
  ul("Full-duplex: server can push without the client asking.",
     "Low overhead: small frames (2–14 bytes header) instead of full HTTP headers per message.",
     "Stateful & long-lived: server must keep a connection object per user in memory.",
     "Use <code>wss://</code> (TLS) in production."),
  code("""
// server.js  (npm i ws)
const wss = new WebSocketServer({ port: 8080 });
wss.on('connection', (ws) => {
  ws.on('message', (msg) => {
    wss.clients.forEach((c) => c.readyState === 1 && c.send(msg.toString()));   // broadcast
  });
});

// browser
const ws = new WebSocket('ws://localhost:8080');
ws.onmessage = (e) => console.log('got', e.data);
ws.onopen = () => ws.send('hello everyone');
""", "Minimal chat demo (Node.js ws)", "javascript"),
  h("Scaling WebSockets"),
  concepts(
    ("Problem", "User A is connected to server 1, user B to server 3. How does server 1 deliver A's message to B?"),
    ("Pub/Sub backplane", "All servers subscribe to Redis Pub/Sub (or Kafka). Server 1 publishes; server 3 (which holds B's socket) delivers. (Used in L30.)"),
    ("Load balancer", "Use an L4 LB or an L7 LB with WebSocket support; sticky connections; prefer <b>least-connections</b>."),
    ("Heartbeats", "Ping/pong every ~20–30 s to detect dead connections (mobile networks drop silently)."),
    ("Reconnect", "Client auto-reconnects with backoff and asks for missed messages."),
    ("Limits", "One server can hold tens to hundreds of thousands of connections; tune file descriptors and memory."),
  ),
  ],
  ["WebSocket = persistent full-duplex over TCP, started by HTTP Upgrade (101).",
   "Polling < long polling < SSE (one-way) < WebSocket (two-way).",
   "Stateful → scale with a pub/sub backplane (Redis) + LB that supports long connections.",
   "Heartbeats detect dead connections; clients must reconnect and resync."]),

L("l29", "L29", "sWh-3E_V_LE", "How HTTPS Really Works (SSL/TLS)",
  "<b>HTTPS = HTTP + TLS</b>. TLS gives <b>encryption</b> (nobody can read), <b>integrity</b> (nobody can modify) and <b>authentication</b> (you're really talking to google.com). It uses slow <b>asymmetric</b> crypto once to agree on a key, then fast <b>symmetric</b> crypto for the data.",
  [
  h("Why HTTP alone is unsafe"),
  p("HTTP sends plain text. Anyone on the path (public Wi-Fi, ISP, a compromised router) can <b>read</b> passwords, <b>modify</b> pages (inject ads/malware) or <b>impersonate</b> the site (man-in-the-middle)."),
  h("Two kinds of encryption"),
  table(["", "Symmetric", "Asymmetric"], [
    ["Keys", "One shared secret key encrypts and decrypts", "Public key (shared with everyone) + private key (kept secret)"],
    ["Speed", "Very fast", "Slow (~100–1000× slower)"],
    ["Problem", "How do two strangers share the secret safely?", "Too slow for bulk data"],
    ["Examples", "AES-GCM, ChaCha20", "RSA, ECDHE (key exchange), ECDSA (signatures)"],
  ]),
  p("TLS combines them: asymmetric crypto to <b>agree on a shared secret</b> and prove identity, then symmetric crypto (AES) for everything else."),
  h("Certificates & Certificate Authorities"),
  concepts(
    ("Certificate", "A file that says “this public key belongs to google.com”, with expiry date, signed by a CA."),
    ("CA (Certificate Authority)", "Trusted organisation (Let's Encrypt, DigiCert) that verifies domain ownership and signs certificates."),
    ("Chain of trust", "Root CA (pre-installed in your OS/browser) → Intermediate CA → site certificate. Browser verifies each signature up to a trusted root."),
    ("Checks", "Signature valid, domain name matches, not expired, not revoked."),
  ),
  h("TLS 1.3 handshake (simplified)"),
  seq(["Browser", "Server (google.com)"], [
    ("note", (0, 1), "after TCP handshake"),
    (0, 1, "ClientHello: TLS versions, cipher suites,\nclient random, key share (ECDHE public value)"),
    (1, 0, "ServerHello: chosen cipher, server key share\n+ Certificate + signature + Finished", "acc"),
    (0, 0, "verify certificate chain & domain;\nboth compute same session key from key shares"),
    (0, 1, "Finished (encrypted)"),
    ("note", (0, 1), "all HTTP data now encrypted with AES (symmetric)"),
    (0, 1, "GET /inbox  🔒", "ok"), (1, 0, "200 OK  🔒", "ok"),
  ], 700, "TLS 1.3 needs only 1 round trip (TLS 1.2 needed 2)"),
  concepts(
    ("Key exchange (ECDHE)", "Both sides send public values; each combines its private value with the other's public one and gets the <b>same secret</b>, which never travels over the network."),
    ("Forward secrecy", "Fresh ephemeral keys per session: even if the server's private key leaks later, old recorded traffic can't be decrypted."),
    ("Integrity", "AEAD ciphers (AES-GCM) detect any tampering."),
    ("Session resumption / 0-RTT", "Returning clients skip parts of the handshake."),
  ),
  h("In system design"),
  ul("<b>SSL/TLS termination</b> at the load balancer or API gateway: it decrypts, and backends get plain HTTP (simpler, less CPU on app servers).",
     "<b>mTLS</b> (mutual TLS) between internal services: both sides present certificates (zero-trust, service meshes like Istio).",
     "Certificates expire; automate renewal (Let's Encrypt / ACM). HSTS forces browsers to always use HTTPS."),
  ],
  ["HTTPS = HTTP over TLS → encryption + integrity + authentication.",
   "Asymmetric (slow) to agree on a key + verify identity; symmetric AES (fast) for data.",
   "Certificate signed by a CA; browser trusts it via the chain to a root CA.",
   "TLS 1.3: 1-RTT handshake, ECDHE gives forward secrecy.",
   "TLS termination at LB/gateway; mTLS between internal services."]),

L("l30", "L30", "T6rkwMj989w", "WhatsApp System Design",
  "A chat app needs <b>persistent WebSocket connections</b> for real-time delivery, a <b>PendingDeliveries</b> table for offline users, <b>S3 + pre-signed URLs</b> for media, and <b>Redis Pub/Sub</b> so chat servers can route messages to whichever server the receiver is connected to.",
  [
  h("Requirements"),
  table(["Functional", "Non-functional"], [
    ["Registration, auth, profile (+ profile picture)", "100M DAU, billions of users → high throughput"],
    ["1-on-1 and group chats (up to 100 members)", "Near real-time delivery (&lt; 500 ms)"],
    ["Real-time delivery if online; store and deliver later if offline", "Availability ≫ consistency"],
    ["Media in messages", "Fault tolerant"],
    ["Online / last seen (optional), multi-device (optional)", "Don't store messages longer than needed"],
  ]),
  p("<b>Core entities</b>: User, Chat, Message. <b>REST</b> for users (<code>POST /api/v1/users</code>, <code>GET /api/v1/users/{id}</code>); everything chat-related goes over a <b>WebSocket</b> at <code>/api/v1/chat/ws</code> as commands."),
  code("""
// Client -> Server
{ "command": "CREATE_CHAT",  "payload": { "members": ["u1","u2"], "name": "Trip" } }      -> { "chatId": "chat_123" }
{ "command": "SEND_MESSAGE", "payload": { "chatId": "chat_123", "text": "hi", "attachmentIds": [] } }
                                                                                          -> { "status": "SUCCESS", "messageId": "msg_456" }
{ "command": "UPDATE_CHAT_MEMBERS", "payload": { "chatId": "chat_123", "memberId": "user_9", "operation": "ADD" } }

// Server -> Client, then client ACKs
{ "event": "NEW_MESSAGE", "eventId": "evt_2", "payload": { "chatId": "chat_123", "senderId": "user_1", "text": "hi" } }
{ "command": "ACK", "eventId": "evt_2" }
""", "WebSocket commands", "json"),
  h("Data model"),
  table(["Table (DB)", "Fields", "Notes"], [
    ["Users (Postgres)", "id, name, userName, email, profilePicLinkToS3", "Relational user data"],
    ["Chats (DynamoDB)", "chatId, name, …", ""],
    ["ChatMembers (DynamoDB)", "chatId (PK), memberId (SK)", "Query by chatId → all members (same partition, stored together). <b>GSI</b> with PK = memberId, SK = chatId → all chats of a user"],
    ["Messages (DynamoDB)", "msgId, chatId, senderId, contents, createdTime", ""],
    ["PendingDeliveries", "recipientUserId, messageId", "One row per (recipient, message) until ACKed"],
    ["LastSeen", "userId, timestamp", "Fallback for presence"],
  ]),
  h("High-level design"),
  flow(940, 400, {
    "a": (70, 120, "User A", "client"), "b": (70, 300, "User B", "client"),
    "gw": (250, 40, "API Gateway\n(auth, HTTPS)", "svc"),
    "us": (470, 40, "User Service", "svc"),
    "pg": (690, 40, "Postgres\n(Users)", "db"),
    "lb": (250, 210, "L4 Load\nBalancer", "svc"),
    "cs": (470, 210, "Chat Servers\n(userId → ws conn\nin memory)", "hot", 170, 80),
    "dy": (720, 210, "DynamoDB\nChats · Members · Messages\nPendingDeliveries · LastSeen", "db", 230, 80),
    "rd": (470, 340, "Redis Pub/Sub\nchannel per user", "cache"),
    "s3": (770, 340, "S3 (media,\nprofile pics)", "db"),
  }, [("a","gw","https"), ("gw","us"), ("us","pg"), ("a","lb","ws","acc"), ("b","lb","ws","acc"), ("lb","cs"),
      ("cs","dy"), ("cs","rd","pub/sub","both"), ("cs","s3","pre-signed URLs","dash")],
     "Final architecture. Clients upload/download media directly to S3 using pre-signed URLs from the chat server."),
  h("Flows"),
  concepts(
    ("Chat creation", "Client sends CREATE_CHAT → Chat service <b>atomically</b> creates the Chat row and one ChatMember row per user (a chat without members, or members without a chat, is invalid) → returns chatId."),
    ("Send message", "Chat server reads members by chatId → in <b>one DynamoDB transaction</b> writes the Message + one PendingDeliveries row per recipient (≤100, fits in a transaction) → replies SUCCESS + messageId to sender → tries real-time delivery."),
    ("Recipient online", "Look up recipient's WebSocket → push → client ACKs → delete that PendingDeliveries row."),
    ("Recipient offline", "Row stays in PendingDeliveries; no delivery attempt."),
    ("Reconnect", "On connect, server queries PendingDeliveries for that user → fetches messages → sends → client ACKs each → rows deleted. Undelivered messages can be deleted after 30–60 days."),
  ),
  seq(["User A", "Chat Server 1", "DynamoDB", "Redis Pub/Sub", "Chat Server 3", "User B"], [
    (0, 1, "SEND_MESSAGE"),
    (1, 2, "txn: Message + Pending(B)"),
    (1, 0, "SUCCESS msg_456", "ok"),
    (1, 3, "publish to channel user:B"),
    (3, 4, "(S3 is subscribed to user:B)", "dash"),
    (4, 5, "NEW_MESSAGE", "acc"),
    (5, 4, "ACK"),
    (4, 2, "delete Pending(B, msg_456)"),
  ], 940, "Sending a message when A and B are on different chat servers"),
  h("Media"),
  ul("Media is <b>not</b> stored in the DB (large, unstructured) and does <b>not</b> pass through the chat server (would become a bottleneck and slow real-time messaging).",
     "Sender asks for an upload target → gets a <b>pre-signed S3 URL</b> → uploads directly → sends a normal message with the media reference.",
     "Receiver gets the message over WebSocket → downloads from S3 with a pre-signed GET URL → ACKs."),
  h("Deep dive: many chat servers, how to find the receiver's server?"),
  table(["Solution", "Idea", "Verdict"], [
    ["1. Kafka topic per user", "Each user gets a topic; servers consume their users' topics", "<b>Anti-pattern</b>: Kafka topics are heavy (metadata per topic); billions of topics impossible. Kafka is for streams/logs/analytics, not per-user fan-out"],
    ["2. Consistent hashing + ZooKeeper", "Servers register hash tokens in ZooKeeper; a Chat Registry tells each user which server to connect to (<code>hash(userId)</code> on the ring); servers forward messages directly to the owner server", "Works but: N×N server-to-server connections, adding servers moves users (reconnect storms), message-loss risk during migration, hot users"],
    ["3. Redis Pub/Sub (best)", "Each server subscribes to channels of its connected users; publish message to <code>user:B</code> channel; whoever holds B delivers", "Topics are lightweight; new servers just subscribe; no ownership/rehash logic"],
  ]),
  concepts(
    ("Why L4 load balancer?", "WebSocket is a long-lived TCP connection; no path/header routing needed. L4 is simpler, faster, lower latency."),
    ("User vs chat channels", "Mostly 1:1 chats → <b>channel per user</b> (one subscription per user, one publish per recipient). Very large groups → <b>channel per chat</b> (one publish reaches all). Hybrid: user channels + group channels for big groups."),
  ),
  h("Deep dive: Redis Pub/Sub can drop messages"),
  p("Pub/Sub is <b>at-most-once</b>. Messages are safe in the DB, but to deliver missed ones quickly:"),
  table(["Solution", "How", "Issue"], [
    ["Periodic catch-up", "Client asks “did I miss anything?” → server checks PendingDeliveries", "Constant background traffic"],
    ["Per-chat counters", "Messages numbered per chat; gap (6 → 8) triggers sync", "If no later message arrives, the gap is never noticed"],
    ["<b>Per-user counter + heartbeats</b> (preferred)", "One atomic counter per user (Redis INCR); heartbeats carry the current counter; client behind → sync", "Small coordination cost, but fast detection, no extra traffic"],
  ]),
  h("Deep dive: online / last seen"),
  ul("ONLINE is never stored; only timestamps. Chat server memory = real-time truth; DB = fallback.",
     "On connect: mark online in memory + write <code>LastSeen = now</code> (self-heals if a previous server crashed).",
     "Heartbeat every ~20 s (no DB write). No heartbeat for 2× interval → close socket, write LastSeen.",
     "A asks for B's last seen: server immediately returns DB timestamp <b>and</b> in parallel publishes to <code>user:B</code>; if B's server answers “ONLINE”, the client shows Online (overrides DB).",
     "Why heartbeats: a socket can look open while the phone lost signal; TCP may take minutes to notice."),
  h("Other deep dives"),
  concepts(
    ("Multiple devices", "Add a Devices table; PendingDeliveries becomes per-device; deliver to every device. Pub/Sub stays per-user. Limit devices (3–5), expire inactive ones."),
    ("Message ordering", "Servers keep clocks in sync (NTP); server assigns timestamp on arrival; all clients sort by it → same order everywhere (rare tiny misorders accepted)."),
  ),
  ],
  ["Chat = WebSocket per user to chat servers behind an L4 LB.",
   "Message + PendingDeliveries in one transaction; delete pending on ACK; deliver pending on reconnect.",
   "Media via S3 pre-signed URLs, never through chat servers or DB.",
   "Route across servers with Redis Pub/Sub channel per user (Kafka topic per user = anti-pattern).",
   "Pub/Sub is at-most-once → per-user counter in heartbeats to detect gaps.",
   "Presence = heartbeats + LastSeen timestamps; ONLINE never stored."]),

L("l31", "L31", "ODJZrn8IPzk", "How Zoom Video Calls Work (WebRTC)",
  "<b>WebRTC</b> lets browsers/apps send audio and video <b>directly peer-to-peer</b> over UDP. A <b>signaling server</b> helps peers exchange connection info, <b>STUN/TURN</b> get through NATs, and for group calls an <b>SFU</b> server forwards streams.",
  [
  h("Why not just use WebSockets/TCP for video?"),
  ul("Video needs low latency more than perfection; a late frame is useless.",
     "TCP retransmits lost packets and blocks everything behind them → freezes. WebRTC uses <b>UDP</b> (SRTP) and simply skips/conceals lost packets.",
     "Sending media through a central server adds latency and huge bandwidth cost; P2P avoids that for 1:1 calls."),
  h("Building blocks"),
  concepts(
    ("Signaling server", "Not part of WebRTC itself; usually a WebSocket server. Peers exchange <b>SDP offer/answer</b> and <b>ICE candidates</b> through it. Media does not flow through it."),
    ("SDP", "Session Description Protocol: “I can send VP8/H.264 video and Opus audio, here are my encryption fingerprints…”."),
    ("NAT problem", "Most devices sit behind routers with private IPs; the other peer can't reach them directly."),
    ("STUN server", "Tells a device its <b>public IP:port</b> (“what do I look like from outside?”). Cheap; works for most NATs."),
    ("TURN server", "<b>Relays</b> media when direct connection fails (strict/symmetric NATs, firewalls). Expensive bandwidth, used as fallback (~10–20% of calls)."),
    ("ICE", "Framework that gathers all candidate paths (local, STUN, TURN) and picks the best working one."),
    ("Security", "Media always encrypted (DTLS-SRTP)."),
  ),
  seq(["Alice", "Signaling (WebSocket)", "STUN / TURN", "Bob"], [
    (0, 2, "what's my public IP?"), (2, 0, "203.0.113.5:54321", "dash"),
    (0, 1, "SDP offer + ICE candidates"), (1, 3, "forward offer"),
    (3, 1, "SDP answer + ICE candidates"), (1, 0, "forward answer"),
    ("note", (0, 3), "ICE connectivity checks → best path chosen"),
    (0, 3, "audio / video over UDP (SRTP), peer-to-peer", "ok"),
    ("note", (2, 3), "if P2P fails → media relayed via TURN"),
  ], 860, "1:1 call setup"),
  h("Group calls: Mesh vs MCU vs SFU"),
  flow(940, 230, {
    "a1": (70, 60, "A", "client", 50), "b1": (200, 60, "B", "client", 50), "c1": (70, 180, "C", "client", 50), "d1": (200, 180, "D", "client", 50),
    "m": (500, 120, "MCU\n(decode, mix,\nre-encode)", "hot", 120, 80),
    "a2": (390, 40, "A", "client", 50), "b2": (610, 40, "B", "client", 50), "c2": (390, 200, "C", "client", 50),
    "s": (810, 120, "SFU\n(forward only)", "svc", 110, 60),
    "a3": (730, 30, "A", "client", 50), "b3": (900, 30, "B", "client", 50), "c3": (730, 210, "C", "client", 50), "d3": (900, 210, "D", "client", 50),
  }, [("a1","b1","","both"), ("a1","c1","","both"), ("a1","d1","","both"), ("b1","c1","","both"), ("b1","d1","","both"), ("c1","d1","","both"),
      ("a2","m","","both"), ("b2","m","","both"), ("c2","m","","both"),
      ("a3","s","","both"), ("b3","s","","both"), ("c3","s","","both"), ("d3","s","","both")],
     "Mesh (left), MCU (middle), SFU (right)"),
  table(["", "Mesh (P2P)", "MCU", "SFU (what Zoom/Meet use)"], [
    ["How", "Everyone sends to everyone", "Server mixes all streams into one", "Server forwards each stream to others without decoding"],
    ["Client upload", "N−1 streams (explodes)", "1", "1 (or a few quality layers)"],
    ["Server CPU", "None", "Very high (transcoding)", "Low"],
    ["Scales to", "~4 people", "Large, but costly", "Large meetings"],
  ]),
  concepts(
    ("Simulcast / SVC", "Sender uploads the same video at several qualities (e.g. 180p/360p/720p); SFU sends each receiver the layer that fits their bandwidth and window size."),
    ("Adaptive bitrate & jitter buffer", "Lower quality on bad networks; small buffer smooths out uneven packet arrival."),
    ("Zoom-scale extras", "SFUs in many regions (connect to nearest), cascading SFUs for huge meetings, recording/transcription as separate consumers of streams."),
  ),
  ],
  ["WebRTC = P2P real-time media over UDP (SRTP), encrypted.",
   "Signaling (usually WebSocket) exchanges SDP offer/answer + ICE candidates; no media.",
   "STUN finds your public IP; TURN relays when P2P fails; ICE picks the path.",
   "Group calls: Mesh (small), MCU (mixes, CPU heavy), SFU (forwards; Zoom/Meet) + simulcast."]),

L("l32", "L32", "we3M65Jcgrw", "Session-Based Authentication",
  "After login the server creates a <b>session</b> (stored on the server, e.g. in Redis) and gives the browser a random <b>session ID in a cookie</b>. The browser sends the cookie automatically on every request; the server looks up the session to know who you are.",
  [
  seq(["Browser", "Server", "Session store (Redis)"], [
    (0, 1, "POST /login {email, password}"),
    (1, 1, "verify bcrypt hash"),
    (1, 2, "SET sess:8f3a… = {userId:42, role:'user'} EX 3600"),
    (1, 0, "200 + Set-Cookie: sid=8f3a…; HttpOnly; Secure; SameSite=Lax", "ok"),
    ("note", 0, "browser stores cookie"),
    (0, 1, "GET /profile   Cookie: sid=8f3a…"),
    (1, 2, "GET sess:8f3a…"), (2, 1, "{userId:42}", "dash"),
    (1, 0, "200 profile of user 42", "ok"),
    (0, 1, "POST /logout"), (1, 2, "DEL sess:8f3a…", "bad"),
  ], 820, "Session flow: state lives on the server; the cookie is just a pointer"),
  h("Key points"),
  concepts(
    ("Stateful", "The server keeps the session data. The session ID itself is meaningless random text."),
    ("Cookie flags", "<code>HttpOnly</code> (JavaScript can't read it → protects from XSS theft), <code>Secure</code> (HTTPS only), <code>SameSite=Lax/Strict</code> (blocks most CSRF), <code>Max-Age/Expires</code>."),
    ("Logout / revoke", "Easy and instant: delete the session from the store. Can also “log out all devices” or kick a user."),
    ("Scaling", "With many servers, don't keep sessions in one server's memory. Use a <b>shared store (Redis)</b>, or sticky sessions (fragile)."),
    ("CSRF", "Cookies are sent automatically, so a malicious site could trigger requests → SameSite cookies + CSRF tokens."),
    ("Session fixation", "Generate a <b>new</b> session ID after login."),
  ),
  code("""
// npm i express express-session connect-redis redis
app.use(session({
  store: new RedisStore({ client: redisClient }),
  secret: process.env.SESSION_SECRET,
  resave: false, saveUninitialized: false,
  cookie: { httpOnly: true, secure: true, sameSite: 'lax', maxAge: 60 * 60 * 1000 },
}));

app.post('/login', async (req, res) => {
  const user = await verify(req.body.email, req.body.password);
  if (!user) return res.status(401).send('bad credentials');
  req.session.regenerate(() => { req.session.userId = user.id; res.send('ok'); });
});

const auth = (req, res, next) => req.session.userId ? next() : res.status(401).end();
app.get('/profile', auth, (req, res) => res.json({ id: req.session.userId }));
app.post('/logout', (req, res) => req.session.destroy(() => res.send('bye')));
""", "Node.js demo with express-session + Redis", "javascript"),
  ],
  ["Session = server-side state; browser holds only a random session ID in a cookie.",
   "Cookie flags: HttpOnly, Secure, SameSite.",
   "Logout/revocation is instant (delete session).",
   "Scale with a shared session store (Redis); watch CSRF and regenerate ID on login."]),

L("l33", "L33", "fq5jnjHg730", "JWT Authentication + JWT vs Sessions",
  "A <b>JWT</b> (JSON Web Token) is a <b>signed</b> token that contains the user's info (claims). The server doesn't store anything: it just <b>verifies the signature</b> on each request. That makes it stateless and easy to scale, but hard to revoke.",
  [
  h("Structure: header.payload.signature"),
  code("""
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 . eyJzdWIiOiI0MiIsInJvbGUiOiJ1c2VyIiwiZXhwIjoxNzY0MDAwMDAwfQ . 4Hb0f3x…

Header    (base64url)  { "alg": "HS256", "typ": "JWT" }
Payload   (base64url)  { "sub": "42", "role": "user", "iat": 1763996400, "exp": 1764000000 }
Signature              HMAC_SHA256( base64(header) + "." + base64(payload), SECRET )
""", "A JWT has 3 parts separated by dots", "plaintext"),
  concepts(
    ("Encoded, not encrypted", "Anyone can base64-decode and <b>read</b> the payload. Never put passwords or secrets in it. The signature only stops <b>tampering</b>: change role to admin → signature no longer matches."),
    ("Claims", "<code>sub</code> (user id), <code>exp</code> (expiry), <code>iat</code> (issued at), <code>iss</code> (issuer), <code>aud</code> (audience), custom ones like <code>role</code>."),
    ("HS256 vs RS256", "HS256: one shared secret signs and verifies. RS256/ES256: private key signs (auth server), public key verifies (any service) → better for microservices."),
  ),
  seq(["Client", "Auth / API server", "Other service"], [
    (0, 1, "POST /login"),
    (1, 0, "{ accessToken (15 min), refreshToken (7 days) }", "ok"),
    (0, 1, "GET /orders  Authorization: Bearer <access>"),
    (1, 1, "verify signature + exp\n(no DB lookup)"),
    (1, 0, "200", "ok"),
    (0, 2, "Bearer <access>  (same token works)"),
    ("note", 0, "access token expired → 401"),
    (0, 1, "POST /refresh { refreshToken }"),
    (1, 0, "new accessToken (rotate refresh token)", "ok"),
  ], 780, "Access + refresh token flow"),
  h("Access + refresh tokens"),
  ul("<b>Access token</b>: short-lived (5–15 min), sent on every request. If stolen, damage window is small.",
     "<b>Refresh token</b>: long-lived, stored securely (HttpOnly cookie), used only to get new access tokens; stored server-side so it <b>can</b> be revoked; rotate on each use.",
     "Logout: delete refresh token; optionally keep a <b>denylist</b> of access-token IDs (<code>jti</code>) in Redis until they expire."),
  h("Where to store the token in a browser?"),
  table(["Storage", "Risk"], [
    ["localStorage", "Readable by any JS → stolen by XSS"],
    ["HttpOnly cookie", "Not readable by JS; but sent automatically → need SameSite/CSRF protection"],
    ["Memory (JS variable) + refresh in HttpOnly cookie", "Common good balance for SPAs"],
  ]),
  h("JWT vs Sessions"),
  table(["", "Sessions", "JWT"], [
    ["State", "Stateful: stored on server (Redis)", "Stateless: data inside the signed token"],
    ["Per-request check", "Lookup in session store", "Verify signature (CPU only)"],
    ["Scaling", "Needs shared store", "Any server/service can verify with the key"],
    ["Revocation / logout", "Instant (delete)", "Hard until expiry → short expiry + refresh tokens + denylist"],
    ["Size", "Small cookie (ID only)", "Bigger (hundreds of bytes on every request)"],
    ["Data freshness", "Always current (role change applies immediately)", "Stale until token refreshes"],
    ["Best for", "Classic server-rendered web apps, need instant revoke", "APIs, mobile apps, microservices, SSO across domains"],
  ]),
  code("""
// npm i jsonwebtoken
const token = jwt.sign({ sub: user.id, role: user.role }, process.env.JWT_SECRET, { expiresIn: '15m' });

function auth(req, res, next) {
  const h = req.headers.authorization || '';
  const t = h.startsWith('Bearer ') ? h.slice(7) : null;
  try { req.user = jwt.verify(t, process.env.JWT_SECRET); next(); }
  catch { res.status(401).json({ error: 'invalid or expired token' }); }
}
app.get('/orders', auth, (req, res) => res.json(getOrders(req.user.sub)));
""", "Node.js demo with jsonwebtoken", "javascript"),
  ],
  ["JWT = header.payload.signature; base64 encoded (readable), signed (tamper-proof).",
   "Stateless: verify signature, no DB lookup → scales well across services.",
   "Weakness: revocation → short access tokens + refresh tokens (+ denylist).",
   "Sessions = server state, instant logout; JWT = stateless, good for APIs/microservices.",
   "Never put secrets in the payload; avoid localStorage for tokens."]),
]

from dg import *

APIS = [

L("l6", "L6", "woeqTo2wcBI", "APIs & REST: When to Use REST",
  "An <b>API</b> is a contract for how two programs talk. <b>REST</b> is the most common style: everything is a <b>resource</b> with a URL, and you act on it with HTTP methods (GET, POST, PUT, PATCH, DELETE).",
  [
  h("What is an API?"),
  analogy("A restaurant menu + waiter. You (client) don't enter the kitchen (server internals). You order from the menu (API), the waiter brings the dish (response)."),
  p("API = Application Programming Interface. It hides internal details and exposes only well-defined operations, inputs and outputs. Types you will meet: <b>REST</b>, <b>GraphQL</b> (L8), <b>gRPC</b> (L10), <b>WebSocket</b> (L28), <b>Webhooks</b> (L16)."),
  h("REST in one picture"),
  flow(860, 200, {
    "c": (90, 100, "Client", "client"),
    "s": (450, 100, "REST API server\n/users  /users/42  /users/42/orders", "svc"),
    "d": (780, 100, "DB", "db"),
  }, [("c","s","GET /users/42","off+"), ("s","c","200 OK {id:42, name:'Ani'}","off+ ok"), ("s","d","SELECT …")],
     "Resource = noun in the URL; action = HTTP method; data = JSON"),
  h("REST principles"),
  concepts(
    ("Resources (nouns)", "URL names the thing, not the action: <code>/users/42/orders</code>, not <code>/getOrdersOfUser?id=42</code>."),
    ("HTTP methods (verbs)", "The method says what to do with the resource."),
    ("Stateless", "Every request carries everything needed (auth token, params). Server keeps no client session in memory → easy horizontal scaling."),
    ("Client–server", "UI and backend evolve independently."),
    ("Cacheable", "GET responses can be cached (Cache-Control, ETag)."),
    ("Uniform interface", "Same conventions everywhere: standard methods, status codes, JSON representations."),
    ("Layered system", "Client doesn't know if it's talking to LB, cache, gateway or the real server."),
  ),
  h("HTTP methods"),
  table(["Method", "Purpose", "Example", "Idempotent?", "Safe?"], [
    ["GET", "Read", "<code>GET /users/42</code>", "Yes", "Yes"],
    ["POST", "Create / trigger action", "<code>POST /users</code>", "No (2 calls = 2 users)", "No"],
    ["PUT", "Replace whole resource", "<code>PUT /users/42</code> {full object}", "Yes", "No"],
    ["PATCH", "Partial update", "<code>PATCH /users/42</code> {email}", "Not guaranteed", "No"],
    ["DELETE", "Remove", "<code>DELETE /users/42</code>", "Yes", "No"],
  ]),
  concepts(
    ("Idempotent", "Calling it 1 time or 10 times leaves the server in the same state. Important for <b>retries</b>: safe to retry PUT/DELETE; for POST use an <b>Idempotency-Key</b> header (payments!)."),
    ("Safe", "Doesn't change anything (read-only)."),
  ),
  h("Status codes"),
  table(["Range", "Meaning", "Common ones"], [
    ["2xx", "Success", "200 OK · 201 Created · 204 No Content"],
    ["3xx", "Redirect", "301 Moved Permanently · 302 Found · 304 Not Modified"],
    ["4xx", "Client's fault", "400 Bad Request · 401 Unauthorized (not logged in) · 403 Forbidden (no permission) · 404 Not Found · 409 Conflict · 429 Too Many Requests"],
    ["5xx", "Server's fault", "500 Internal Error · 502 Bad Gateway · 503 Service Unavailable · 504 Gateway Timeout"],
  ]),
  h("Good REST API design habits"),
  code("""
GET    /api/v1/products?category=shoes&sort=price&limit=20   # filter, sort, paginate with query params
GET    /api/v1/products/123
POST   /api/v1/products            { "name": "...", "price": 999 }   -> 201 Created
PATCH  /api/v1/products/123        { "price": 899 }
DELETE /api/v1/products/123                                         -> 204 No Content
GET    /api/v1/users/42/orders     # nested resource
""", "REST endpoint examples", "http"),
  ul("Use plural nouns, lowercase, hyphens: <code>/order-items</code>.",
     "Version the API: <code>/api/v1/</code> so old clients keep working.",
     "Paginate big lists (L11), validate input, return clear error JSON.",
     "Use HTTPS, auth tokens, rate limiting."),
  h("When to use REST (and when not)"),
  table(["Use REST when", "Consider something else when"], [
    ["Public APIs, CRUD apps, web/mobile backends", "Client needs flexible, nested data in one call → <b>GraphQL</b>"],
    ["You want simplicity, caching, wide tool support", "Internal service-to-service, high performance → <b>gRPC</b>"],
    ["Resources map naturally to URLs", "Real-time two-way updates → <b>WebSockets</b>"],
  ]),
  ],
  ["API = contract between programs; REST = resources (nouns) + HTTP methods (verbs) + JSON.",
   "REST is stateless and cacheable → scales horizontally.",
   "GET/PUT/DELETE are idempotent; POST is not (use Idempotency-Key for payments).",
   "401 = who are you? 403 = I know you, but no. 429 = rate limited.",
   "Version APIs (/v1), paginate lists, use proper status codes."]),

L("l7", "L7", "UBO6Kq7sA4U", "Authentication & Authorization in APIs + API Headers",
  "<b>Authentication</b> = who are you? <b>Authorization</b> = what are you allowed to do? APIs check both on every request, usually using headers like <code>Authorization: Bearer &lt;token&gt;</code>.",
  [
  h("AuthN vs AuthZ"),
  table(["", "Authentication (AuthN)", "Authorization (AuthZ)"], [
    ["Question", "Who are you?", "What can you do?"],
    ["Happens", "First", "After authentication"],
    ["Example", "Login with email + password / OTP / Google", "Only admins can DELETE /users"],
    ["Fails with", "401 Unauthorized", "403 Forbidden"],
  ]),
  analogy("Airport: showing your passport at the entrance is authentication. Your boarding pass deciding which lounge/gate you can enter is authorization."),
  h("Common ways APIs authenticate"),
  concepts(
    ("Basic Auth", "<code>Authorization: Basic base64(user:password)</code> on every request. Simple but sends the password each time; only over HTTPS; rarely used for user-facing apps."),
    ("API Key", "A secret string identifying the calling <b>application</b> (<code>x-api-key: abc123</code>). Common for server-to-server / third-party APIs (Google Maps, OpenAI). Not tied to a user login."),
    ("Session + cookie", "Server stores session in memory/Redis, browser holds a <code>session_id</code> cookie (L32)."),
    ("Token (JWT)", "Server issues a signed token after login; client sends <code>Authorization: Bearer &lt;jwt&gt;</code>. Stateless (L33)."),
    ("OAuth 2.0", "Let a third-party app access your data without giving it your password (“Login with Google”). (Bonus video)"),
  ),
  seq(["Client", "API Server", "DB"], [
    (0, 1, "POST /login {email, password}"),
    (1, 2, "find user, compare bcrypt hash"),
    (2, 1, "user found ✓", "dash"),
    (1, 0, "200 { token }", "ok"),
    ("note", 0, "store token"),
    (0, 1, "GET /orders\nAuthorization: Bearer <token>"),
    (1, 1, "verify token → userId, role"),
    (1, 0, "200 orders  (or 401 / 403)", "ok"),
  ], 760, "Login once, then send the token in a header on every request"),
  h("Authorization models"),
  concepts(
    ("RBAC", "Role-Based Access Control: users get roles (admin, editor, viewer); roles have permissions. Most common."),
    ("ABAC", "Attribute-Based: rules on attributes (“user.dept == doc.dept AND time &lt; 6pm”). More flexible, more complex."),
    ("Ownership checks", "User can edit <i>their own</i> post: <code>post.authorId == token.userId</code>. Missing this check is a classic bug (IDOR)."),
  ),
  h("API headers you should know"),
  table(["Header", "Direction", "Purpose"], [
    ["<code>Authorization</code>", "Request", "Credentials: <code>Bearer &lt;token&gt;</code>, <code>Basic …</code>"],
    ["<code>Content-Type</code>", "Both", "Format of the body: <code>application/json</code>, <code>multipart/form-data</code>"],
    ["<code>Accept</code>", "Request", "Format the client wants back"],
    ["<code>Cookie</code> / <code>Set-Cookie</code>", "Req / Resp", "Send / set cookies (session ids). Flags: HttpOnly, Secure, SameSite"],
    ["<code>Cache-Control</code>, <code>ETag</code>, <code>If-None-Match</code>", "Both", "Caching and conditional requests (304 Not Modified)"],
    ["<code>User-Agent</code>", "Request", "Which client/browser"],
    ["<code>x-api-key</code>", "Request", "Custom header for API keys"],
    ["<code>Idempotency-Key</code>", "Request", "Safely retry POSTs without duplicates"],
    ["<code>X-RateLimit-Remaining</code>, <code>Retry-After</code>", "Response", "Rate limit info"],
    ["<code>Access-Control-Allow-Origin</code>", "Response", "CORS: which websites may call this API from the browser"],
  ]),
  tip("Always send credentials over HTTPS, store passwords as <b>bcrypt/argon2 hashes</b> (never plain text), and keep tokens short-lived."),
  ],
  ["AuthN = identity (401). AuthZ = permissions (403).",
   "API key identifies an app; Bearer token identifies a logged-in user.",
   "RBAC = roles → permissions; always also check ownership.",
   "Know headers: Authorization, Content-Type, Accept, Cookie, Cache-Control, CORS."]),

L("l8", "L8", "NKHZ1g9yDRM", "GraphQL: Queries, Mutations & Subscriptions",
  "<b>GraphQL</b> is a query language for APIs: there is <b>one endpoint</b>, and the client says <b>exactly which fields</b> it wants. No over-fetching, no under-fetching.",
  [
  h("The problem GraphQL solves"),
  concepts(
    ("Over-fetching", "<code>GET /users/42</code> returns 30 fields but the mobile screen needs only <code>name</code> and <code>avatar</code>. Wasted bandwidth."),
    ("Under-fetching (many calls)", "To show a user, their posts and each post's comments you call <code>/users/42</code>, then <code>/users/42/posts</code>, then <code>/posts/1/comments</code>, <code>/posts/2/comments</code>… many round trips."),
  ),
  flow(900, 260, {
    "c1": (70, 90, "Client", "client"),
    "a": (330, 30, "GET /users/42", "svc"), "b": (330, 90, "GET /users/42/posts", "svc"), "cc": (330, 150, "GET /posts/:id/comments ×N", "svc"),
    "c2": (570, 215, "Client", "client"),
    "g": (790, 215, "POST /graphql\n(one request)", "svc"),
    "n": (200, 225, "REST: many round trips", "note"),
    "n2": (680, 160, "GraphQL: one shaped request", "note"),
  }, [("c1","a"), ("c1","b"), ("c1","cc","","bad"), ("c2","g","exact fields","ok")],
     "REST needs several calls; GraphQL gets the same data in one request"),
  h("Core concepts"),
  concepts(
    ("Schema", "Strongly typed contract describing all types and operations (SDL)."),
    ("Query", "Read data (like GET)."),
    ("Mutation", "Write data: create/update/delete (like POST/PUT/DELETE)."),
    ("Subscription", "Real-time updates pushed from server, usually over WebSockets (new comment, live score)."),
    ("Resolver", "A function on the server that fetches the data for one field. The GraphQL engine calls resolvers for each requested field."),
    ("Single endpoint", "Everything goes to <code>POST /graphql</code>; the body contains the query."),
  ),
  code("""
type User { id: ID!  name: String!  email: String  posts: [Post!]! }
type Post { id: ID!  title: String!  comments: [Comment!]! }

type Query        { user(id: ID!): User }
type Mutation     { createPost(title: String!): Post }
type Subscription { commentAdded(postId: ID!): Comment }
""", "Schema (SDL)", "graphql"),
  code("""
query {
  user(id: 42) {
    name
    posts { title  comments { text } }
  }
}
# -> { "data": { "user": { "name": "Ani", "posts": [ { "title": "...", "comments": [...] } ] } } }

mutation { createPost(title: "Hello") { id title } }

subscription { commentAdded(postId: 7) { text author { name } } }
""", "Query, mutation, subscription", "graphql"),
  h("Trade-offs"),
  table(["", "REST", "GraphQL"], [
    ["Endpoints", "Many (one per resource)", "One (/graphql)"],
    ["Data shape", "Server decides", "Client decides"],
    ["HTTP caching", "Easy (GET URLs)", "Harder (all POSTs) → client caches (Apollo), persisted queries"],
    ["Errors", "HTTP status codes", "Usually 200 with an <code>errors</code> array"],
    ["Versioning", "/v1, /v2", "Evolve schema, deprecate fields"],
    ["Risks", "Over/under fetching", "Expensive deep queries (limit depth/complexity), N+1 resolver problem (use DataLoader batching)"],
    ["Best for", "Simple CRUD, public APIs", "Complex UIs, many client types (web/mobile), aggregating many services"],
  ]),
  ],
  ["One endpoint; client asks for exact fields → no over/under-fetching.",
   "Query = read, Mutation = write, Subscription = real-time (WebSocket).",
   "Resolvers fetch each field; N+1 problem → DataLoader batching.",
   "Harder HTTP caching and need query depth/complexity limits."]),

L("l9", "L9", "1J7_DnupMUM", "HTTP/1.1 vs HTTP/2 vs HTTP/3",
  "Each HTTP version fixes the previous one's bottleneck: <b>HTTP/1.1</b> one request at a time per connection, <b>HTTP/2</b> many streams on one TCP connection, <b>HTTP/3</b> runs on <b>QUIC (UDP)</b> so one lost packet doesn't block everything.",
  [
  h("HTTP/1.1 (1997)"),
  concepts(
    ("Text protocol", "Human-readable requests/responses."),
    ("Keep-alive", "Reuse a TCP connection for several requests (HTTP/1.0 opened a new one each time)."),
    ("Head-of-line (HOL) blocking", "On one connection, request 2 waits until response 1 finishes. Browsers open ~6 parallel connections per domain as a workaround; devs used sprites, bundling, domain sharding."),
  ),
  h("HTTP/2 (2015)"),
  concepts(
    ("Binary framing", "Messages split into small binary frames; faster to parse."),
    ("Multiplexing", "Many requests/responses (streams) in parallel over <b>one</b> TCP connection, interleaved."),
    ("Header compression (HPACK)", "Repeated headers (cookies, user-agent) aren't re-sent in full."),
    ("Server push", "Server could send files before asked (now mostly deprecated)."),
    ("Remaining problem", "<b>TCP-level HOL blocking</b>: if one TCP packet is lost, TCP holds <i>all</i> streams until it's retransmitted, because TCP guarantees order for the whole connection."),
  ),
  h("HTTP/3 (2022)"),
  concepts(
    ("QUIC over UDP", "Reliability and ordering are done per <b>stream</b> inside QUIC, so a lost packet only blocks its own stream."),
    ("Faster handshake", "Transport + TLS 1.3 handshake combined: 1 RTT for new connections, <b>0-RTT</b> on resume. (TCP+TLS needs 2–3 RTT.)"),
    ("Connection migration", "Connection ID instead of IP:port → switching Wi-Fi to 4G doesn't break the connection."),
    ("Always encrypted", "TLS 1.3 is built in."),
  ),
  flow(900, 250, {
    "a": (140, 25, "HTTP/1.1", "note"), "b": (450, 25, "HTTP/2", "note"), "c": (760, 25, "HTTP/3", "note"),
    "a1": (140, 75, "req1 → res1", "svc"), "a2": (140, 135, "then req2 → res2", "svc"), "a3": (140, 195, "then req3 → res3", "svc"),
    "b1": (450, 110, "one TCP connection\ns1 s2 s3 s1 s2 (interleaved)", "svc", 250, 70),
    "bx": (450, 200, "lost packet → ALL streams wait", "note"),
    "c1": (760, 110, "QUIC over UDP\ns1 | s2 | s3 independent", "svc", 250, 70),
    "cx": (760, 200, "lost packet → only that stream waits", "note"),
  }, [("a1","a2"), ("a2","a3")],
     "Sequential → multiplexed over TCP → independent streams over QUIC"),
  table(["", "HTTP/1.1", "HTTP/2", "HTTP/3"], [
    ["Transport", "TCP", "TCP", "QUIC (UDP)"],
    ["Format", "Text", "Binary frames", "Binary frames"],
    ["Parallel requests", "No (needs multiple connections)", "Yes, multiplexing", "Yes, independent streams"],
    ["HOL blocking", "HTTP level", "TCP level", "Solved"],
    ["Header compression", "No", "HPACK", "QPACK"],
    ["Handshake", "TCP (+TLS)", "TCP + TLS", "1-RTT / 0-RTT"],
  ]),
  h("Extra from the notes: the new HTTP QUERY method"),
  p("Problem for years: complex searches with big filters don't fit nicely in a GET URL (length limits, ugly, logged), but using POST for a read is wrong semantically (POST isn't safe, idempotent or cacheable). The proposed <b>QUERY</b> method is like a GET that is allowed to carry a <b>request body</b>."),
  table(["", "GET", "POST", "QUERY"], [
    ["Body", "No", "Yes", "Yes"],
    ["Safe (read-only)", "Yes", "No", "Yes"],
    ["Idempotent (retry-safe)", "Yes", "No", "Yes"],
    ["Cacheable", "Yes", "Rarely", "Yes (cache key includes body)"],
  ]),
  code("""
QUERY /products HTTP/1.1
Content-Type: application/json

{ "category": "laptop", "price": { "min": 50000, "max": 120000 }, "brands": ["dell","hp"] }
""", "QUERY request example", "http"),
  p("It is still an IETF draft with limited framework/browser support; until it lands, most APIs keep using <code>POST /search</code>."),
  ],
  ["HTTP/1.1: one request at a time per connection (HOL blocking), keep-alive.",
   "HTTP/2: binary + multiplexing over one TCP connection + HPACK, but TCP HOL blocking remains.",
   "HTTP/3: QUIC over UDP, per-stream reliability, 0-RTT, connection migration.",
   "QUERY method = safe, idempotent read with a body (draft)."]),

L("l10", "L10", "cxwUT02j5HM", "gRPC Explained",
  "<b>gRPC</b> lets one service call a function on another service as if it were local. It uses <b>Protocol Buffers</b> (compact binary) over <b>HTTP/2</b>, so it is much faster than JSON/REST and supports streaming.",
  [
  h("RPC idea"),
  p("RPC = Remote Procedure Call. Instead of “send HTTP request to URL”, you write <code>userService.GetUser(42)</code>; a generated <b>stub</b> turns it into a network call, and the server runs the real function."),
  flow(900, 170, {
    "c": (90, 85, "Order Service\n(client code)", "client"),
    "cs": (280, 85, "Client stub\n(generated)", "svc"),
    "ss": (620, 85, "Server stub\n(generated)", "svc"),
    "s": (810, 85, "User Service\nGetUser()", "svc"),
  }, [("c","cs","GetUser(42)"), ("cs","ss","Protobuf bytes over HTTP/2","acc"), ("ss","s","call")],
     "Looks like a local function call; stubs handle serialization and network"),
  h("Protocol Buffers"),
  p("Binary serialization format by Google. You define messages and services in a <code>.proto</code> file; the compiler (<code>protoc</code>) generates client and server code in many languages."),
  code("""
syntax = "proto3";

service UserService {
  rpc GetUser (UserRequest) returns (UserResponse);              // unary
  rpc ListUsers (Empty) returns (stream UserResponse);           // server streaming
  rpc UploadLogs (stream LogLine) returns (Summary);             // client streaming
  rpc Chat (stream ChatMsg) returns (stream ChatMsg);            // bi-directional
}

message UserRequest  { int32 id = 1; }
message UserResponse { int32 id = 1; string name = 2; string email = 3; }
""", "user.proto", "protobuf"),
  p("The numbers (<code>= 1</code>, <code>= 2</code>) are field tags; on the wire only the tag + value are sent, not the field names → much smaller than JSON. Example: JSON <code>{\"id\":42,\"name\":\"Ani\"}</code> ≈ 22 bytes; protobuf ≈ 7 bytes."),
  h("4 types of communication"),
  table(["Type", "Pattern", "Example"], [
    ["Unary", "1 request → 1 response", "GetUser"],
    ["Server streaming", "1 request → stream of responses", "Live stock prices, download big list"],
    ["Client streaming", "stream of requests → 1 response", "Upload logs / sensor data"],
    ["Bidirectional", "both stream at the same time", "Chat, multiplayer"],
  ]),
  h("REST vs GraphQL vs gRPC"),
  table(["", "REST", "GraphQL", "gRPC"], [
    ["Format", "JSON (text)", "JSON", "Protobuf (binary)"],
    ["Transport", "HTTP/1.1 or 2", "HTTP", "HTTP/2"],
    ["Contract", "Optional (OpenAPI)", "Schema", "Strict .proto"],
    ["Streaming", "No", "Subscriptions", "Yes, 4 modes"],
    ["Browser support", "Native", "Native", "Needs gRPC-Web proxy"],
    ["Human readable", "Yes", "Yes", "No"],
    ["Best for", "Public APIs", "Flexible client data", "Internal microservice calls, low latency"],
  ]),
  tip("Typical architecture: browser ↔ REST/GraphQL at the API gateway; services behind it talk to each other over gRPC. Why not GraphQL subscriptions or WebSockets between services? They are built for clients; gRPC gives typed contracts, generated code and HTTP/2 streaming for service-to-service calls."),
  ],
  ["gRPC = RPC framework: Protobuf + HTTP/2 + generated stubs.",
   "Binary, small, fast, strongly typed via .proto contract.",
   "4 modes: unary, server streaming, client streaming, bidirectional.",
   "Great for internal service-to-service; not native in browsers."]),

L("l11", "L11", "PzLWo3rf89g", "Pagination in REST APIs: Offset vs Cursor",
  "Never return 1 million rows at once. <b>Pagination</b> returns data in pages. <b>Offset</b> pagination says “skip N rows”; <b>cursor</b> pagination says “give me rows after this one”, which is faster and stable for big, changing data.",
  [
  h("Why paginate?"),
  ul("Huge responses are slow, waste memory and bandwidth, and can crash clients.",
     "Users only see ~20 items at a time anyway (feeds, search results, orders)."),
  h("1. Offset (limit/offset) pagination"),
  code("""
GET /products?limit=10&offset=20          # or ?page=3&size=10

SELECT * FROM products ORDER BY id LIMIT 10 OFFSET 20;
""", "Offset pagination", "sql"),
  concepts(
    ("Pros", "Simple; can jump to any page (“go to page 50”); easy to show total pages."),
    ("Con 1: slow at depth", "<code>OFFSET 1000000</code> makes the DB read and throw away 1,000,000 rows. Gets slower the deeper you go."),
    ("Con 2: inconsistent", "If a new row is inserted while the user is paging, items shift → duplicates or skipped items on the next page."),
  ),
  flow(880, 140, {
    "p1": (130, 50, "Page 1: A B C D E", "svc"),
    "ins": (440, 50, "new item Z inserted at top", "hot"),
    "p2": (750, 50, "Page 2: E F G H I", "svc"),
    "n": (440, 115, "E appears twice — every row shifted by one", "note"),
  }, [("p1","ins"), ("ins","p2","","bad")],
     "The shifting-data problem of offset pagination"),
  h("2. Cursor (keyset) pagination"),
  code("""
GET /products?limit=10                      -> returns items + "next_cursor": "id_120"
GET /products?limit=10&cursor=id_120        -> next page

SELECT * FROM products WHERE id > 120 ORDER BY id LIMIT 10;   -- uses the index, always fast
""", "Cursor pagination", "sql"),
  code("""
{
  "data": [ ... 10 products ... ],
  "next_cursor": "eyJpZCI6MTMwfQ==",
  "has_more": true
}
""", "Typical response (cursor is often base64 of {\"id\":130}, opaque to the client)", "json"),
  concepts(
    ("Pros", "Constant speed at any depth (index seek, no skipping); stable when new rows are inserted; perfect for infinite scroll."),
    ("Cons", "Can't jump to page 50; total count is extra work; cursor column must be unique + sortable (use <code>(created_at, id)</code> as tie-breaker)."),
  ),
  table(["", "Offset", "Cursor"], [
    ["Query", "LIMIT n OFFSET k", "WHERE id &gt; last_id LIMIT n"],
    ["Performance at deep pages", "Slow (O(offset))", "Fast (index seek)"],
    ["Data changes while paging", "Duplicates / skips", "Stable"],
    ["Jump to page N", "Yes", "No"],
    ["Use for", "Admin tables, small data, numbered pages", "Feeds, timelines, chats, large tables, infinite scroll"],
  ]),
  ],
  ["Offset = LIMIT/OFFSET: simple, page jumps, but slow and inconsistent at scale.",
   "Cursor = WHERE id > cursor: fast, stable, infinite scroll; no page jumps.",
   "Cursor must be unique & sortable; encode it (base64) so it's opaque.",
   "Return next_cursor + has_more in the response."]),

L("l12", "L12", "M0MXtYCxCoA", "GraphQL Pagination: Nodes, Edges & Cursors",
  "GraphQL supports offset too, but the standard is the <b>Relay connection</b> pattern: a list is a <b>connection</b> with <b>edges</b> (each has a <b>cursor</b> and a <b>node</b>) plus <b>pageInfo</b>.",
  [
  h("Three strategies in GraphQL"),
  concepts(
    ("Offset", "<code>products(limit: 10, offset: 20)</code>: same pros/cons as REST."),
    ("Simple cursor", "<code>products(first: 10, after: \"abc\")</code> returning a list + nextCursor."),
    ("Relay Connection (standard)", "Structured shape that every client library (Apollo, Relay) understands."),
  ),
  h("Connection shape"),
  flow(800, 250, {
    "c": (120, 125, "products\n(connection)", "svc"),
    "e": (340, 70, "edges [ ]", "svc"),
    "pi": (340, 190, "pageInfo", "svc"),
    "cu": (600, 35, "cursor\n(position of this item)", "cache"),
    "n": (600, 110, "node\n(the actual Product)", "client"),
    "pp": (610, 200, "hasNextPage · hasPreviousPage\nstartCursor · endCursor", "cache"),
  }, [("c","e"), ("c","pi"), ("e","cu"), ("e","n"), ("pi","pp")],
     "Connection → edges (cursor + node) + pageInfo"),
  code("""
query {
  products(first: 3, after: "Y3Vyc29yOjEw") {
    edges {
      cursor
      node { id name price }
    }
    pageInfo { hasNextPage endCursor }
    totalCount
  }
}
""", "Relay-style query", "graphql"),
  code("""
{ "data": { "products": {
    "edges": [
      { "cursor": "Y3Vyc29yOjEx", "node": { "id": "11", "name": "Mouse", "price": 499 } },
      { "cursor": "Y3Vyc29yOjEy", "node": { "id": "12", "name": "Pad",   "price": 199 } },
      { "cursor": "Y3Vyc29yOjEz", "node": { "id": "13", "name": "Cable", "price": 99  } }
    ],
    "pageInfo": { "hasNextPage": true, "endCursor": "Y3Vyc29yOjEz" } } } }
""", "Response: pass endCursor as 'after' to get the next page", "json"),
  concepts(
    ("Why edges, not just nodes?", "The edge can hold data about the <b>relationship</b> (cursor, “friendsSince”, role in a group), separate from the node itself."),
    ("Arguments", "<code>first</code> + <code>after</code> = forward; <code>last</code> + <code>before</code> = backward."),
    ("Cursors are opaque", "Usually base64 of the id/timestamp; clients must not parse them."),
  ),
  ],
  ["Relay connection = edges[{cursor, node}] + pageInfo{hasNextPage, endCursor}.",
   "Forward: first/after. Backward: last/before.",
   "Edges can carry relationship metadata; cursors are opaque strings.",
   "Same reasons as REST: cursor beats offset for large, changing lists."]),

L("l13", "L13", "ZnnCh-H3sXQ", "gRPC Pagination",
  "gRPC has no built-in paging, so you put paging fields in the <b>.proto messages</b> (<code>page_size</code> + <code>page_token</code> → <code>next_page_token</code>, Google's standard style), or use <b>server streaming</b> for large result sets.",
  [
  h("Option 1: page token in messages (most common)"),
  code("""
service ProductService {
  rpc ListProducts (ListProductsRequest) returns (ListProductsResponse);
}

message ListProductsRequest {
  int32  page_size  = 1;   // how many items the client wants (server may cap it)
  string page_token = 2;   // empty for first page; opaque cursor afterwards
}

message ListProductsResponse {
  repeated Product products        = 1;
  string           next_page_token = 2;   // empty string = no more pages
}
""", "Cursor-style paging in protobuf", "protobuf"),
  seq(["Client", "ProductService", "DB"], [
    (0, 1, "ListProducts(page_size=20, page_token=\"\")"),
    (1, 2, "WHERE id > 0 LIMIT 21"),
    (1, 0, "20 products, next_page_token=\"b64(id=20)\"", "ok"),
    (0, 1, "ListProducts(page_size=20, page_token=\"b64(id=20)\")"),
    (1, 2, "WHERE id > 20 LIMIT 21"),
    (1, 0, "last products, next_page_token=\"\"  → done", "ok"),
  ], 780, "Fetch one extra row (LIMIT n+1) to know whether another page exists"),
  h("Option 2: server streaming"),
  code("""
rpc StreamProducts (StreamRequest) returns (stream Product);
""", "Stream instead of pages", "protobuf"),
  p("Server sends products one by one over a single HTTP/2 stream; the client processes them as they arrive. Good for exports, sync jobs and huge result sets; not for UIs that need “page 2”."),
  table(["", "Page token (unary)", "Server streaming"], [
    ["Best for", "UIs, APIs with pages", "Bulk export, data sync, real-time feeds"],
    ["Resume after failure", "Easy: keep the token", "Must handle broken streams yourself"],
    ["Memory", "Bounded per page", "Constant, processed incrementally"],
  ]),
  ul("Treat tokens as opaque (base64 of last id + filters); validate them on the server.",
     "Cap <code>page_size</code> (e.g. max 100) to protect the server.",
     "If filters change between calls, reject the old token (INVALID_ARGUMENT)."),
  ],
  ["gRPC paging = page_size + page_token in request, next_page_token in response.",
   "Empty next_page_token means last page.",
   "Server streaming is the alternative for huge/bulk results.",
   "Fetch n+1 rows to know if there is a next page."]),
]

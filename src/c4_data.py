import math
from dg import *


def ring(servers, keys, cap, w=560, h=420):
    """servers: [(angle_deg, label, cls)], keys: [(angle_deg, label, owner_label)]"""
    cx, cy, r = w / 2, h / 2 + 5, 150
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" class="e" stroke-width="2"/>']
    def pt(a, rr):
        t = math.radians(a - 90)
        return cx + rr * math.cos(t), cy + rr * math.sin(t)
    for a, lab, owner in keys:
        x, y = pt(a, r)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" class="n cache"/>')
        tx, ty = pt(a, r - 34)
        out.append(f'<text class="t el" font-size="12.5" text-anchor="middle" x="{tx:.1f}" y="{ty+4:.1f}">{lab}→{owner}</text>')
    for a, lab, cls in servers:
        x, y = pt(a, r)
        ww = len(lab) * 7.6 + 22
        lx, ly = pt(a, r + 26 + (ww / 2) * abs(math.sin(math.radians(a))))
        out.append(f'<rect class="n {cls}" x="{lx-ww/2:.1f}" y="{ly-15:.1f}" width="{ww:.1f}" height="30" rx="6"/>')
        out.append(f'<text class="t" font-size="13.5" text-anchor="middle" x="{lx:.1f}" y="{ly+5:.1f}">{lab}</text>')
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" class="n {cls}"/>')
    out.append(f'<text class="t note" font-size="12" text-anchor="middle" x="{cx}" y="{cy+4}">clockwise →</text>')
    svg = f'<svg class="dg" viewBox="0 0 {w} {h}" width="{w}" role="img" aria-label="{cap}">{"".join(out)}</svg>'
    return f'<figure class="diagram">{svg}<figcaption>{cap}</figcaption></figure>'


DATA = [

L("l20", "L20", "ITyKGu7_p9U", "SQL or NoSQL? The Right Way to Choose",
  "<b>SQL</b> databases store data in tables with a fixed schema, joins and strong ACID transactions. <b>NoSQL</b> databases (document, key-value, wide-column, graph) trade some of that for flexible schemas and easy horizontal scaling. Choose by <b>data shape, access pattern, consistency and scale</b>.",
  [
  h("SQL (relational)"),
  concepts(
    ("Structure", "Tables, rows, columns; fixed schema; relationships via foreign keys; JOINs."),
    ("ACID", "<b>A</b>tomicity (all or nothing), <b>C</b>onsistency (rules/constraints always hold), <b>I</b>solation (concurrent transactions don't interfere), <b>D</b>urability (committed = saved, even after crash)."),
    ("Scaling", "Mostly vertical; reads scale with replicas; writes need sharding (hard)."),
    ("Examples", "PostgreSQL, MySQL, Oracle, SQL Server."),
  ),
  h("NoSQL families"),
  table(["Type", "Data model", "Good for", "Examples"], [
    ["Key-Value", "key → value (opaque blob)", "Caching, sessions, counters, carts", "Redis, DynamoDB, Memcached"],
    ["Document", "JSON-like documents, nested, flexible fields", "Catalogs, user profiles, CMS", "MongoDB, Couchbase, Firestore"],
    ["Wide-column", "Rows with dynamic columns grouped by partition key", "Huge write volume, time-series, messages, IoT", "Cassandra, HBase, ScyllaDB"],
    ["Graph", "Nodes + edges", "Social networks, recommendations, fraud rings", "Neo4j, Amazon Neptune"],
  ]),
  h("Side by side"),
  table(["", "SQL", "NoSQL"], [
    ["Schema", "Fixed, defined up front", "Flexible / schema-less"],
    ["Relationships", "Strong: JOINs, foreign keys", "Weak: denormalize/embed data"],
    ["Transactions", "Full ACID", "Often per-item; some support multi-item (Mongo, DynamoDB)"],
    ["Consistency", "Strong", "Often eventual (tunable)"],
    ["Scaling", "Vertical + read replicas", "Horizontal by design (built-in sharding)"],
    ["Query", "Powerful SQL, ad-hoc queries", "Optimized for known access patterns"],
    ["BASE vs ACID", "ACID", "BASE: Basically Available, Soft state, Eventually consistent"],
  ]),
  h("How to choose (the right way)"),
  ol("<b>Data shape</b>: highly related data with many joins (orders, payments, users) → SQL. Self-contained nested objects → document store.",
     "<b>Consistency needs</b>: money, inventory, bookings → SQL/ACID. Likes, views, feeds → eventual is fine.",
     "<b>Access patterns</b>: known simple lookups by key at massive scale → key-value / wide-column. Ad-hoc reporting → SQL.",
     "<b>Scale</b>: write-heavy, TBs–PBs, multi-region → Cassandra/DynamoDB.",
     "<b>Team familiarity</b> and ecosystem matter too."),
  tip("Real systems are <b>polyglot</b>: Postgres for users/orders, Redis for cache/sessions, Cassandra/DynamoDB for messages, Elasticsearch for search, S3 for files. Say “SQL by default unless there's a reason”, then name the reason."),
  ],
  ["SQL = tables, schema, JOINs, ACID; scale reads with replicas.",
   "NoSQL types: key-value, document, wide-column, graph.",
   "NoSQL = flexible schema + easy horizontal scale, often eventual consistency (BASE).",
   "Choose by data shape, consistency, access pattern, scale; real systems use several."]),

L("l21", "L21", "8PSM3CeNzQI", "Database Sharding",
  "<b>Sharding</b> splits one big table across many database servers (<b>shards</b>), each holding a subset of rows chosen by a <b>shard key</b>. It scales writes and storage beyond one machine.",
  [
  h("Before sharding, try these"),
  ol("Vertical scaling (bigger DB server).", "Indexes and query optimization.", "Caching (Redis) for reads.",
     "<b>Read replicas</b>: primary handles writes, replicas serve reads.",
     "<b>Partitioning</b> inside one server (split table by date/range)."),
  p("Shard when <b>writes</b> or <b>data size</b> exceed one machine."),
  flow(900, 260, {
    "app": (90, 130, "App", "client"),
    "r": (290, 130, "Shard router\nshard = f(user_id)", "svc"),
    "s1": (560, 40, "Shard 1\nusers 1 – 1M", "db"), "s2": (560, 130, "Shard 2\nusers 1M – 2M", "db"), "s3": (560, 220, "Shard 3\nusers 2M – 3M", "db"),
    "r1": (790, 40, "replica", "db", 90), "r2": (790, 130, "replica", "db", 90), "r3": (790, 220, "replica", "db", 90),
  }, [("app","r"), ("r","s1"), ("r","s2"), ("r","s3"), ("s1","r1","","dash"), ("s2","r2","","dash"), ("s3","r3","","dash")],
     "Each shard holds part of the data, and usually has its own replicas for availability"),
  h("Partitioning vs sharding vs replication"),
  table(["", "What", "Why"], [
    ["Replication", "Same data copied to many servers", "Availability + read scaling"],
    ["Vertical partitioning", "Split columns/tables (profile table vs activity table)", "Smaller, focused tables"],
    ["Horizontal partitioning", "Split rows of one table", "Smaller tables / indexes"],
    ["Sharding", "Horizontal partitioning across <b>different machines</b>", "Scale writes + storage"],
  ]),
  h("Sharding strategies"),
  table(["Strategy", "How", "Pros", "Cons"], [
    ["Range-based", "user_id 1–1M → S1, 1M–2M → S2; or by date", "Range queries easy; simple", "Hotspots (new users all hit last shard)"],
    ["Hash-based", "<code>hash(user_id) % N</code>", "Even distribution", "Range queries hit all shards; changing N moves almost all data → use consistent hashing (L22)"],
    ["Directory / lookup", "Lookup table: key → shard", "Fully flexible, easy rebalancing", "Lookup table is extra hop + must be highly available"],
    ["Geo-based", "India users → Mumbai shard, EU → Frankfurt", "Low latency, data residency laws", "Uneven load across regions"],
  ]),
  h("Choosing a shard key"),
  ul("<b>High cardinality</b> (many distinct values) and <b>even distribution</b>.",
     "Matches the most common query, so most queries hit <b>one</b> shard (e.g. shard chats by chat_id, orders by user_id).",
     "Avoid keys that create <b>hot shards</b> (celebrity user, current date)."),
  h("Problems sharding creates"),
  concepts(
    ("Cross-shard queries/joins", "Must query many shards and merge in the app (scatter-gather) → slow."),
    ("Cross-shard transactions", "No simple ACID across shards; need 2-phase commit or Sagas."),
    ("Hotspots", "One shard gets most traffic. Fix: better key, add salt/suffix to hot keys, split hot shard."),
    ("Resharding", "Adding shards means moving data; plan with consistent hashing or many virtual shards."),
    ("Unique IDs", "Auto-increment per shard collides → use Snowflake IDs / UUIDs."),
    ("Operational complexity", "Backups, migrations, monitoring × N. Managed options: Vitess, Citus, MongoDB sharding, DynamoDB/Cassandra (auto-partitioned)."),
  ),
  ],
  ["Sharding = split rows across machines by a shard key; scales writes + storage.",
   "Try indexes, caching, replicas before sharding.",
   "Strategies: range, hash, directory, geo. Hash % N breaks on resize → consistent hashing.",
   "Good key: high cardinality, even spread, matches main query.",
   "Costs: cross-shard joins/transactions, hotspots, resharding."]),

L("l22", "L22", "kLDVK1LTBM4", "Consistent Hashing",
  "With <code>hash(key) % N</code>, adding or removing one server moves almost every key. <b>Consistent hashing</b> puts servers and keys on a <b>ring</b>; a key belongs to the next server clockwise, so changing servers moves only <b>~1/N</b> of the keys.",
  [
  h("The problem with modulo hashing"),
  table(["key hash", "% 3 servers", "% 4 servers (one added)", "Moved?"], [
    ["10", "S1", "S2", "yes"], ["11", "S2", "S3", "yes"], ["12", "S0", "S0", "no"],
    ["13", "S1", "S1", "no"], ["14", "S2", "S2", "no"], ["15", "S0", "S3", "yes"],
  ]),
  p("In general ~(N−1)/N of keys move → for a cache, almost everything becomes a miss at once (cache stampede on the DB); for a DB, massive data migration."),
  h("The hash ring"),
  ol("Hash space is a circle, e.g. 0 … 2³² − 1.",
     "Hash each <b>server</b> (by name/IP) to a position on the ring.",
     "Hash each <b>key</b> to a position; walk <b>clockwise</b> to the first server → that server owns the key."),
  ring([(20, "S1", "svc"), (140, "S2", "svc"), (250, "S3", "svc")],
       [(60, "k1", "S2"), (100, "k2", "S2"), (190, "k3", "S3"), (300, "k4", "S1"), (350, "k5", "S1")],
       "Keys go clockwise to the next server"),
  ring([(20, "S1", "svc"), (140, "S2", "svc"), (250, "S3", "svc"), (80, "S4 (new)", "hot")],
       [(60, "k1", "S4"), (100, "k2", "S2"), (190, "k3", "S3"), (300, "k4", "S1"), (350, "k5", "S1")],
       "Adding S4 between S1 and S2: only k1 moves (from S2 to S4). Every other key stays."),
  h("Virtual nodes"),
  p("With few servers, positions on the ring are uneven → one server may own a huge arc (hotspot). Fix: put each physical server on the ring many times (<b>virtual nodes</b>, e.g. 100–200 each: S1#1, S1#2 …)."),
  ul("Load spreads much more evenly.",
     "When a server leaves, its load is shared by <b>many</b> servers, not just one neighbour.",
     "Stronger machines can get more virtual nodes (weighting)."),
  h("Where it's used"),
  ul("Distributed caches (Memcached clients, Redis Cluster uses a similar idea with 16384 hash slots).",
     "Cassandra, DynamoDB, Riak partition placement.",
     "Load balancers with sticky routing, CDNs, chat-server assignment (L30)."),
  ],
  ["hash % N moves almost all keys when N changes.",
   "Ring: key → next server clockwise; adding/removing a server moves only ~1/N of keys.",
   "Virtual nodes = many positions per server → even load + smooth failover.",
   "Used by Cassandra, DynamoDB, distributed caches."]),

L("l23", "L23", "nns1mhlxTJ8", "Redis Crash Course",
  "<b>Redis</b> is an <b>in-memory</b> key-value data store with rich data structures. It's extremely fast (sub-millisecond), so it's used for caching, sessions, rate limiting, leaderboards, counters, pub/sub and distributed locks.",
  [
  h("Why is Redis so fast?"),
  ul("Data lives in <b>RAM</b>.", "Single-threaded command execution → no locking overhead; every command is <b>atomic</b>.",
     "Efficient data structures and simple protocol; I/O multiplexing (epoll) handles many clients."),
  h("Data structures"),
  table(["Type", "Commands", "Use case"], [
    ["String", "<code>SET</code> <code>GET</code> <code>INCR</code> <code>SETEX</code>", "Cache values, counters, rate limits"],
    ["Hash", "<code>HSET</code> <code>HGET</code> <code>HGETALL</code>", "Object fields (user:42 → name, email)"],
    ["List", "<code>LPUSH</code> <code>RPOP</code> <code>LRANGE</code>", "Queues, recent items feed"],
    ["Set", "<code>SADD</code> <code>SISMEMBER</code> <code>SINTER</code>", "Unique visitors, tags, mutual friends"],
    ["Sorted Set (ZSet)", "<code>ZADD</code> <code>ZRANGE</code> <code>ZREVRANK</code>", "Leaderboards, priority queues, time-ordered data"],
    ["Bitmap / HyperLogLog", "<code>SETBIT</code> / <code>PFADD</code> <code>PFCOUNT</code>", "Daily active flags / approximate unique counts"],
    ["Streams", "<code>XADD</code> <code>XREADGROUP</code>", "Kafka-like event log with consumer groups"],
    ["Geo", "<code>GEOADD</code> <code>GEOSEARCH</code>", "Nearby drivers/restaurants"],
  ]),
  code("""
SET user:42:name "Ani"            # string
SET otp:9876 "4321" EX 300        # expires in 5 minutes (TTL)
INCR page:home:views              # atomic counter
HSET user:42 name Ani city Pune   # hash
LPUSH jobs "send-email:17"        # list as queue
ZADD leaderboard 980 "ani" 1200 "ravi"
ZREVRANGE leaderboard 0 9 WITHSCORES   # top 10
SET lock:order:17 "worker-1" NX EX 10   # distributed lock (only if not exists)
PUBLISH chat:room1 "hello"        # pub/sub
""", "Common Redis commands", "bash"),
  h("Persistence"),
  table(["Mode", "How", "Trade-off"], [
    ["RDB snapshots", "Save full dataset to disk every N minutes", "Compact, fast restart; can lose last few minutes"],
    ["AOF (Append Only File)", "Log every write command; replay on restart", "Minimal data loss (fsync every second); bigger file"],
    ["RDB + AOF", "Both", "Common production choice"],
  ]),
  h("High availability & scaling"),
  concepts(
    ("Replication", "Primary + replicas (async). Replicas serve reads."),
    ("Sentinel", "Monitors primary, does automatic failover to a replica."),
    ("Redis Cluster", "Shards data across nodes using <b>16384 hash slots</b>; each primary owns some slots and has replicas."),
    ("Eviction", "When memory is full: <code>allkeys-lru</code>, <code>volatile-lru</code>, <code>allkeys-lfu</code>, <code>noeviction</code>…"),
  ),
  h("Cache-aside with Redis in Node.js (demo idea)"),
  code("""
// docker run -p 6379:6379 redis      |   npm i redis
const client = createClient(); await client.connect();

app.get('/products/:id', async (req, res) => {
  const key = `product:${req.params.id}`;
  const cached = await client.get(key);
  if (cached) return res.json(JSON.parse(cached));          // cache HIT (~1 ms)

  const product = await db.products.findById(req.params.id); // cache MISS (~50 ms)
  await client.set(key, JSON.stringify(product), { EX: 600 }); // TTL 10 min
  res.json(product);
});
""", "Redis + Node.js + Docker", "javascript"),
  tip("Redis Pub/Sub is fire-and-forget (at-most-once): offline subscribers miss messages. Use Redis Streams or Kafka if you need durability. This matters in the WhatsApp design (L30)."),
  ],
  ["Redis = in-memory, single-threaded (atomic commands), sub-ms latency.",
   "Know the structures: String, Hash, List, Set, Sorted Set (leaderboards), Streams, Geo.",
   "Uses: cache, sessions, rate limiting (INCR + EX), locks (SET NX EX), pub/sub, counters.",
   "Persistence: RDB snapshots vs AOF log. HA: replicas + Sentinel; scale: Cluster (16384 slots)."]),

L("l24", "L24", "sjmOYlQnAqY", "CAP Theorem & PACELC",
  "In a distributed system, when a <b>network partition</b> happens you must choose between <b>Consistency</b> (everyone sees the latest data, or gets an error) and <b>Availability</b> (everyone gets a response, maybe stale). <b>PACELC</b> adds: even without a partition, you trade <b>Latency</b> vs <b>Consistency</b>.",
  [
  h("The three letters"),
  concepts(
    ("C: Consistency", "Every read returns the most recent write (or an error). All nodes show the same data at the same time. (Linearizability, not the C in ACID.)"),
    ("A: Availability", "Every request to a non-failed node gets a (non-error) response, even if it's not the latest data."),
    ("P: Partition tolerance", "The system keeps working even if messages between nodes are lost/delayed (network split)."),
  ),
  h("Why only 2 of 3? Because P is not optional"),
  p("Networks <i>will</i> fail in a distributed system, so P is a must. The real choice is what to do <b>during</b> a partition: CP or AP."),
  flow(940, 230, {
    "u1": (80, 60, "User in India", "client"),
    "u2": (80, 180, "User in US", "client"),
    "n1": (420, 60, "Node A\nbalance = ₹500", "db"),
    "n2": (420, 180, "Node B\nbalance = ₹1000 (old)", "db"),
    "cp": (760, 60, "CP: Node B refuses (error)\nuntil it can sync → correct but unavailable", "note"),
    "ap": (760, 180, "AP: Node B answers ₹1000\n→ available but stale", "note"),
  }, [("u1","n1","withdraw ₹500"), ("u2","n2","read balance"), ("n1","n2","✗ partition: sync fails","bad both")],
     "During a partition, Node B must either refuse (C) or answer with possibly old data (A)"),
  table(["", "CP systems", "AP systems"], [
    ["During partition", "Reject/timeout some requests to stay correct", "Always respond, may return stale data; reconcile later"],
    ["Examples", "Banking ledgers, inventory/booking, ZooKeeper, etcd, HBase, MongoDB (default)", "Social feeds, likes, DNS, shopping cart, Cassandra, DynamoDB (default), CouchDB"],
    ["Choose when", "Wrong data is worse than no data", "Downtime is worse than slightly old data"],
  ]),
  h("PACELC"),
  p("<b>If Partition</b> → choose <b>A</b> or <b>C</b>; <b>Else</b> (normal operation) → choose <b>L</b>atency or <b>C</b>onsistency. Even when the network is fine, waiting for all replicas to confirm a write (consistent) is slower than replying after one (fast but maybe stale)."),
  table(["System", "PACELC", "Meaning"], [
    ["Cassandra, DynamoDB", "PA / EL", "Available in partitions, low latency normally (tunable)"],
    ["HBase, BigTable, ZooKeeper", "PC / EC", "Always consistent, pays in availability and latency"],
    ["MongoDB", "PA / EC (roughly; depends on read/write concern)", "Configurable"],
  ]),
  h("Consistency models (spectrum)"),
  table(["Model", "Guarantee"], [
    ["Strong (linearizable)", "Reads always see latest write"],
    ["Read-your-writes", "You always see your own updates (others may lag)"],
    ["Monotonic reads", "You never see data go “back in time”"],
    ["Causal", "Cause-before-effect order is preserved (reply after the comment)"],
    ["Eventual", "If writes stop, all replicas converge eventually"],
  ]),
  tip("Quorum trick (Cassandra/Dynamo): with N replicas, write to W and read from R. If <b>R + W &gt; N</b> (e.g. N=3, W=2, R=2) reads overlap the latest write → strong-ish consistency. Lower R/W → faster but eventual."),
  ],
  ["CAP: during a network partition choose Consistency or Availability (P is mandatory).",
   "CP = correct or error (banking, bookings). AP = always answers, maybe stale (feeds, likes).",
   "PACELC: Else (no partition) → Latency vs Consistency.",
   "Quorum: R + W > N gives consistent reads."]),
]

from dg import *

ASYNC = [

L("l14", "L14", "BvhI8Syjtds", "Sync vs Async Communication",
  "<b>Synchronous</b>: caller waits for the answer before moving on. <b>Asynchronous</b>: caller hands off the work (often to a queue) and continues; the work finishes later. Modern systems don't make users wait for slow side-tasks.",
  [
  h("Synchronous"),
  seq(["User", "Order svc", "Payment svc", "Email svc"], [
    (0, 1, "place order"),
    (1, 2, "charge ₹999 (wait…)"), (2, 1, "ok", "dash"),
    (1, 3, "send email (wait…)"), (3, 1, "ok (2 s later)", "dash"),
    (1, 0, "order placed — after 3 s", "bad"),
  ], 760, "Sync: total time = sum of all calls; if Email svc is down, the order fails"),
  h("Asynchronous"),
  seq(["User", "Order svc", "Queue", "Email worker"], [
    (0, 1, "place order"),
    (1, 2, "publish OrderPlaced"),
    (1, 0, "order placed — 200 ms", "ok"),
    (2, 3, "deliver message (later)", "dash"),
    (3, 3, "send email, retry if fails"),
  ], 760, "Async: user gets a fast response; slow work happens in the background"),
  table(["", "Synchronous", "Asynchronous"], [
    ["Caller", "Waits (blocked) for response", "Continues immediately"],
    ["Coupling", "Tight: both must be up at the same time", "Loose: consumer can be down; queue holds work"],
    ["Latency for user", "Sum of all downstream calls", "Only the essential part"],
    ["Failure", "One slow service slows/breaks the chain (cascading failure)", "Retries in background; failures isolated"],
    ["Consistency", "Immediate result", "Eventual (done “soon”)"],
    ["Complexity", "Simple to reason and debug", "Needs queues, retries, idempotency, monitoring"],
    ["Examples", "Login, payment authorization, reading a profile", "Emails, notifications, video encoding, reports, analytics"],
  ]),
  h("How to decide"),
  ul("Does the user <b>need the result right now</b> to continue? → sync (check balance, login, fetch page).",
     "Can it happen a few seconds later? → async (email, thumbnail, recommendation update).",
     "Is it slow or unreliable (3rd-party APIs)? → async with retries.",
     "Many systems mix both: sync for the critical step, async for the rest."),
  analogy("Sync = phone call (both must be available, you wait on the line). Async = WhatsApp message (you send and continue; they reply when free)."),
  ],
  ["Sync = wait for response; simple but slow and tightly coupled.",
   "Async = hand off via queue/events; fast response, loose coupling, eventual consistency.",
   "Use sync when the user needs the answer now; async for side effects.",
   "Async needs retries + idempotent consumers."]),

L("l15", "L15", "dAKTmcD05hs", "Message Queues",
  "A <b>message queue</b> is a buffer between services: <b>producers</b> put messages in, <b>consumers</b> take them out and process them at their own pace. It decouples services, smooths traffic spikes and enables retries.",
  [
  flow(860, 230, {
    "p1": (90, 60, "Producer\n(Order svc)", "client"), "p2": (90, 170, "Producer\n(Checkout)", "client"),
    "q": (420, 115, "Queue  [m5][m4][m3][m2][m1]", "q", 270, 56),
    "c1": (760, 50, "Consumer 1", "svc"), "c2": (760, 115, "Consumer 2", "svc"), "c3": (760, 180, "Consumer 3", "svc"),
  }, [("p1","q","enqueue"), ("p2","q"), ("q","c1","dequeue"), ("q","c2"), ("q","c3")],
     "Producers and consumers never talk directly; scale consumers to drain the queue faster"),
  h("Key terms"),
  concepts(
    ("Producer", "Service that creates and sends messages."),
    ("Consumer / worker", "Service that receives and processes messages."),
    ("Broker", "The queue server (RabbitMQ, Amazon SQS, Kafka, Redis streams)."),
    ("Acknowledgement (ACK)", "Consumer tells the broker “done”; only then is the message deleted. If the consumer crashes before ACK, the message is redelivered."),
    ("Dead Letter Queue (DLQ)", "Messages that fail N times are moved here for inspection, so one bad message doesn't block the queue forever."),
    ("Visibility timeout", "(SQS) While a consumer processes a message it's hidden from others; if not ACKed in time, it reappears."),
  ),
  h("Why use a queue?"),
  concepts(
    ("Decoupling", "Producer doesn't need to know who consumes or whether they're up."),
    ("Load leveling", "Black Friday spike of 50k orders/sec → queue absorbs it; workers process at a steady 5k/sec."),
    ("Reliability", "Messages persisted; consumer crash ≠ lost work; retries + DLQ."),
    ("Scalability", "Add more consumers (competing consumers pattern) to increase throughput."),
    ("Async", "Fast user response; slow work done later."),
  ),
  h("Delivery guarantees"),
  table(["Guarantee", "Meaning", "Risk"], [
    ["At-most-once", "Delivered 0 or 1 times (ACK before processing)", "Can lose messages"],
    ["At-least-once", "Delivered 1+ times (ACK after processing)", "Duplicates → consumers must be <b>idempotent</b>"],
    ["Exactly-once", "Delivered exactly 1 time", "Very hard; approximated with idempotency + transactions (Kafka EOS)"],
  ]),
  tip("Idempotent consumer: store processed message IDs (or use a unique constraint) so processing the same message twice has no extra effect. E.g. don't send the same email twice, don't charge twice."),
  h("Point-to-point vs Pub/Sub"),
  table(["", "Point-to-point (queue)", "Publish/Subscribe (topic)"], [
    ["Who gets a message", "Exactly <b>one</b> consumer", "<b>Every</b> subscriber gets a copy"],
    ["Use", "Distribute work (jobs, tasks)", "Broadcast events (OrderPlaced → email, inventory, analytics)"],
  ]),
  ],
  ["Queue = buffer between producer and consumer → decoupling, load leveling, retries.",
   "ACK after processing; failed messages go to a DLQ.",
   "At-least-once is the common guarantee → make consumers idempotent.",
   "Queue = one consumer per message; Pub/Sub = every subscriber gets a copy."]),

L("l16", "L16", "oQ3qavUDz5o", "Webhooks",
  "A <b>webhook</b> is a “reverse API”: instead of you asking a service again and again “is it done yet?” (polling), the service <b>calls your URL</b> (HTTP POST) when an event happens.",
  [
  h("Polling vs webhook"),
  seq(["Your server", "Razorpay / Stripe"], [
    (0, 1, "payment status?"), (1, 0, "pending", "dash"),
    (0, 1, "payment status?"), (1, 0, "pending", "dash"),
    (0, 1, "payment status?"), (1, 0, "success", "dash"),
    ("note", (0, 1), "Polling: wasted requests + delay"),
  ], 560, "Polling: client keeps asking"),
  seq(["Your server", "Razorpay / Stripe"], [
    (0, 1, "register webhook URL once\nhttps://myapp.com/webhooks/payment"),
    ("note", 1, "… payment completes …"),
    (1, 0, "POST /webhooks/payment\n{event:'payment.captured', id:'pay_1'}", "acc"),
    (0, 1, "200 OK (quickly)", "ok"),
  ], 560, "Webhook: provider pushes the event when it happens"),
  h("Common uses"),
  ul("Payment gateways: payment succeeded/failed/refunded.",
     "GitHub: push / PR events → trigger CI/CD.",
     "Shopify, Slack, Twilio (SMS delivered), Zoom (meeting ended)."),
  h("Building a good webhook receiver"),
  concepts(
    ("Verify signature", "Provider signs the payload with a shared secret (HMAC-SHA256) in a header like <code>X-Signature</code>. Recompute and compare; reject if it doesn't match (anyone can POST to a public URL)."),
    ("Respond fast", "Return 200 within a few seconds; put the event on a <b>queue</b> and process it async. Otherwise the provider times out and retries."),
    ("Idempotency", "Providers retry on failure → the same event can arrive twice. Store the event ID and skip duplicates."),
    ("Retries", "Providers retry with exponential backoff (e.g. 1 m, 5 m, 30 m … up to days)."),
    ("Ordering", "Events may arrive out of order; use timestamps/status checks rather than assuming order."),
    ("HTTPS + replay protection", "Check timestamp header to reject old replayed requests."),
  ),
  flow(860, 170, {
    "pr": (100, 85, "Provider\n(Stripe)", "ext"),
    "wh": (330, 85, "Webhook endpoint\nverify HMAC → 200", "svc"),
    "q": (570, 85, "Queue", "q"),
    "w": (770, 85, "Worker\n(idempotent)", "svc"),
  }, [("pr","wh","POST event","acc"), ("wh","q","enqueue"), ("q","w","process")],
     "Production-ready webhook receiver"),
  table(["", "Polling", "Webhook", "WebSocket"], [
    ["Direction", "Client asks repeatedly", "Server → server HTTP POST on event", "Persistent two-way connection"],
    ["Efficiency", "Wasteful", "Efficient", "Efficient"],
    ["Typical use", "Simple status checks", "Server-to-server event notifications", "Real-time UI (chat, live data)"],
  ]),
  ],
  ["Webhook = provider calls your URL when an event happens (push, not poll).",
   "Verify HMAC signature, respond 200 quickly, process via queue.",
   "Expect retries and duplicates → idempotent handling by event ID.",
   "Webhooks are server-to-server; WebSockets are for live client connections."]),

L("l17", "L17", "gBoNg2lxRgo", "Event-Driven Architecture (EDA)",
  "In <b>event-driven architecture</b>, services announce <b>events</b> (“OrderPlaced”) to a broker, and any interested service reacts. The producer doesn't know or care who listens.",
  [
  h("Request-driven vs event-driven"),
  flow(1000, 260, {
    "o1": (90, 130, "Order svc", "svc"),
    "a1": (330, 40, "Payment", "svc"), "b1": (330, 100, "Inventory", "svc"), "c1": (330, 160, "Email", "svc"), "d1": (330, 220, "Analytics", "svc"),
    "o2": (455, 130, "Order svc", "svc"),
    "bus": (710, 130, "Event broker\n(Kafka / RabbitMQ)", "q"),
    "a2": (925, 40, "Payment", "svc", 100), "b2": (925, 100, "Inventory", "svc", 100), "c2": (925, 160, "Email", "svc", 100), "d2": (925, 220, "Analytics", "svc", 100),
  }, [("o1","a1","call"), ("o1","b1"), ("o1","c1"), ("o1","d1"),
      ("o2","bus","OrderPlaced","acc"), ("bus","a2"), ("bus","b2"), ("bus","c2"), ("bus","d2")],
     "Left: Order svc must call (and know) everyone. Right: it emits one event; adding a new listener needs no change in Order svc."),
  h("Key ideas"),
  concepts(
    ("Event", "A fact that <b>already happened</b>, named in past tense: <code>OrderPlaced</code>, <code>PaymentFailed</code>, <code>UserSignedUp</code>. Immutable."),
    ("Event producer", "Emits events; doesn't wait for anyone."),
    ("Event consumer", "Subscribes and reacts."),
    ("Event broker", "Routes/stores events (Kafka, RabbitMQ, AWS SNS+SQS, EventBridge)."),
    ("Command vs Event", "Command = “do this” (<code>SendEmail</code>), directed at one service. Event = “this happened”, anyone can react."),
  ),
  h("Patterns"),
  concepts(
    ("Event notification", "Small event (just IDs); consumers call back for details."),
    ("Event-carried state transfer", "Event contains all needed data, so consumers don't call back."),
    ("Event sourcing", "Store the <b>list of events</b> as the source of truth; current state = replay of events (bank ledger)."),
    ("CQRS", "Separate write model (commands) from read model (queries), often fed by events."),
    ("Saga", "A business transaction across services as a chain of events with <b>compensating actions</b> on failure (PaymentFailed → ReleaseInventory → CancelOrder)."),
  ),
  seq(["Order", "Payment", "Inventory", "Shipping"], [
    (0, 1, "OrderPlaced"),
    (1, 2, "PaymentCompleted", "ok"),
    (2, 3, "StockReserved", "ok"),
    ("note", (2, 3), "if stock reserve fails…"),
    (2, 1, "StockFailed → refund", "bad"),
    (1, 0, "PaymentRefunded → cancel order", "bad"),
  ], 760, "Choreography saga: services react to each other's events; failures trigger compensations"),
  h("Pros and cons"),
  table(["Pros", "Cons"], [
    ["Loose coupling: add consumers without touching producers", "Harder to debug: the flow is spread across services"],
    ["Scalability and resilience (consumers can be down temporarily)", "Eventual consistency"],
    ["Real-time reactions, audit trail of events", "Duplicate / out-of-order events → idempotency, ordering keys"],
    ["Easy fan-out to many systems", "Event schema versioning needed"],
  ]),
  ],
  ["Events = past-tense facts; producers emit, consumers react, broker in between.",
   "Producer doesn't know consumers → loose coupling, easy to add features.",
   "Know: event sourcing, CQRS, Saga (compensating actions).",
   "Cost: eventual consistency, harder debugging, idempotency needed."]),

L("l18", "L18", "FGU3oFIeG0Q", "RabbitMQ Crash Course",
  "<b>RabbitMQ</b> is a traditional message broker (AMQP). Producers send messages to an <b>exchange</b>; the exchange routes them into <b>queues</b> using <b>bindings</b>; consumers read from queues and <b>ACK</b>. Messages are deleted after they're consumed.",
  [
  flow(900, 260, {
    "p": (80, 130, "Producer", "client"),
    "x": (300, 130, "Exchange\n(type: direct / topic\n/ fanout / headers)", "hot"),
    "q1": (560, 50, "queue: email", "q"), "q2": (560, 130, "queue: sms", "q"), "q3": (560, 210, "queue: audit", "q"),
    "c1": (800, 50, "Email worker", "svc"), "c2": (800, 130, "SMS worker", "svc"), "c3": (800, 210, "Audit worker", "svc"),
  }, [("p","x","routing key"), ("x","q1","binding"), ("x","q2","binding"), ("x","q3","binding"), ("q1","c1"), ("q2","c2"), ("q3","c3")],
     "Producer → Exchange → (bindings) → Queues → Consumers"),
  h("Building blocks"),
  concepts(
    ("Producer", "Publishes a message with a <b>routing key</b> to an exchange (never directly to a queue)."),
    ("Exchange", "Router. Decides which queue(s) get the message."),
    ("Queue", "Stores messages until consumed (FIFO)."),
    ("Binding", "Rule linking an exchange to a queue (with a binding key/pattern)."),
    ("Consumer", "Reads from a queue, processes, sends ACK (or NACK → requeue / DLQ)."),
    ("Channel / connection", "One TCP connection, many lightweight channels inside it."),
  ),
  h("Exchange types"),
  table(["Type", "Routing rule", "Example"], [
    ["Direct", "routing key == binding key exactly", "key <code>email</code> → email queue only"],
    ["Topic", "Pattern match with wildcards: <code>*</code> = one word, <code>#</code> = zero or more words", "<code>order.*.india</code>, <code>logs.#</code>"],
    ["Fanout", "Broadcast to all bound queues, ignores key", "Notify every service of a new user"],
    ["Headers", "Match on message header values instead of key", "<code>format=pdf AND type=report</code>"],
  ]),
  h("Reliability features"),
  concepts(
    ("Durable queues + persistent messages", "Survive broker restart (written to disk)."),
    ("Manual ACK", "Message removed only after successful processing; unacked messages are redelivered if consumer dies."),
    ("Prefetch (QoS)", "<code>prefetch=10</code>: give each consumer at most 10 unacked messages → fair load distribution."),
    ("DLX (dead-letter exchange)", "Rejected / expired / max-retry messages go to a dead-letter queue."),
    ("TTL", "Messages or queues can expire."),
    ("Priority queues", "Higher-priority messages consumed first."),
  ),
  code("""
// producer.js  (npm i amqplib)
const ch = await (await amqp.connect('amqp://localhost')).createChannel();
await ch.assertExchange('notifications', 'direct', { durable: true });
ch.publish('notifications', 'email', Buffer.from(JSON.stringify({ to: 'a@b.com' })), { persistent: true });

// consumer.js
await ch.assertQueue('email_q', { durable: true });
await ch.bindQueue('email_q', 'notifications', 'email');
ch.prefetch(10);
ch.consume('email_q', async (msg) => {
  try { await sendEmail(JSON.parse(msg.content)); ch.ack(msg); }
  catch (e) { ch.nack(msg, false, false); }   // -> dead-letter queue
});
""", "RabbitMQ with Node.js (amqplib)", "javascript"),
  tip("RabbitMQ is a “smart broker, dumb consumer”: the broker tracks delivery and routing. Great for task queues and complex routing. For huge event streams with replay, use Kafka (next lecture)."),
  ],
  ["Flow: Producer → Exchange → Binding → Queue → Consumer (ACK).",
   "Exchanges: direct (exact key), topic (wildcards * #), fanout (broadcast), headers.",
   "Durable queues + persistent messages + manual ACK + DLX = reliability.",
   "Messages are deleted after ACK (no replay) — unlike Kafka."]),

L("l19", "L19", "jTcruxgH75E", "Kafka Masterclass",
  "<b>Kafka</b> is a distributed, append-only <b>log</b>. Producers append events to <b>topics</b> split into <b>partitions</b>; consumers read at their own <b>offset</b>. Messages are <b>kept</b> (retention), so many consumer groups can read and even <b>replay</b> them. Built for millions of events per second.",
  [
  h("Architecture"),
  flow(920, 330, {
    "p1": (80, 90, "Producer A", "client"), "p2": (80, 230, "Producer B", "client"),
    "b1": (340, 60, "Broker 1\nP0 (leader)  P1 (replica)", "svc", 220),
    "b2": (340, 160, "Broker 2\nP1 (leader)  P2 (replica)", "svc", 220),
    "b3": (340, 260, "Broker 3\nP2 (leader)  P0 (replica)", "svc", 220),
    "g1": (650, 80, "Consumer group: billing\nC1 ← P0,P1   C2 ← P2", "q", 250, 60),
    "g2": (650, 240, "Consumer group: analytics\nC1 ← P0,P1,P2", "q", 250, 60),
    "zk": (860, 160, "KRaft /\nZooKeeper\n(metadata)", "ext", 100),
  }, [("p1","b1"), ("p1","b2"), ("p2","b3"), ("b1","g1"), ("b2","g1"), ("b3","g2"), ("b2","g2")],
     "Topic 'orders' with 3 partitions spread over 3 brokers; two independent consumer groups read the same data"),
  h("Core concepts"),
  concepts(
    ("Topic", "Named stream of events, e.g. <code>orders</code>, <code>payments</code>."),
    ("Partition", "A topic is split into partitions = ordered, append-only log files. Partitions are the unit of <b>parallelism</b> and <b>scaling</b>."),
    ("Offset", "Position of a message inside a partition (0, 1, 2…). Each consumer group remembers its own offset."),
    ("Broker", "A Kafka server. A cluster has many brokers; partitions are spread over them."),
    ("Replication", "Each partition has 1 <b>leader</b> and N <b>followers</b> on other brokers (replication factor 3). ISR = in-sync replicas. Leader dies → a follower becomes leader."),
    ("Message key", "Producer can send a key (e.g. <code>userId</code>). <code>hash(key) % partitions</code> → same key always goes to the same partition → <b>ordering per key</b>."),
    ("Consumer group", "Consumers sharing a group ID split partitions among themselves: each partition is read by exactly <b>one</b> consumer in the group. Different groups each get <b>all</b> messages."),
    ("Rebalance", "When a consumer joins/leaves, partitions are reassigned."),
    ("Retention", "Messages kept for a time (e.g. 7 days) or size, even after being read → replay possible. Log compaction keeps only the latest value per key."),
    ("ZooKeeper / KRaft", "Cluster metadata and leader election. New Kafka versions use built-in KRaft instead of ZooKeeper."),
  ),
  flow(860, 170, {
    "p0": (260, 40, "P0 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |  → new writes", "q", 420, 40),
    "p1": (260, 100, "P1 | 0 | 1 | 2 | 3 |  → new writes", "q", 420, 40),
    "ca": (660, 40, "billing group\noffset = 4", "svc"),
    "cb": (660, 120, "analytics group\noffset = 1 (behind)", "svc"),
  }, [("ca","p0","reads","dash"), ("cb","p1","reads","dash")],
     "Each group tracks its own offset; slow consumers don't block fast ones"),
  h("Important rules"),
  ul("Ordering is guaranteed only <b>within a partition</b>, not across the whole topic.",
     "Max useful consumers in one group = number of partitions (extra consumers sit idle).",
     "Producer <code>acks=all</code> + <code>min.insync.replicas=2</code> → no data loss if a broker dies.",
     "Idempotent producer + transactions → exactly-once semantics within Kafka.",
     "Consumers commit offsets after processing (at-least-once) → make processing idempotent."),
  h("Why is Kafka so fast?"),
  ul("Sequential disk writes (append-only log) are almost as fast as memory.",
     "OS page cache + zero-copy (sendfile) from disk to network.",
     "Batching and compression of messages.",
     "Horizontal scaling via partitions across many brokers."),
  h("Kafka vs RabbitMQ"),
  table(["", "RabbitMQ", "Kafka"], [
    ["Model", "Message queue (smart broker pushes)", "Distributed log (consumers pull)"],
    ["After consumption", "Message deleted", "Message kept until retention ends"],
    ["Replay", "No", "Yes (reset offset)"],
    ["Throughput", "Tens of thousands/sec", "Millions/sec"],
    ["Ordering", "Per queue", "Per partition (per key)"],
    ["Routing", "Rich (exchanges, patterns)", "Simple (topic + key)"],
    ["Best for", "Task queues, complex routing, RPC-style jobs", "Event streaming, logs, analytics, event sourcing, CDC"],
  ]),
  code("""
// npm i kafkajs
const kafka = new Kafka({ clientId: 'app', brokers: ['localhost:9092'] });

const producer = kafka.producer();
await producer.connect();
await producer.send({ topic: 'orders', messages: [{ key: 'user-42', value: JSON.stringify(order) }] });

const consumer = kafka.consumer({ groupId: 'billing' });
await consumer.connect();
await consumer.subscribe({ topic: 'orders', fromBeginning: true });
await consumer.run({ eachMessage: async ({ partition, message }) => {
  console.log(partition, message.offset, message.value.toString());
}});
""", "Kafka with Node.js (kafkajs), as in the demo", "javascript"),
  ],
  ["Topic → partitions (ordered logs) → offsets; brokers hold partitions with leader + replicas.",
   "Same key → same partition → ordering per key.",
   "Consumer group: one consumer per partition; different groups all get every message.",
   "Messages are retained → replay; RabbitMQ deletes after ACK.",
   "Fast because: sequential append, page cache, zero-copy, batching, partitions."]),
]

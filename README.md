# CommercePulse

**A Python-first, Production-style real-time e-commerce event platform built on Apache Kafka.**

CommercePulse follows the complete commerce data journey—from customer activity
and checkout to orders, payments, inventory, shipping, and analytics. The goal is
to build a system that demonstrates Kafka fundamentals, production tradeoffs,
failure handling, observability, and delivery automation with measurable evidence.

> **Current status:** Phase 1 — Kafka foundation  
> **Working branch:** `real-time-ingestion-phase-1`

## The problem

An e-commerce platform produces two broad categories of data:

- **Behavioral events:** product views, searches, cart changes, and checkout attempts.
- **Transactional events:** orders, payments, inventory reservations, cancellations,
  shipments, deliveries, and refunds.

These events arrive continuously, at different rates, and from different systems.
They must be transported, validated, processed, stored, monitored, and replayed
without silently losing acknowledged business data.

CommercePulse will reproduce that problem locally and then harden the solution
using production engineering practices.

## Project boundary

CommercePulse is a **real-time data platform**, not a complete online store.
FastAPI endpoints and simulators exist to create realistic business events. A
customer-facing website, recommendation system, and real payment provider are not
required to prove the ingestion platform.

The platform covers this lifecycle:

```text
Browse -> Cart -> Checkout -> Order -> Payment -> Inventory -> Shipping -> Analytics
```

## Planned architecture

```mermaid
flowchart LR
    Simulator["Python shopper simulator"] --> Kafka["Apache Kafka"]
    API["FastAPI commerce API"] --> Postgres["PostgreSQL"]
    Postgres --> Outbox["Transactional outbox"]
    Outbox --> Debezium["Debezium CDC"]
    Debezium --> Connect["Kafka Connect"]
    Connect --> Kafka

    Kafka --> Processor["Python stream processor"]
    Processor --> Retry["Retry topics"]
    Processor --> DLQ["Dead-letter topic"]
    Processor --> Canonical["Canonical topics"]

    Canonical --> Sink["Python ClickHouse sink"]
    Sink --> ClickHouse["ClickHouse"]
    ClickHouse --> Grafana["Grafana dashboards"]

    Historical["UCI historical data"] --> Replayer["Python historical replayer"]
    Replayer --> Kafka
```

## Planned open-source stack

| Area | Technology | Responsibility |
|---|---|---|
| Application code | Python | APIs, producers, processors, sink, replay, and tooling |
| API and validation | FastAPI and Pydantic | Transaction entry points and typed event contracts |
| Event platform | Apache Kafka in KRaft mode | Durable event transport and replay |
| Kafka client | `confluent-kafka` | Python producer, consumer, admin, and transactions |
| Transactional source | PostgreSQL | Orders, payments, and outbox records |
| Change data capture | Debezium and Kafka Connect | Publish committed database changes to Kafka |
| Analytical target | ClickHouse | Large-scale event and commerce analytics |
| Schema governance | Avro and Apicurio Registry | Versioned, compatible event contracts |
| Local environment | Docker Compose | Reproducible developer infrastructure |
| Observability | Prometheus, Grafana, OpenTelemetry | Metrics, dashboards, alerts, and traces |
| Delivery | GitHub Actions and GHCR | Quality gates and container publishing |
| Production profile | Kubernetes, Helm, Terraform | Deployment and infrastructure automation |

Technologies are introduced only when the previous milestone works. The repository
will not contain tools merely to make the architecture diagram look larger.

## Local Kafka foundation

The Phase 1 environment runs one Apache Kafka process with both the broker and
controller KRaft roles. This is suitable for learning and local integration, but
it is not fault tolerant and is not the Phase 2 production topology.

Start Kafka and create the topic:

```bash
docker compose up -d
```

Publish simulated journeys:

```bash
uv run commercepulse-produce --count 1000
```

Inspect the topic metadata:

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server kafka:19092 \
  --describe \
  --topic commercepulse.events.v1
```

| Topic setting | Phase 1 value | Reason |
|---|---:|---|
| Topic | `commercepulse.events.v1` | One ordered stream for current behavioral events |
| Partitions | 6 | Allows parallel consumption while remaining lightweight locally |
| Message key | `session_id` | Keeps one shopper journey in one ordered partition |
| Replication factor | 1 | Required by the single local broker; no fault tolerance |
| Retention | 7 days | Supports local replay without unbounded disk growth |
| Auto-creation | Disabled | Prevents misspelled topics with accidental defaults |

The Python producer uses asynchronous batching, LZ4 compression, acknowledgements
from all in-sync replicas, and idempotent production. It handles local queue
backpressure and treats asynchronous delivery failures or an incomplete flush as
command failures.

## Data strategy

### Synthetic live events

A Python simulator will generate the complete event lifecycle and controlled edge
cases that public datasets normally do not contain. It will support deterministic
seeds, configurable rates, bursts, duplicates, late events, invalid payloads, hot
keys, payment failures, and inventory rejection.

The simulator will stream events incrementally. It will not construct millions of
records in memory or write a giant intermediate CSV before publishing.

### PostgreSQL CDC events

The commerce API will write business state and an outbox event within the same
PostgreSQL transaction. Debezium will read committed changes from PostgreSQL's
write-ahead log and publish them through Kafka Connect.

This path demonstrates the dual-write problem, transactional outbox, logical
replication, CDC recovery, connector offsets, and WAL-retention risks.

### Historical replay

Phase 2 will add the CC BY 4.0 licensed UCI Online Retail II dataset. A Python
replayer will convert historical invoices into the CommercePulse event format and
support original-time, shifted-time, accelerated, and unlimited-speed replay.

The raw third-party dataset will not be committed to Git.

## Scale contract

| Profile | Event target | Purpose |
|---|---:|---|
| Development | 100,000 | Fast local feedback and debugging |
| Standard | 10,000,000 | Required end-to-end correctness run |
| Benchmark | 50,000,000 | Performance and bottleneck report |
| Stretch | 100,000,000 | Capacity and recovery experiment |

These are workload targets, not unverified throughput claims. Every published
benchmark must state:

- Hardware and container resource limits.
- Average and p95 serialized event size.
- Topic partitions, replication, retention, batching, and compression settings.
- Produced, acknowledged, processed, retried, rejected, DLQ, and target-row counts.
- Records/second and bytes/second.
- p50, p95, and p99 end-to-end latency.
- Consumer lag and backlog-recovery time.
- Kafka and ClickHouse disk usage.
- CPU, memory, errors, and known limitations.

Kafka transports **records**, while ClickHouse stores **rows**. Reports will state
both counts explicitly rather than treating them as the same measurement.

## Two-phase implementation plan

### Phase 1 — complete local pipeline

1. **Repository foundation**
   - Python tooling, package structure, tests, documentation, and local commands.
2. **Kafka fundamentals**
   - KRaft broker/controller, topics, partitions, keys, retention, and offsets.
3. **Million-scale event generator**
   - Normal, flash-sale, unreliable, invalid, and hot-key traffic profiles.
4. **Commerce API and transactional outbox**
   - FastAPI, PostgreSQL migrations, orders, payments, and idempotency keys.
5. **CDC ingestion**
   - PostgreSQL logical replication, Debezium, Kafka Connect, and recovery.
6. **Python stream processing**
   - Validation, enrichment, deduplication, consumer groups, offsets, and DLQ.
7. **ClickHouse loading**
   - Batching, idempotent target behavior, offset safety, and analytical tables.
8. **Phase 1 quality gate**
   - End-to-end tests, metrics, dashboards, replay, and failure demonstrations.

Phase 1 is complete only when a clean local environment can process the standard
10-million-event workload without silent acknowledged-event loss and with
documented duplicate behavior.

### Phase 2 — production hardening

1. Three KRaft controllers and three Kafka brokers.
2. Replication factor 3, minimum ISR 2, quotas, and broker-failure testing.
3. Avro schemas, Apicurio Registry, and compatibility checks in CI.
4. Kafka transactions for consume-transform-produce processing.
5. Delayed retries, DLQ ownership, and replay tooling.
6. UCI historical-data ingestion and concurrent live/backfill processing.
7. Complete metrics, traces, service-level objectives, and alerts.
8. TLS, SASL/SCRAM, Kafka ACLs, secret management, and network policies.
9. GitHub Actions, container publishing, Kubernetes, Helm, and Terraform.
10. Benchmarking, chaos testing, backups, target rebuilding, and recovery runbooks.

## Learning standard

Every major component and important configuration must answer:

1. **What is it?**
2. **What does it do?**
3. **How does CommercePulse use it?**
4. **Why is it required?**
5. **What can fail, and how does recovery work?**
6. **What alternatives and tradeoffs exist?**
7. **How would I explain the decision in an interview?**

Architecture documentation must describe running, tested behavior—not only the
intended design.

## Delivery guarantees

The project will describe guarantees at each system boundary:

- Idempotent Kafka production protects against certain producer retry duplicates.
- Kafka-to-Kafka processing will use transactions in Phase 2.
- PostgreSQL-to-Kafka consistency will use a transactional outbox and CDC.
- Kafka-to-ClickHouse will be at-least-once with idempotent target behavior.
- “Exactly once” will never be claimed across an external database without proof.

## Principal edge cases

- Producer retry after an uncertain acknowledgement.
- Duplicate API requests and duplicate business events.
- Out-of-order and late events.
- Poison messages and unsupported schema versions.
- Consumer crashes before or after an offset commit.
- More consumers than partitions.
- Hot customers or products overloading one partition.
- Kafka, Connect, PostgreSQL, or ClickHouse outages.
- PostgreSQL WAL growth while CDC is unavailable.
- Ambiguous or partial target writes.
- Retention expiring before consumer recovery.
- Replay after event schemas have evolved.
- Clock skew and accidental PII exposure.

## Success criteria

The finished repository must provide evidence through:

- A quick start that works from a clean clone.
- Automated unit, contract, integration, end-to-end, load, and chaos tests.
- Technical and e-commerce dashboards.
- A measured performance report.
- Failure-and-recovery demonstrations.
- Architecture decisions and operational runbooks.
- A documented limitations and tradeoffs section.

## Explicitly out of scope until the core is complete

- Customer-facing storefront or mobile application.
- Real payment-provider integration.
- Recommendation or fraud-detection machine learning.
- Real customer PII.
- PyFlink, MirrorMaker, service mesh, or multi-region Kafka.
- Paid managed-cloud infrastructure that creates an ongoing project cost.

These are possible extensions, not requirements for proving a production-style
Kafka ingestion platform.

## Development workflow

Implementation will use small branches or pull requests with:

- Focused code changes.
- Automated tests.
- Updated What/How/Why documentation.
- Architecture decision records for meaningful tradeoffs.
- Git checkpoints before and after risky work.

## License

CommercePulse's original source code is released under the [MIT License](LICENSE).
Third-party services and datasets retain their own licenses and attribution.

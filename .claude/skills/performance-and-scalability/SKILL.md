---
name: performance-and-scalability
description: Setting performance targets, measuring before optimising, profiling, query and caching optimisation, load testing and scalability patterns. Use when defining NFRs, investigating slowness, reviewing code for performance risks or planning for growth.
---

# Performance and scalability

## Targets first

Every performance NFR is a number with a percentile and a load. For example: "p95 API latency < 300 ms at 50 req/s", or "LCP < 2.5 s on 4G mid-range mobile". If there is no target, don't optimise; propose one instead.

## Measure, then optimise

1. Reproduce with realistic data volumes and a realistic load.
2. Measure with a profiler, `EXPLAIN (ANALYZE, BUFFERS)`, browser performance tools or Lighthouse, or APM traces.
3. Fix the **biggest** bottleneck first, then measure again. Record the before and after numbers.

## Common problems and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| Slow list endpoint | N+1 queries, missing index, no pagination | Eager-load or batch, add an index, paginate |
| Slow query | Sequential scan, bad join order, functions on indexed columns | Composite or partial index, rewrite the query, avoid `SELECT *` |
| High DB load | Repeated identical reads | Cache (in-process or Redis) with explicit invalidation and a TTL |
| Slow page load | Large JS bundle, unoptimised images, render-blocking resources | Code-split, lazy-load, compress and resize images, use a CDN |
| Timeouts under load | Sync I/O, unbounded work in the request | Move work to background jobs/queues, add timeouts, stream |
| Memory growth | Unbounded caches or collections, leaks | Bounded LRU caches, streaming, fix references |

## Scalability patterns (adopt only when needed)

Stateless app servers (scale horizontally), connection pooling, read replicas, a queue for async work, caching layers, a CDN for static assets, and partitioning or archiving large tables. Each one adds complexity, so justify it in an ADR.

## Load testing

Use k6, Artillery or Locust scripts in `tests/perf/`. Model realistic scenarios, ramp up gradually, and report p50/p95/p99, throughput and error rate against the targets. Never load-test production or third-party APIs without human approval.

## Review checklist

Queries inside loops? Lists without limits? Missing indexes for new filters? Large payloads? Sync calls to slow services in the request path? Caches without invalidation?

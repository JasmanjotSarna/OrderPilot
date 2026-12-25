# Phase 4 performance investigation

## What changed

The previous UI fetched all orders, lines, exports and customers after unrelated writes. The compatibility endpoint still exists. The current UI requests aggregate counts, a five-order dashboard, filtered pages and a single order on opening a review. It discards stale results and debounces typing. New tenant and pagination indexes cover catalogue and recent order access. An exact multi-line query batches product lookup and a review resolves selected IDs together. Fuzzy lookups remain per unresolved line. Imports process up to 250 products per flush and index terms in batches of 500.

Membership and business verification share a query. A write still takes a business row lock on PostgreSQL. The two quota windows use a single aggregate. SQLite uses immediate write transactions. The API defaults to 12 pool slots plus 8 overflow and a 15-second pool timeout. The admission semaphore defaults to 12. There is a separate worker pool. Worker inference happens outside a database transaction. Increasing pool sizes blindly would increase contention and total connections. No provider caps or authorization controls were relaxed in the application.

## What the measurements establish

The instrumented Windows fixture runs k6, PostgreSQL, a single Uvicorn process and a mock worker on one machine. Its provider returns 80 tokens after a nominal 100 ms delay. Up to eight mock calls can run concurrently. Its direct-upload mock stores a tiny PNG locally. The API verifies fixture memberships after substituting identity. Hosted auth latency, object transfer, internet conditions, TLS and real inference are excluded. The database retained earlier synthetic rows. Other local work including compilation, browser checks and tests shared the host. This is a development measurement with changing load and dataset size. The baseline and post-change results cannot isolate the causal effect of each code edit.

Before changing queries, EXPLAIN ANALYZE showed index-only scans on product_terms_pkey and receipt_time. The old order lookup used a tenant bitmap scan and sort. Product substring filtering scanned a tenant's rows then sorted. We retained those useful indexes. A generic B-tree does not make arbitrary contains queries constant time.

At 50 VUs the composite journey fell from 69.3 to 50.8 HTTP requests/s. P95 pool acquisition rose from 19.5 to 25.0 ms and query time from 20.0 to 37.4 ms. P95 transaction duration rose from 246.5 to 387.1 ms. The whole workflow slowed from 3.59 to 4.84 seconds. A dedicated single-business text probe had P95 SQL time of 221 ms and pool acquisition of 2.7 ms. Contention inside queries is material. Acquisition includes checkout, pre-ping and opening new connections. Transaction timing ends before commit or rollback finishes. Lock-query time includes execution. These are proxies for time waiting, not isolated lock waits.

The post-change 250 and 500 VU no-retry runs recorded 12 and 155 TCP refusals respectively. The same sizes in the new baseline had zero. These connection errors happened before an HTTP response, so a business authorization failure cannot explain them. Host CPU P95 reached 100% in both large post-change runs. Pool acquisition P95 stayed under 30 ms. No pool timeout was established as the cause. The Windows Uvicorn process uses the asyncio proactor loop and default backlog. Listener accept delays, socket queues and competition with k6 are plausible. We lack kernel tracing or an independent generator, so the exact TCP cause remains unresolved. The 500 VU retry run completed 500 journeys with 484 connection failures across attempts and a 59.82-second journey P95. Multiple attempts per user prevent inferring an exact first-attempt count from that variant.

## Reading the evidence

See [aggregate results](load/phase4-results.json) and [commands](load/README.md). Each profile array gives sample count, median, P95, P99 and maximum. Timings are milliseconds. HTTP trend stats use k6 percentiles. A failed journey does not contribute a completion time. Interpret the 500 VU latency together with the low completion rate. CPU sampling occurs every half second. Process CPU may exceed 100% across cores. RSS measures resident memory. Short runs have few samples. No long-term leak conclusion is justified.

The API used for the load tests started before the final import alias checks, first-sheet preview fix, draft evidence retention and term batch truncation guard. Those edits were regression-tested separately. Repeat the suite on a fixed final build and clean database before a release claim. A 50-user sustained test with think time differs materially from 50 synchronized submissions.

## Next experiments

Use a separate load generator on an authorized isolated network. Capture listener queue and socket counters while repeating the exact request mix. Compare identical cold and warm datasets. Profile large miss searches and business lock time. Test a bounded exact or prefix search before adding a database-specific text index. Separate validation from mutation only with a fresh membership check and version revalidation. Preserve idempotency and approval rules. Profile storage calls with simulated latency. Avoid treating a larger backlog, a higher pool limit or a retry as proof of increased capacity.

The post-change plan for the 50,000-row fixture used an index-only backward order_timeline scan for the 25 recent orders and product_terms_pkey for the exact lookup. The sample substring query visited all 50,000 tenant rows. The separate missing-SKU probe exceeded the search target with a 1,894 ms P95. Search across arbitrary fields needs a different strategy at this size. Analyze exact and prefix lookups separately from contains searches.


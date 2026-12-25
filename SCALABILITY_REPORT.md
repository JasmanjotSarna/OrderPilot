# OrderPilot AI local scalability report

23 December 2026 · Windows · k6 2.4.0 · PostgreSQL 17.12 · FastAPI · synthetic data

**The 100-user burst completed all 100 workflows. P95 time to enqueue was 18.24 seconds including order entry and upload.** A 500-user burst without client retries lost 290 workflows at connection establishment. Retrying the initial order request recovered the failures in a second run at the cost of high latency. These results do not establish hosted capacity or a production service level.

## Experiment

One machine ran k6, one Uvicorn API, one worker with eight concurrent AI slots, local disk and PostgreSQL. The fixture created 100 businesses, 100 products per business and 500 synthetic identities. Each virtual user ran one iteration against the loopback service. The first 100 users were spread across different tenants. At 500 users, five shared each business. The experiment included a separate 10-user warm-up.

Each iteration submitted a single-line exact SKU order, authorized an upload, put a 1-pixel PNG to a single-use local mock URL, finalized the attachment and enqueued an AI suggestion. The fixture substituted identities for Supabase Auth and a local object route for Supabase Storage. PostgreSQL transactions, policies, memberships, matching, image decoding, re-encoding, queue claims and worker completion were real. The mock model slept 100 ms and returned 80 synthetic tokens. Test limits were 5,000 provider requests and 50 million reserved tokens per minute. No real provider received a request.

## Client measurements

Times are seconds. P50, P95 and P99 cover successful workflows from order submission through the enqueue response. They exclude asynchronous processing. Throughput is successful submissions divided by k6 run duration. Failed workflows are excluded from percentiles, which makes the two 500-user rows unsuitable for a direct speed comparison.

| Virtual users | Accepted | Failed workflows | Failed HTTP attempts | P50 | P95 | P99 | Accepted/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 10 | 0% | 0/50 | 1.04 | 1.14 | 1.15 | 8.69 |
| 50 | 50 | 0% | 0/250 | 4.65 | 5.21 | 5.25 | 9.46 |
| 100 | 100 | 0% | 0/500 | 15.21 | 18.24 | 18.37 | 5.42 |
| 500 | 210 | 58% | 290/1,340 | 21.10 | 23.64 | 23.77 | 8.81 |
| 500 with retries | 500 | 0% | 304/2,804 | 35.04 | 42.62 | 42.99 | 11.49 |

## Queue measurements

Times are milliseconds. Queue wait runs from job creation to first claim. Processing measures time in the mock provider call. Finish runs from job creation to the recorded terminal or review status. All accepted jobs reached Review Required. The worker never approved an order.

| Users | Wait P50 | Wait P95 | Wait P99 | Processing P95 | Finish P95 | Mock tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 334 | 539 | 567 | 105 | 672 | 800 |
| 50 | 107 | 558 | 815 | 175 | 688 | 4,000 |
| 100 | 179 | 401 | 473 | 156 | 554 | 8,000 |
| 500 | 185 | 2,041 | 2,636 | 164 | 2,210 | 16,800 |
| 500 with retries | 155 | 2,354 | 3,431 | 129 | 2,497 | 40,000 |

[Machine-readable results](load/results.json) include per-stage percentiles, failure counters, throughput and job timing. [Reproduction instructions](load/README.md) describe the isolated fixture.

## Interpretation

- At 100 users, order creation took 3.20 seconds at P95, the upload sequence 9.55 seconds and enqueue 6.65 seconds. These separate percentiles are not additive. Request handling and upload latency merit profiling before increasing worker concurrency.
- Windows reported refused TCP connections on the order endpoint during the larger bursts. The server remained running. The test does not isolate a network, OS or application root cause. With up to three jittered retries on transport errors, the second 500-user run produced exactly 500 distinct order keys and 500 distinct AI keys. HTTP attempt failure remained 10.84%.
- Across all runs including warm-up the database contained 880 orders, 880 attachments and 880 jobs. No dispatch rows remained. This exercises more than 500 cumulative orders but does not measure a full day of traffic.
- This was a single burst per configuration with all components competing on one Windows host. No sustained 50-user sessions, realistic file sizes, approval traffic, 1,000-business dataset, hosted network or paid model were tested. The benchmark preceded final cleanup and the addition of PDF and XLSX attachment validation. Those two formats were tested separately in the API suites. Do not extrapolate supported capacity.
- Before a capacity commitment, repeat at representative sizes with sustained mixed reads and writes. Measure pool wait, lock time, CPU, object store bandwidth and retry amplification. Test a skewed workload and a 1,000-business fixture. Use only authorized staging resources with synthetic data and a capped provider budget for any later live comparison.

## Phase 4 local measurements • 23 December 2026

Windows with 4 logical CPUs, 15.7 GiB RAM, PostgreSQL 17.12, a single Uvicorn API and a separate mock worker. k6 and all services shared this host. The initial 100 businesses each started with 100 products. Active identities rotate over businesses. The 50-user balanced tests use 50 distinct businesses. The mock provider sleeps for 100 ms and returns 80 tokens. The synthetic storage endpoint runs in the fixture. No external calls are represented.

See [engineering report](PHASE_4_REPORT.md) for the baseline comparison, [analysis](PERFORMANCE_OPTIMIZATION.md) for methodology, and [aggregate JSON](load/phase4-results.json) for every measured trend. The Phase 3 results above remain historical.

### After-change runs

Latency is in milliseconds for the named operation. Throughput covers all HTTP requests in the run. Errors are workflow percentages. The retry row measures eventual completion. All other rows use one attempt. Queue wait P95 is blank when there are no jobs.

| Run | Operation | P50 | P95 | P99 | HTTP/s | Errors % | Refusals | Queue P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| flow4-approve | approve | 317.0 | 347.3 | 361.2 | 122.11 | 0.00 | 0 |  |
| flow4-approve | history | 421.0 | 510.6 | 524.1 | 122.11 | 0.00 | 0 |  |
| flow4-approve | text | 355.0 | 610.1 | 626.1 | 122.11 | 0.00 | 0 |  |
| flow4-background | background | 1000.0 | 1830.2 | 1835.0 | 26.93 | 0.00 | 0 | 1723.15 |
| flow4-dashboard | dashboard | 602.5 | 1008.5 | 1013.6 | 48.21 | 0.00 | 0 |  |
| flow4-edit | edit | 802.5 | 1009.5 | 1053.3 | 56.76 | 0.00 | 0 |  |
| flow4-edit | history | 775.0 | 1014.0 | 1028.3 | 56.76 | 0.00 | 0 |  |
| flow4-edit | text | 742.5 | 1171.2 | 1194.6 | 56.76 | 0.00 | 0 |  |
| flow4-history | history | 475.0 | 688.6 | 694.6 | 69.91 | 0.00 | 0 |  |
| flow4-import | import | 391.0 | 858.3 | 905.3 | 82.20 | 0.00 | 0 |  |
| flow4-mixed | approve | 245.5 | 330.8 | 334.9 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-mixed | background | 463.0 | 1115.2 | 1163.9 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-mixed | dashboard | 1009.0 | 1167.2 | 1191.8 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-mixed | edit | 248.0 | 287.5 | 291.1 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-mixed | history | 741.0 | 1028.8 | 1105.0 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-mixed | import | 738.5 | 1087.6 | 1183.1 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-mixed | search | 864.0 | 1043.3 | 1076.7 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-mixed | text | 689.0 | 1221.2 | 1244.2 | 47.95 | 0.00 | 0 | 247.6 |
| flow4-search | search | 685.5 | 937.6 | 948.5 | 51.35 | 0.00 | 0 |  |
| flow4-skew | text | 649.0 | 1099.8 | 1138.7 | 42.76 | 0.00 | 0 |  |
| flow4-sustained | approve | 23.0 | 57.0 | 172.5 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-sustained | background | 59.0 | 154.9 | 1262.2 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-sustained | dashboard | 37.0 | 93.2 | 512.8 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-sustained | edit | 24.0 | 56.1 | 196.1 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-sustained | history | 21.0 | 59.0 | 532.2 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-sustained | import | 27.0 | 73.5 | 876.2 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-sustained | search | 24.0 | 80.0 | 764.6 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-sustained | text | 36.0 | 92.0 | 1280.2 | 5.35 | 0.00 | 0 | 248.46 |
| flow4-text | text | 979.5 | 1648.3 | 1656.5 | 29.63 | 0.00 | 0 |  |
| post4-1 | enqueue | 89.0 | 89.0 | 89.0 | 15.43 | 0.00 | 0 | 175.99 |
| post4-1 | order | 120.0 | 120.0 | 120.0 | 15.43 | 0.00 | 0 | 175.99 |
| post4-1 | submit | 324.0 | 324.0 | 324.0 | 15.43 | 0.00 | 0 | 175.99 |
| post4-1 | upload | 115.0 | 115.0 | 115.0 | 15.43 | 0.00 | 0 | 175.99 |
| post4-10 | enqueue | 225.0 | 294.9 | 308.6 | 35.93 | 0.00 | 0 | 219.65 |
| post4-10 | order | 620.5 | 691.0 | 702.2 | 35.93 | 0.00 | 0 | 219.65 |
| post4-10 | submit | 1245.5 | 1379.8 | 1388.8 | 35.93 | 0.00 | 0 | 219.65 |
| post4-10 | upload | 437.0 | 507.3 | 516.7 | 35.93 | 0.00 | 0 | 219.65 |
| post4-100 | enqueue | 4489.5 | 4925.8 | 5050.2 | 43.09 | 0.00 | 0 | 425.78 |
| post4-100 | order | 1142.0 | 2217.6 | 2309.8 | 43.09 | 0.00 | 0 | 425.78 |
| post4-100 | submit | 9813.0 | 11544.4 | 11564.3 | 43.09 | 0.00 | 0 | 425.78 |
| post4-100 | upload | 3938.5 | 4729.2 | 4960.5 | 43.09 | 0.00 | 0 | 425.78 |
| post4-25 | enqueue | 600.0 | 838.8 | 867.4 | 53.85 | 0.00 | 0 | 507.56 |
| post4-25 | order | 436.0 | 572.4 | 602.6 | 53.85 | 0.00 | 0 | 507.56 |
| post4-25 | submit | 1898.0 | 2315.0 | 2319.3 | 53.85 | 0.00 | 0 | 507.56 |
| post4-25 | upload | 921.0 | 993.0 | 1034.8 | 53.85 | 0.00 | 0 | 507.56 |
| post4-250 | enqueue | 8430.0 | 11626.5 | 11896.6 | 32.44 | 4.80 | 12 | 664.9 |
| post4-250 | order | 7350.0 | 11620.2 | 11867.7 | 32.44 | 4.80 | 12 | 664.9 |
| post4-250 | submit | 29800.0 | 36428.5 | 36708.6 | 32.44 | 4.80 | 12 | 664.9 |
| post4-250 | upload | 13916.0 | 15276.4 | 15421.8 | 32.44 | 4.80 | 12 | 664.9 |
| post4-50 | enqueue | 1693.5 | 2086.5 | 2112.1 | 50.77 | 0.00 | 0 | 448.58 |
| post4-50 | order | 648.0 | 1082.6 | 1108.8 | 50.77 | 0.00 | 0 | 448.58 |
| post4-50 | submit | 4265.5 | 4838.1 | 4900.0 | 50.77 | 0.00 | 0 | 448.58 |
| post4-50 | upload | 1879.0 | 2012.8 | 2180.9 | 50.77 | 0.00 | 0 | 448.58 |
| post4-500 | enqueue | 10914.0 | 11733.0 | 11884.6 | 51.24 | 31.00 | 155 | 1628.47 |
| post4-500 | order | 4099.0 | 8171.4 | 8624.2 | 51.24 | 31.00 | 155 | 1628.47 |
| post4-500 | submit | 29402.0 | 36188.4 | 36616.0 | 51.24 | 31.00 | 155 | 1628.47 |
| post4-500 | upload | 14348.0 | 16241.8 | 16632.8 | 51.24 | 31.00 | 155 | 1628.47 |
| post4-retry | enqueue | 15421.5 | 17510.2 | 17759.1 | 49.11 | 0.00 | 484 | 633.46 |
| post4-retry | order | 9682.5 | 15973.3 | 16342.7 | 49.11 | 0.00 | 484 | 633.46 |
| post4-retry | submit | 48806.0 | 59818.0 | 60565.2 | 49.11 | 0.00 | 484 | 633.46 |
| post4-retry | upload | 23573.0 | 26883.8 | 27578.3 | 49.11 | 0.00 | 484 | 633.46 |
| sizes4-100 | search | 1162.0 | 1894.2 | 1897.0 | 25.98 | 0.00 | 0 |  |
| sizes4-97 | search | 311.5 | 488.6 | 490.0 | 98.13 | 0.00 | 0 |  |
| sizes4-98 | search | 375.5 | 503.6 | 506.0 | 94.99 | 0.00 | 0 |  |
| sizes4-99 | search | 435.0 | 646.5 | 652.0 | 73.81 | 0.00 | 0 |  |
| sizes4-shared | text | 704.0 | 1142.3 | 1175.8 | 41.87 | 0.00 | 0 |  |
| sizes4-uneven | text | 568.5 | 989.2 | 1016.1 | 47.79 | 0.00 | 0 |  |

The size probes 97, 98, 99 and 100 use 100, 1,000, 10,000 and 50,000 products respectively. Each searches for an absent SKU with 50 VUs cycling through five identities within that business. The extra 900 registered businesses are idle. Shared uses five identities in one business and uneven directs 35 of 50 clients to one business. Skew uses the same identity. The larger catalogues are synthetic search fixtures. Import timings measure a one-row preview and confirmation, separately from the browser's 500-row import.

### Sustained workload

50 users rotated eight tasks with 12–18 s pauses for 15 minutes. Including graceful completion the elapsed time was 915.7 s. 3016 successful workflows produced 4897 HTTP requests including any failures. Initial HTTP success was 100.000%. 1131 orders were acknowledged. 380/380 mock jobs reached review and consumed 30400 simulated tokens. Processing P50/P95/P99 was [100.46, 105.13, 114.47] ms and queue waiting P50/P95/P99 was [123.69, 248.46, 270.47] ms.

| API profile metric | P50 | P95 | P99 | Maximum |
|---|---:|---:|---:|---:|
| api_cpu_pct | 9.3 | 33.7 | 45.0 | 97.2 |
| api_rss_mb | 168.84 | 179.109 | 180.422 | 209.949 |
| host_cpu_pct | 68.5 | 100.0 | 100.0 | 100.0 |
| k6_cpu_pct | 0.0 | 6.2 | 12.3 | 33.8 |
| k6_rss_mb | 57.664 | 64.852 | 65.477 | 65.5 |
| lock_query_ms | 1.206 | 3.695 | 9.534 | 45.951 |
| pool_busy | 0 | 1 | 2 | 9 |
| pool_ms | 0.6 | 2.137 | 8.64 | 313.077 |
| sql_ms | 1.076 | 4.907 | 13.722 | 310.993 |
| transaction_ms | 19.452 | 59.276 | 156.49 | 423.89 |

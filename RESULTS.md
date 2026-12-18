# Benchmark results

Run on 2026-12-17 using the three sample prompts and the 500-token limit in
`benchmark.py`. These results are a small sample, not a comprehensive benchmark.

| Deployment | Average latency | Average tokens | Script cost estimate |
|---|---:|---:|---:|
| gpt-5.4-mini | 2.22 s | 240 | n/a |
| gpt-4o | 3.97 s | 378 | $0.0166 |

The cost estimate covers all three prompts and uses the rates in the script;
verify those rates against current pricing. The script has no pricing entry for
gpt-5.4-mini.

The `gpt-5` run failed on the first request with HTTP 400: "The current
operation is not allowed in this deployment." Its deployment uses GlobalBatch,
which does not support the script's synchronous requests. An online deployment
or a batch-compatible benchmark is needed to measure it.

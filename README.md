# rpclat-cli

Hosted JSON-RPC providers differ in both speed and how current their view of
the chain is. rpclat sends the same `eth_blockNumber` call to every endpoint in
a list, times each call, and reports the lag between the best head block in the
run and every other endpoint.

## What it does

- Reads a plain-text endpoint list; blank lines and `#` comments are skipped.
- Each line is either `label url` or a bare URL, which becomes its own label.
- Makes `--samples` calls per endpoint (default 5) and records every latency.
- Reports the median, a nearest-rank p95, the last head block, and the lag.
- A failing endpoint does not abort the run: errors are counted per row.
- `--json` prints the same rows as a machine-readable document.
- `--db runs.sqlite` appends every run to a sqlite table for later comparison.

## Usage

    rpclat endpoints.txt --samples 5

A sample endpoint list:

    # provider shortlist
    alpha https://rpc.alpha.internal
    beta  https://rpc.beta.internal
    gamma https://rpc.gamma.internal

Output:

    endpoint  n  median  p95   head  lag  err
    --------  -  ------  ----  ----  ---  ---
    alpha     5  41.2    58.7  2210  0    0
    beta      5  96.4    131.0 2210  0    0
    gamma     5  72.8    88.1  2208  2    0

## Caveats

- Timings include TLS setup and are only comparable within a single run.
- The probe only calls `eth_blockNumber`; method-specific behaviour is untested.
- A single endpoint per run is allowed but gives no lag baseline.
- sqlite writes are append-only, so prune old rows yourself.

## Tests

    python -m unittest discover -s tests -v

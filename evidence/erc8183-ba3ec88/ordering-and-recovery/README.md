# ERC-8183 Appendix B review
## A recovered deadline and two orders of execution

[Download the replay package](TP8183-AppendixB-Tick102-Order.zip?raw=true) · [56 tests](ordering-and-recovery.patch) · [128 calls](observations.csv)

Extract the ZIP for both Forge logs, their checksums and the comparison script. The patch and CSV in this directory match the copies in the archive.

Two local Forge runs each passed 238 tests. The 182 existing tests comprise 60 settlement tests, 32 failed-read controls, 80 Funded tests, 2 recovery tests and 8 invalid-read controls. The new patch adds 56 tests. Both runs yield identical records for the 128 calls in the new tests.

This supplement uses only the public fixtures linked below. It contains no evaluation or registration material. No external RPC, live transaction or model call was used. The tests exercise the pinned reference fixtures and local variants with synthetic block timestamps. They make no claim about deployments or final ERC wording.

## What changes at the boundary

On a Submitted job, the gate accepted revision 2 at tick 95. At 100 the deadline getter reverted and completion returned GateClosed. A successful reread then returned 105. The accepted digest stayed fixed in each run. These outcomes held on both local variants.

| ALLOW expires | Read recovers | Completion | After the claim at 105 |
|---|---|---|---|
| 102 | 101 | Succeeds | Completed, provider has 100 |
| 102 | 102 | VerdictExpired | Expired, client has 100 |
| 102 | 103 | VerdictExpired | Expired, client has 100 |
| 103 | 102 | Succeeds | Completed, provider has 100 |

The last row is a separate job with a different original permission. In each refused case, all 100 units remained in escrow and the job stayed Submitted through the unsuccessful claim at 104. A claim at 105 released the funds. A successful completion prevented both claims.

On a Funded job, the two calls were made in a single test at the same timestamp and synthetic block number. The harness called the core as the designated evaluator for reject and as a third party for claimRefund. This checks core behavior independently of the gate's acceptance policy. Each order starts with its own fresh job.

| Revision | Tick | reject first | claimRefund first |
|---|---|---|---|
| Both | 99 | Rejected | Rejected |
| ba3ec88 | 100, 101, 104, 105, 106 | Rejected | Expired |
| 9c6e8dd | 100, 101, 104, 105, 106 | Expired | Expired |

At 9c6e8dd, a refused rejection at or beyond 100 left the job Funded until the refund claim succeeded. Terminal client, provider and escrow balances were 100, 0 and 0 in all 48 jobs. A reader given only those balances cannot tell which call returned the funds.

## Inspect without compiling

Run these commands inside the extracted package. Verification uses only the Python standard library. The checker reads Forge output and compares the supplemental measurements with observations.csv. A fresh EVM run is a separate step.

    sha256sum -c SHA256SUMS
    python3 -IB verify.py first.log
    python3 -IB verify.py second.log

The CSV has 48 ordering cases with two calls each, plus 8 recovery cases with four calls each. Setup, signing and read-only probes are excluded from that count. Times are offsets from 1800000000. REF is the reference without a getter. G5 is a local variant with a getter returning 105. The expiry and reread columns describe the case, including on rows that precede the reread. The consumed flag applies to gate tests only. Event mask bits are 1 for JobCompleted, 2 for JobRejected, 4 for JobExpired, 8 for JobSubmitted and 16 for Forwarded. This mask records presence, not order or multiplicity. The selector on success is zero.

## Reproduce from pinned public inputs

Prepare three files beside the README in the extracted package before starting the offline build. Use the raw files at the following links.

- [TP8183-544.zip](https://github.com/ThoughtProof/recompute-kit/blob/bf090b038baf2a3657db80bfd576d65385e6c765/evidence/erc8183-ba3ec88/failed-read/TP8183-544.zip?raw=true)
- [settleby.patch](https://github.com/babyblueviper1/preaction-governance-conformance/blob/b691ae3118f6d5834e32c0861005cac2015b303e/examples/erc8183-settleby-evaluator/settleby.patch?raw=true)
- [funded-boundary.patch](https://github.com/babyblueviper1/preaction-governance-conformance/blob/b691ae3118f6d5834e32c0861005cac2015b303e/examples/erc8183-settleby-evaluator/funded/funded-boundary.patch?raw=true)

Use the linked settlement patch at b691ae3. The copy inside TP8183-544.zip predates the eight invalid-read tests. The build used GNU patch, Forge 1.7.1 (4072e487) and native solc 0.8.28 (7893614a), Linux x86-64. Both recorded runs also blocked network sockets. The following commands use Forge offline mode. Set SOLC to the absolute path of the compiler, and start with no work directory in this folder.

    set -eu
    sha256sum -c SHA256SUMS
    sha256sum -c INPUTS.sha256
    mkdir work
    unzip -qq TP8183-544.zip -d work
    unzip -qq work/TP8183-544/TP8183-REV-02-ba3ec88.zip -d work
    project=work/TP8183-REV-02-ba3ec88/TP8183-REV-02
    for p in settleby.patch work/TP8183-544/failed-read.patch funded-boundary.patch ordering-and-recovery.patch
    do
        patch --batch --fuzz=0 -p1 -d "$project" < "$p"
    done
    echo "020ba18850cc8f8adc824c6c6ceb45b1b5683ad9f7c20dba48079da61bec8be2  $project/test/Composition.t.sol" | sha256sum -c -
    (cd "$project" && NO_COLOR=1 forge test --offline --use "$SOLC" --threads 2 -vv) > replay.log 2>&1
    python3 -IB verify.py replay.log

Offsets in the patch output are expected. The final source hash fixes the resulting test file. Compilation and elapsed times may differ across runs.

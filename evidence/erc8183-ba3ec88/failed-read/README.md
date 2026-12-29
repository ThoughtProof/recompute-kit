# ERC-8183 · What happens when the deadline read fails?

[32 additional tests](./failed-read.patch) · [106 observed calls](./observations.csv) · [Offline replay ZIP](./TP8183-544.zip?raw=true) · [SHA-256](./SHA256SUMS)

**A failed read stopped one settlement attempt. The same accepted ALLOW paid the provider on retry when the read recovered.** These local tests extend [Federico’s 60 cases at 584aec3](https://github.com/babyblueviper1/preaction-governance-conformance/tree/584aec349964897a2f91f4648ed7a403a3b55f69/examples/erc8183-settleby-evaluator) for [Ethereum Magicians #544](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/544?u=thoughtproof).

## Two histories for the same initial conditions

The Submitted job expires at 100. The grace variant permits settlement until 105, exclusively. A signed ALLOW accepted at 95 finishes its five-second wait at 100 and expires at 106. After verifying the deadline in setup, we use Foundry to make the on-chain call to `settleBy(1)` revert with empty data. Each history follows a single job.

| Tick | Persistent read failure | Read recovers at 101 |
|---|---|---|
| 100 | Completion and refund both fail. The escrow retains 100 units. | Same outcome. The ALLOW remains unconsumed. |
| 101 | Both attempts fail again at every tick through 104. | The getter returns 105. The same ALLOW pays 100 units to the provider without another signature. |
| 105 | A refund call returns 100 units to the client. The job becomes Expired. | The refund call fails because the job is already Completed. |

Filter the [observations](./observations.csv) by `B_persistent` and `B_recovery`. Compare the revision digest, consumption flag, job status and three balances. The evaluator falls back to 100 for the failed read. A reader who sees only that failure cannot infer the actual refund boundary. The setup and core behavior independently establish 105 here.

## What ran

The original 60 tests passed in a clean build. A second build passed 92/92 with identical observations for the original 60. The [additional patch](./failed-read.patch) changes only the test file. It adds 30 separate jobs covering completion, rejection and refund at each second from 98 through 107, plus the two histories above. The evaluator and both cores are unchanged from Federico’s setup. The timestamps are synthetic. Whether a later attempt is permitted depends on the applicable policy and current state.

## Reproduce offline

Download the ZIP and SHA256SUMS from this directory. The archive includes the [base kit](../), [Federico’s patch](./settleby.patch) and [MIT notice](./FEDERICO-LICENSE), the new tests, both traces, the table and a Python verifier. Use Python 3.12 for the evidence check.

~~~sh
sha256sum -c SHA256SUMS
unzip -q TP8183-544.zip
cd TP8183-544
python3 -I -B verify.py
~~~

For fresh builds, use GNU patch and the Linux x86-64 Forge 1.7.1 and solc 0.8.28 binaries pinned in the nested kit’s ENV.txt. Run this from the extracted directory on Linux with user and network namespaces enabled.

~~~sh
unshare -rn env -i PATH="$PATH" python3 -I -B verify.py \
  --forge /absolute/path/to/forge --solc /absolute/path/to/solc
~~~

The verifier applies the patches to temporary copies and compares the resulting calls and signed inputs with the recorded runs. No RPC, downloads or personal key are required.

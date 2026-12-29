# ERC-8183 · When an evaluator stops before refunds open

**[Download the offline replay](./TP8183-REV-02-ba3ec88.zip?raw=true)** · [SHA-256](./SHA256SUMS) · [32-row matrix](./matrix.csv) · [142 observed calls](./observed.csv)

In the reference from [ethereum/ERCs#2439 at ba3ec88](https://github.com/babyblueviper1/ERCs/blob/ba3ec88fc267618bbb06c9b055c230bd56bdf1bd/ERCS/erc-8183.md#L172), settlement closes and refunds open at the same timestamp. The five-second gap appears only in the [local grace variant](./grace.diff) paired with an evaluator that stops at job expiry.

| Submitted job | Settlement through evaluator at 100–104 | Refund at 100–104 | Earliest refund |
|---|---|---|---|
| PR reference | Blocked | Available | 100 |
| Local grace, strict evaluator | Blocked | Blocked | 105 |
| Local grace, evaluator defers the settlement cutoff to the core | Available | Blocked | 105 |

In [FLOW_G5](./observed.csv), one job holds all 100 units through 104. At 105 a successful refund call transfers the funds to the client and changes the status to Expired. The deadline makes the call eligible. A caller must still execute it.

[Two prose edits](./changes.diff) separate d8bbfe7 and ba3ec88. The two compiled Solidity excerpts are byte-identical. A fresh local EVM replay passed 115 of 115 tests and reproduced all three CSVs exactly, covering 142 target calls and 202 accepted signed submissions. Completion uses ALLOW, rejection uses a separate DENY, and the matrix uses fresh jobs for each action. These are synthetic timestamps in a local test fixture. No live chain or RPC was used.

## Reproduce

Download the ZIP and SHA256SUMS to an empty directory. Use Python 3.12 for the offline evidence check.

~~~sh
sha256sum -c SHA256SUMS
unzip -q TP8183-REV-02-ba3ec88.zip
cd TP8183-REV-02-ba3ec88
python3 -I -B verify_ba3ec88.py
~~~

For a fresh build and run, use the matching Linux x86-64 Forge 1.7.1 and solc 0.8.28 binaries listed in `TP8183-REV-02/ENV.txt`. From the extracted directory, run the following command on Linux with user and network namespaces enabled.

~~~sh
unshare -rn env -i PATH="$PATH" python3 -I -B verify_ba3ec88.py \
  --forge /absolute/path/to/forge --solc /absolute/path/to/solc
~~~

The ZIP contains both revisions, the exact local variant, the evaluator fixture, dependencies, expected results, full traces and checksums. The verifier checks the binary hashes and rebuilds in a temporary directory. The downloaded archive is self-contained apart from the tools above. The original report in the nested folder predates the prose update.

[Escrow Composition Profile §2.5](https://github.com/trustless-ai/agent-ercs/blob/d999d76a3540e831a25aa0102a7e4cf2d836503a/docs/profiles/escrow-composition-profile.md#L123-L132) uses job expiry for direct timing equivalence. The local variant tests what happens if a core permits later settlement. The control checks previously accepted decisions and leaves the job settlement cutoff to the core. This comparison does not certify a new profile or a deployed implementation.

[Discussion on Ethereum Magicians](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/542) · TP8183-REV-02 · 29 December 2026

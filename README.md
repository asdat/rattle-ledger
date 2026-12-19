# Rattle Ledger

[All Rattle projects](https://github.com/asdat/awesome-rattle) · [![Symbolic checks](https://github.com/asdat/rattle-ledger/actions/workflows/check.yml/badge.svg)](https://github.com/asdat/rattle-ledger/actions/workflows/check.yml) · [Native Rattle runs](https://github.com/asdat/rattle-ledger/actions/workflows/native.yml) · [Apache 2.0](LICENSE)

A payment of 70 followed by refunds of 30 and 41 must reject the last refund, even if the merchant has money from other sales. This two-account kernel checks the remaining refundable amount on each transition.

The [Rattle function](ledger/src/lib.rt) takes a complete state and a command. It returns a new state and a 0/1 acceptance flag. This research prototype has no persistence. The Z3 checks and native AnTT verification run independently. Only a successful native proof job confirms acceptance of the Rattle contracts.

## Try it

Use rustc 1.92.0, Python 3.12+ and z3-solver 4.15.4. Set PYTHON to select an interpreter with Z3 bindings. The MIR text format is compiler-version dependent.

```sh
./check.sh
build/replay ledger 100 0 < tests/ledger.txt
z3 build/ledger-replay.smt2
```

The example host accepts one whitespace-separated command per line, prints ID, status and state, and forgets state on exit. Parse errors stop the host. IDs are unsigned 64-bit numbers shared across all commands in a session. Only accepted commands advance the watermark. An ID at or below it is rejected, including a delayed command with a skipped number. A rejected fresh ID can be reused. An accepted maximum ID ends the session. A new ID for the same intent is a new transaction.

## [Ledger](ledger/src/lib.rt)

Start with buyer and merchant balances in integer minor units of one currency. The six output fields are buyer, merchant, active payment ID, gross amount, cumulative refund and watermark. The last four start at zero.

| Command | Effect |
|---|---|
| `1 pay 0 70` | Debit buyer and credit merchant by 70. Require no active payment. |
| `2 refund 1 30` | Reverse 30 against payment 1. The remaining refundable amount is 40. |
| `3 close 1 0` | Finalize payment 1 and clear refund rights. Balances stay unchanged. |

Payments and refunds require positive amounts. Full refunds still require explicit close. Close is irreversible within this model. The kernel supports one buyer, one merchant and one open payment. These are balanced transfers without a persistent accounting journal. A trusted host must serialize operations, authorize commands and atomically persist all fields, including the watermark. It must prevent restoring stale state.

## Proof scope

[Latest check](VERIFICATION.txt) · [Business specification](proof/verify.py) · [Source semantics](proof/source.py) · [MIR semantics](proof/mir.py)

1. Interpret the restricted .rt source and contract expressions symbolically. Evaluate branches with short-circuit guards and check every executed machine arithmetic operation against 0 through 2^64−1. Specification arithmetic uses mathematical integers.
2. Remove totality and postcondition annotations from a temporary copy. Compile with overflow checks to Rust MIR. Traverse the acyclic control flow, recording reachable overflow assertions, missing returns and all output paths. Check agreement with the source model for every input.
3. Independently define admission and exact outputs for each operation. Ask Z3 for a violating state and command per property. Only UNSAT passes. The build directory contains replayable SMT-LIB queries. Four mutated copies must each produce a counterexample to a designated property.
4. Ledger validity requires refunded ≤ gross, gross − refunded ≤ merchant, payment ≤ watermark and payment zero iff gross zero. Initialization satisfies these relations. The induction check proves preservation. On every step buyer + merchant is constant. Each refund increases the counter by exactly the amount returned and cannot exceed gross. The payment ID cannot be reopened after close. By induction the preserved quantities hold over any finite serialized sequence starting from the stated initial conditions. Monotonic watermarks and exact commit IDs exclude every replay of an accepted ID.

The trusted base includes the specification, two small custom interpreters, Python and Z3. They cover these kernels only. This check does not establish native AnTT acceptance, compiler correctness or machine-code execution. The CLI, storage, crash recovery, concurrency, authorization, network and game integration are outside the proof.

## Native target

Use [Anthropic's toolchain](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle) on x86-64 Linux with AVX2, Bazelisk as bazel and the bootstrapped compiler. Set RATTLE_HOME to the directory containing bootstrap.sh. Run `./native.sh`. This stages the library unchanged as an external Bazel module. The native contracts cover safety invariants. The exact admission and transition relations are specified separately in Python.

## Related project

See [Rattle Economy](https://github.com/asdat-games/rattle-economy) for a second application of this approach. Both projects are licensed under [Apache 2.0](LICENSE).

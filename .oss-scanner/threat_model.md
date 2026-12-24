# Threat model: Rattle Ledger

A two-account payment and refund kernel (`ledger/src/lib.rt`): one buyer, one merchant and one open payment. A pure `step` function takes the full state and a command and returns the next state plus a 0/1 acceptance flag. It has no I/O, storage or network code. It is a research prototype.

## In-scope code

- `ledger/src/lib.rt`: the Rattle kernel and its contracts. Main target.
- `proof/verify.py`, `proof/source.py`, `proof/mir.py`: the independent specification and the two symbolic interpreters. A soundness gap here is a finding.
- `check.sh`, `compile.sh` (if present), `tests/mutations.py`, `tests/*.txt` and `tests/*.expected`: the pipeline that strips contracts, compiles checked MIR and compares outputs.
- `replay.rs`: the example host. In scope only for parsing and for keeping exactly the state the kernel returns.
- `ledger/proofs/Lib.antt`, `ledger/BUILD.bazel`, `native.sh`: the native AnTT proof wiring.

## Adversarial inputs

- Every command field of `step`: `id`, `kind`, `reference`, `amount`, any u64. They come from users through the host.
- Any u64 state the kernel can reach from the documented initial state (buyer, merchant, then zeros), plus arbitrary u64 states for the rejection and overflow properties.
- Command lines and arguments of the example host `replay.rs`.

The host is trusted to pass back the state the kernel returned and to serialize calls. Within that model, an attacker controls every command field.

## Properties that must hold

- Conservation: `buyer + merchant` never changes.
- Refunds: cumulative refund never exceeds the gross amount; a refund needs the open payment ID; a closed payment cannot be refunded or reopened.
- Replay: an ID at or below the watermark is rejected; accepted commands set the watermark to their ID.
- Atomic rejection: a rejected command returns the input state unchanged.
- No arithmetic overflow or panic on any u64 input.

## Out of scope

- Authentication and authorization of callers, roles and agents. Every README makes the host responsible for this; the kernel trusts the values it is given.
- Storage, crash recovery, concurrency and serialization of transitions. The host must serialize calls and commit every returned field atomically; two workers reading stale state can break the global invariants by design.
- Bugs in the upstream Rattle compiler, AnTT, rustc or Z3. Report those upstream (https://github.com/anthropics/rattle). A bug in this repository's own checkers (`proof/*.py`, `check.sh`, `compile.sh`, `tests/mutations.py`) that lets a wrong kernel pass *is* in scope.
- The GitHub workflows that bootstrap the compiler (hours of CPU on hosted runners) and their runtime cost.
- Behaviour the README documents as a limitation, unless the code does something different from the documentation.
- The documented end of a session: an accepted command with ID 2^64 − 1 leaves no fresh ID, so the open payment can no longer be refunded or closed.

## Severity rubric

- **Critical:** An accepted command that changes `buyer + merchant`, refunds more than the gross amount, or refunds a closed payment.
- **High:** An accepted command whose ID is at or below the watermark (replay of a charge or refund). A rejected command that changes any state field. A reachable overflow, wrap-around or panic in `step`. A checker bug that lets a kernel with one of the defects above pass `./check.sh`.
- **Medium:** A valid payment, refund or close that the kernel rejects contrary to the README (denial of a refund). The example host printing or keeping a state the kernel did not return.
- **Low:** Documentation that disagrees with the code without a money effect, error messages, crashes of the example host on malformed input.

## Useful proof-of-concept types

- A Rust test that includes the contract-stripped kernel (`include!("build/ledger.rs")`, produced by `./compile.sh` or `./check.sh`) and asserts on a concrete input tuple.
- A stdin transcript for the example host (`build/replay ledger BUYER MERCHANT < commands`) and the output line that violates the README.
- A Z3 model: a satisfying assignment for the negation of a property in `proof/verify.py`, or a property that is missing and the model that breaks it.
- A deliberately broken kernel that `./check.sh` still accepts (a missing case in `tests/mutations.py`). This demonstrates a checker soundness gap.

Run the suite offline with `docker build -f .oss-scanner/Dockerfile -t oss-rattle-ledger . && docker run --rm --network none oss-rattle-ledger`.

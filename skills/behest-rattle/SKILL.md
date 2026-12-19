---
name: behest-rattle
description: "Rattle specifics for the behest-contract-first workflow: requires/ensures clauses proved by the compiler, #[test] examples, a script that freezes the contract clauses inside .rt files, effect declarations, a disagreement check between two proved implementations, and the questions that are usually open in Rattle code. Use together with behest-contract-first in a Rattle (Bazel) project."
---

# Behest for Rattle

Follow `behest-contract-first` for the workflow. This skill covers the Rattle details.

[Rattle](https://github.com/anthropics/rattle) is a Rust-like language with dependent types, published by Anthropic as a research preview. Its contracts are not tested on random inputs: the compiler must **prove** them, down to the x86 executable. That changes what the workflow is for. The proof shows that the code meets the contract. It does not show that the contract says what the human meant, and Rattle's own threat model says "you still need to review the contracts and specifications". Getting that review right is the part this skill helps with.

**Status:** written from Rattle's README, guide, test-runner notes and threat model on 18 December 2026, on a Mac. **The templates were not built or run**: Rattle needs x86-64 Linux with AVX2 and a four-to-six-hour bootstrap. Expect small syntax differences. `scripts/contract_surface.py` and the Rattle patterns in `effects.sh` were run on files from Rattle's repository and on the templates.

## Setup

You need a Rattle toolchain (see Rattle's README: x86-64 Linux, Bazel, 16 GiB of memory) and a Bazel module that uses it, as in Rattle's `tests/outside`. A crate is a Bazel package:

| Path | Contents | Whose |
| --- | --- | --- |
| `BUILD.bazel` | `rattle_library` or `rattle_binary`, and `rattle_test` | Contract (axioms, `proved`, unproved tests) |
| `src/lib.rt` | Code with `requires`/`ensures` on each function | Clauses: contract. Bodies: the AI |
| `src/tests.rt` | `#[test]` examples (`#[cfg(test)] mod tests;` in `lib.rt`) | Contract |
| `specs/*.antt` | Definitions the clauses use, such as a reference model | Contract |
| `proofs/*.antt` | Proofs, checked by AnTT | The AI. Nobody needs to read them |

Add `behest_scratch/` to `.gitignore`.

## Contract

Start from `templates/midpoint/`. The contract has three parts.

- **Clauses are the properties.** `ensures { ... }` is proved for every input, so a property belongs in a clause, not in a random test. A function whose `ensures` fixes the result completely (`result ≡ specs.reference x`, or the midpoint template's rounding rule) has a reference model, and it is the strongest form: the spec in `specs/` is the slow, obviously correct version. Keep it short enough to verify at a glance.
- **Examples are `#[test]` functions** in `src/tests.rt`, with `assert_eq!`. Every build proves them safe and `bazel test` runs them. Clauses are written in AnTT, which most reviewers cannot read quickly. So the examples are how the human checks that a clause says what they meant: `midpoint(2, 5) == 3` is easy to judge, and `result + result + 1 ≡ a + b` is not. Because the implementation is proved to meet the clauses, an example that passes also shows that the clauses give that answer.
- **Attributes are part of the contract:** `#[total]`, `#[never_panics]` and `#[unconfined]` say whether the function may panic, loop forever or do IO, and Rattle proves them.

The effects line goes in `src/tests.rt`, since that file is frozen: `// behest-effects: none`.

## Freezing: the clauses live in the code

`approved.sh` freezes whole files by hash, but `src/lib.rt` holds both the clauses and the bodies. Freeze the clauses through a generated file instead:

```sh
R=<path to behest-rattle>/scripts
S=<path to behest-contract-first>/scripts
$R/contract_surface.py src/*.rt > CONTRACT.surface
$S/approved.sh approve CONTRACT.surface src/tests.rt BUILD.bazel specs/*.antt
```

`CONTRACT.surface` lists each `pub fn` header (attributes, signature, clauses, no body), `fn main`'s, every `pub struct`, `pub enum` and `pub trait`, and every `ghost` line outside a body. In the check chain:

```sh
$S/approved.sh check
$R/contract_surface.py --check CONTRACT.surface src/*.rt   # a changed clause fails here
```

The first catches edits to the frozen files, the second edits to a clause inside `src/`. It is a text extraction, not a parser: it strips comments and counts braces, and a macro that writes a function is invisible to it. A `requires` clause added to a private helper is not part of the surface; that is deliberate, since only public functions are the contract.

## Check chain

```sh
bazel build //<pkg>:<crate>              # verifies every proof, tests included
bazel test //<pkg>:<crate>_test          # runs the examples
$S/approved.sh check
$R/contract_surface.py --check CONTRACT.surface src/*.rt
$S/effects.sh --declared src/tests.rt src/lib.rt
```

`bazel run //<pkg>:<crate>.dev -- --only <fn>` rechecks only what changed, for faster iteration; a normal build is still needed at the end. Never set `proved = False` or list a module in `unproved` to get past a failing proof: that is weakening the contract. If a proof will not go through, say so and show the open goal.

## Showing the cases (step 4)

Before the implementation exists, show what the clauses demand on five or so concrete inputs, as the workflow asks. If the clause is a reference function in `specs/`, evaluate it on those inputs if your AnTT setup can (see AnTT's `docs/primer.md`); otherwise work the cases out by hand and say so. Every case you show becomes a `#[test]` example, so the build checks it against the clauses once the implementation is proved.

## Disagreement check

If the `ensures` fixes the result completely, two proved implementations cannot disagree: skip step 9, as for a reference model. When it does not (it only bounds the result, or says nothing about some inputs), copy `templates/disagree_scratch/` to `behest_scratch/`:

- `alternative/` is a second Rattle crate with a **copy of the approved clauses** and a deliberately different body. It must build, so it is proved to meet the same contract. Check the copy: `contract_surface.py behest_scratch/alternative/src/lib.rt` must print the same lines as `CONTRACT.surface`, apart from the `==` file line.
- `compare/` is a Rust-dialect binary (`main.rs`, `proved = False`) that runs both on 100,000 inputs from a fixed seed and prints each difference: `bazel run //behest_scratch/compare`.

Each difference is a missing example: sort it as the workflow says. Remove `behest_scratch/` when done.

## Mutation check

`mutate.py` works on Rattle text like any other. Most mutants fail the proof, which counts as killed. Put the surface check first in the test command, so a mutant that edits a clause is caught at once instead of after a slow build:

```sh
$S/mutate.py --max 20 --test "$R/contract_surface.py --check CONTRACT.surface src/*.rt && bazel test //<pkg>:<crate>_test" src/lib.rt
```

Each run is a full verification, so keep `--max` low. A survivor is a change the clauses and examples both allow: often a sign that an `ensures` is weaker than the human thinks.

## Questions that are usually open in Rattle code

- **Overflow:** every `+`, `-`, `*` needs a proof that it does not overflow. Should the function require small inputs (`requires { a + b < 4294967296 }`), compute without overflow, wrap (`wrapping_add`), saturate, or return `Option`?
- **`requires` or a check:** nothing checks a `requires` at run time, and a caller in the Rust dialect or across FFI is not proved. Should invalid input be ruled out by `requires`, or handled and reported?
- **Panics and termination:** `#[total]`, `#[never_panics]`, or neither? A total function can do no IO.
- **How much the `ensures` fixes:** the exact result, or only a bound? A partial `ensures` leaves room for the AI to choose.
- **Floats:** float operators must be proved not to produce NaN. Is NaN an input? Use `MaybeNan<f64>`?
- **Linear types:** types are linear unless they derive `Drop`. May a caller drop the value?
- **Allocation:** running out of heap or stack is never ruled out by a contract. Does the function need a heap limit?
- **Locks:** a plain `Mutex` may deadlock; `Mutex<T, Leveled>` is proved free of deadlocks. Which one?
- **Axioms:** may the crate use excluded middle or choice (`axioms = [...]` in `BUILD.bazel`)? Every crate that depends on it has to list them too.
- **`usize` width:** 32 bits unless the crate has `#![targets("x86_64-linux")]`.

## Effects in Rattle

Rattle proves a stronger version of the effects line. A function with no attribute does no IO except through its arguments or a static; `#[total]` does none at all; `#[unconfined]` may do any IO, and `requires io` / `always io` clauses describe exactly which. So read the attributes in `CONTRACT.surface` first. `effects.sh` treats `.rt` files like Rust and adds `#[unconfined]`, `io` clauses and `os::linux` to `io`, `thread::join` to `spawn`, and any `static` to `state`. It is a grep heuristic and only adds a quick check on the bodies; the proved attributes are what count.

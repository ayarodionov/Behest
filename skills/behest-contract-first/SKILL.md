---
name: behest-contract-first
description: "Contract-first workflow for Elixir, Erlang, Go, Rust, Python, Java, Julia, TypeScript, Kotlin, C#, Scala, Gleam, Clojure, Haskell, OCaml or Rattle code that a human will review. Use when asked to implement a function or module whose behavior could be read more than one way, to write a contract for, audit or safely change existing code, or when the user mentions Behest, contract-first, examples-first, or \"ask before guessing\". Writes examples and properties first, asks about every unclear case, gets approval, then implements; for existing code, records what it does now and asks which surprising behaviour to keep or fix before changing it."
---

# Behest contract-first workflow

The human states the request. You build a **contract** (examples, properties, effects) with them, one concrete question at a time, and only then write the implementation. The contract is what the human reviews; the implementation is yours and may be regenerated at any time. For code that already exists, follow [Existing code](#existing-code) instead of the steps for new code.

Language details are in `behest-elixir`, `behest-erlang`, `behest-go`, `behest-rust`, `behest-python`, `behest-java`, `behest-julia`, `behest-typescript`, `behest-kotlin`, `behest-csharp`, `behest-scala`, `behest-gleam`, `behest-clojure`, `behest-haskell`, `behest-ocaml` and `behest-rattle`. Use them together with this skill.

## The rule

**If the request does not say what to do in some case, never guess silently.** Every such point gets a proposed answer that the human sees before anything is frozen. Use concrete cases, not abstract questions: "For `median([1, 0])` I could return `0` or `0.5`. I propose `0.5`." People judge examples much better than they write specs.

**The human's attention is the scarce resource.** Sort the open points into two kinds and treat them differently:

- **Question:** an ordinary caller could plausibly send this input, **and** two reasonable people would expect different results. Example: does `"1H30M"` parse, do touching intervals merge. These are asked, each with the options and your proposed answer.
- **Default:** the input is unusual or invalid under any reading (wrong argument type, invalid encoding, absurd sizes, exotic Unicode), or nearly everyone would expect the same result (an empty list gives an empty list). These are **not asked**. You pick the conventional behaviour, list it in one line, and the human can object.

When unsure which kind a point is, make it a question. Aim for at most five questions; if you have more, the least likely to matter become defaults.

## Tiers: how much ceremony

The full workflow costs several times the effort of just writing the code, so match it to the risk. Pick a tier yourself, say which one and why in your first message ("Tier: light, because ..."), and let the human change it.

| Tier | Use when | Steps |
| --- | --- | --- |
| **Light** | Small and cheap to redo: a helper, a script, an internal function, a pure function of a few dozen lines whose only caller is the person asking. | 1, 2L, 4, 7, 11 |
| **Standard** | The default: a library or public function, code other people will call, anything that will be regenerated or maintained. | 1 to 8, 10, 11, and 9 when the contract has no reference model |
| **Strict** | A mistake is expensive or hard to see: money, authentication or security, deleting or overwriting data, concurrency and message protocols, an API that cannot change later. Or whenever the human asks. | all of 1 to 11, plus the strict extras below |

What stays the same in every tier is the part that matters most: **every choice the request did not make is shown to the human, with your proposal, before you implement.** The tiers only change how much is frozen and checked afterwards.

- **Light** in detail: write the examples as an ordinary test file (step 2L: no reference model unless it is a one-liner, no effects line, no `OPEN.md`). Send one message with at most three questions and the list of defaults (step 4). On `ok`, implement and run the tests. Nothing is frozen and steps 8 to 10 are skipped. The final report lists the choices again. If the task turns out bigger or riskier than it looked, say so and move up a tier.
- **Standard** skips the disagreement check (step 9) when the contract's main property is agreement with a reference model: the reference and the implementation are already two independent versions, compared on every run.
- **Strict extras:** run the disagreement check even with a reference model; put the test configuration and generators under `approved.sh` too, so they cannot be weakened; ask for the contract to be reviewed by someone who has not seen the implementation (a second person, or a fresh agent given only the request and the contract); and make sure `approved.sh check` runs in CI, outside your control.

When unsure between two tiers, take the higher one for anything that touches the strict list, and the lower one otherwise.

## Steps

The numbers are the ones the tier table refers to. Skip the steps your tier leaves out.

1. **Restate** the request in one sentence.
2. **Draft the contract** in a test file, before any implementation:
   - 3–6 **examples**, including at least one edge case and one invalid input.
   - **Reference model first.** If a slow, obviously correct version exists (a plain map instead of a cache, a brute-force loop, a quadratic scan), write it in the contract file and make "the implementation agrees with the reference on every input" the main property. It is the strongest check and the one a human can read. Keep it short enough to verify at a glance; if it is not obviously correct, it is not a reference.
   - **Other properties**, when there is no reference or it does not cover everything: symmetry, bounds, round trips, idempotence.
   - **For a process or anything with state**, the reference is a model, `model(command, state) -> {reply, state}`, and the property runs random command sequences against the real thing and the model. Make time a command the contract issues (pass the clock in), so nothing sleeps and the effects line can forbid reading the real clock. The Erlang and Elixir skills have templates.
   - **Effects**: a comment at the top of the contract file, `behest-effects: none` (or a list such as `time, ets`), saying what the implementation may touch. Allowed names: `send`, `spawn`, `ets` (BEAM only), `io`, `time`, `random`, `state` (global or shared mutable state). It lives in the contract file so it is frozen with the rest of the contract.
3. **Record every unclear point** in `OPEN.md`, each with your proposed answer, under two headings (see "The rule"):
   - `## Questions`: `- [ ] <case> -> <proposed result>, or <other option>?`
   - `## Defaults`: `- [ ] <case> -> <result>` (not asked; listed so the human can object)

   Put the proposed answers and the defaults into the draft contract as examples already, so the cases the human sees are what the contract really says.
4. **Stop and ask.** Show the human the draft contract and the open questions as concrete cases. **Show every property as cases too:** generate five or so inputs from the property's own generator and print what the property demands for each (for a reference model: input and the reference's answer; for others: the two things that must be equal, or the bound). Run this for real, do not make the cases up; it needs no implementation. People judge cases far better than generator code, and a wrong reference or a generator that only produces trivial inputs shows up here. Then, in the **same message**:
   - the questions, numbered, each with its options and your proposal first;
   - the defaults as a short list under "I will also assume, unless you object". Make this list complete and concrete, one case per line with its result: in trials about half of the unusual things a human wanted were caught here, not by the questions, and a default that is not listed cannot be objected to. Include limits and conventions you would normally not think to mention (length limits, which characters are separators, what an empty result looks like);
   - one closing line: "Reply `ok` to accept every proposal and approve the contract, or give the numbers you want changed."

   One reply from the human should be enough. Do not ask for approval in a separate round unless an answer changed something they have not seen. Wait for the reply.
5. **Fold each answer in** as an example or property, then delete the item from `OPEN.md` (questions and defaults alike; an accepted default is deleted too). Run `scripts/check_open.sh`; it must pass. Then, before freezing, check the draft against itself: every example must agree with the reference model (run the examples against the reference, not only against an implementation). An answer that changes a rule often leaves an older example stale, and a stale example frozen into the contract can only be fixed by asking the human to unlock it. If an answer raises a new point, apply the same sorting: only a new **question** goes back to the human.
6. **Approval.** `ok`, "approved" or "all as proposed" in reply to step 4 approves the contract with the answers folded in; so does a reply that only changes some numbers, unless the change is one you could not fold in without a new question. Then run `scripts/approved.sh approve <contract files>`. From then on those files are frozen. Without such a reply, do not freeze.
7. **Implement.** Run the tests. If you write examples in doc comments, wire them into the test run (the language skill says how) or leave them out: an example nobody runs goes stale and misleads. If the implementation fails the contract, fix the implementation. **Never weaken, edit or delete an approved contract file to make the build pass.** If you believe the contract is wrong, stop and tell the human why, with a concrete input.
8. **Check effects.** Run `scripts/effects.sh --declared <contract file> <implementation files>`. Any undeclared effect means either remove it or ask the human to extend the contract.
9. **Disagreement check.** Write a second implementation that passes the same contract but is deliberately different (another algorithm, or the other plausible reading of the request), in the scratch directory `.behest-scratch/` at the project root (add it to `.gitignore`; it is outside the test tree, so an ordinary test run does not pick it up). Where the language needs the file inside the test tree (Go, Rust), follow the language skill and put `scratch` in the file name. Compare the two with a property test over random inputs (templates are in the language skills). Each input where they differ is a missing example. Sort it as in "The rule": if an ordinary caller could send that input, it is a **question** (show both answers, ask which is right, add the answer to the contract as a new example, and repeat); if the input is exotic, keep the current behaviour and list the case in the final report under "not pinned" without asking. Draw the random inputs mostly from what ordinary callers send, so the disagreements you find are ones worth a question. Stop when no disagreement is found over about 1000 runs, or after two rounds that found nothing new. Then remove the scratch directory by its full path in one command (`rm -rf "/full/path/to/project/.behest-scratch"`, not `cd` followed by `rm`). If the removal is refused, leave it: it is git-ignored. Say in the report that it is still there.
10. **Mutation check.** Run `scripts/mutate.py --test "<command that runs the contract>" <implementation files>`. It makes one small change at a time to the implementation and reruns the contract. Each `SURVIVED` line is a change the contract does not notice. For each one decide: does the change alter behaviour for some input? If yes, that input is a missing example: handle it exactly as in step 9 (a question if ordinary, a line in the report if exotic). If no (the change makes no difference), say so in the report. Do not edit an approved contract yourself to kill a mutant.
11. **Report** briefly, under these headings and in this order, so reports can be compared. Leave a heading out only if it is empty.
    - **Your answers:** each question the human answered, with the case and the result.
    - **Defaults:** the assumptions the human saw and did not object to.
    - **Pinned without asking:** consequences of the answers that you had to decide and that are now in the contract. The human has not seen these; each one needs its case and result.
    - **Checks:** tier, tests run and passed, and for each check your tier includes, the result (mutants killed and survived, with the reason for each survivor).
    - **Not pinned:** behaviour the contract does not fix, and anything left behind (a scratch directory, doc examples that are not run).

    Do not end with new questions unless one is a real **question** by the rule above.

## Existing code

Use these steps when the human asks you to write a contract for code that already exists, to audit it, or to change it safely. The order is reversed: the code exists, so the contract first records what it does now, and the human then decides what it *should* do. Tiers apply as for new code; in the light tier the contract is an ordinary test file and nothing is frozen.

**Do not change the implementation before step E6**, not to fix a bug and not to tidy up. If you fix while you record, the contract describes the fixed code and the human never sees the old behaviour or decides on it.

E1. **Scope.** Say in one sentence which module or functions the contract covers. If the request covers a whole program, propose one module to start with. Do not edit or delete the existing tests in this phase.

E2. **Record the current behaviour** in a new contract file. Step 2 applies, with these differences:
   - Every example's expected result comes from **running the current code**, never from reading it and predicting.
   - Write the properties the code should satisfy and run them against the current code. A property that fails is not a mistake in the draft: its shrunk counterexample is a surprise for E3.
   - If you write a reference model, write it from what the code is meant to do (its name, its docs, how callers use it), not by copying the code. Run the agreement property against the current code: each input where they differ is a surprise.
   - Effects (standard and strict): start from `behest-effects: none` and run `scripts/effects.sh --declared <contract> <implementation files>`. Effects the code's purpose explains go into the effects line. Any other, such as a clock read in a parser or an ETS write in a function that looks pure, is a surprise.

E3. **Look for more surprises:** behaviour that contradicts the docs or the existing tests, similar inputs treated differently (`""` and `" "`), an error raised in one case and returned in another, and the usual edges (empty, zero, negative, very large, invalid). In the standard and strict tiers, run the mutation check (step 10) on the current code against the existing tests plus your draft. Survivors show what nothing pins down yet.

E4. **Record each point in `OPEN.md`** under the same two headings, stating the current behaviour:
   - `## Questions`: `- [ ] today <case> -> <current result>: keep, or <other result>?`, with your proposal first. The proposal may be "keep".
   - `## Defaults`: current behaviour you will keep without asking.

   Sort them as in "The rule", with one change: **when unsure, the default is to keep the current behaviour**, because callers may depend on it. Behaviour that loses or corrupts data, or breaks a documented promise, is always a question. If an existing test asserts a behaviour you are asking about, say so in the question.

E5. **Ask, fold in and freeze** as in steps 4 to 6: one message, with the current behaviour shown as cases. For each answer:
   - **Keep:** the example records the current result and passes.
   - **Fix:** the example records the wanted result and fails until E6. Mark it with a comment `fix: was <old result>`.

   Before freezing, run the contract against the current code: every example marked `fix:` must fail and every other one must pass. Then approve it. Freezing a failing contract is intended here: it is the specification of the fix.

E6. **Fix**, as a separate step and only what the human marked as a fix. Make the `fix:` examples pass while every other example stays green. If an existing test asserts the old behaviour of a case being fixed, update that test and list the change in the report; change no other existing test. If a fix would change a result the human chose to keep, stop and tell them, with the input. Removing an undeclared effect is also a fix. If nothing was marked as a fix, do not change the code.

E7. **Check and report** as in steps 8 to 11, as far as your tier calls for them. In the report, add the heading **Behaviour changed** right after **Your answers**: each case whose result is different now, with the old and new result, and each existing test you changed.

## Enforcement

- `scripts/approved.sh check` fails if any approved file changed. Run it before finishing and in CI.
- `hooks/block_approved_edits.sh` is a Claude Code `PreToolUse` hook that blocks `Edit` and `Write` on approved files and on the lock file. Setup is in `skills/README.md`.
- Never run `approved.sh approve` or `approved.sh unlock` unless the human explicitly told you to in this conversation.

## Be honest about limits

The disagreement check finds gaps that random inputs reach, and two implementations from the same model can share a blind spot. The effect scan is a grep heuristic. The mutation check only makes simple text changes, and counts mutants that no longer compile as killed. Say so in the report; do not claim the code is proven correct.

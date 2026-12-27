---
name: plan-slice
description: Write the plan for the next slice before any code is written
argument-hint: [what the slice delivers]
disable-model-invocation: true
---

Write a plan for this slice: $ARGUMENTS

1. Read `docs/spec.md`, the parts of `DECISIONS.md` this slice touches, and the
   code it builds on.
2. Write `docs/plans/NN-name.md`, where NN is the next free number:
   - Goal: one sentence, and which items of spec section 12 it makes pass.
   - Files: each file to add or change, in order.
   - Tests: the tests that prove the slice.
   - Risks: what could go wrong, and what the spec leaves open.
   - Not in this slice.
3. Look up every library API the plan uses in its own docs.
4. Do not write code. Stop and wait for approval.

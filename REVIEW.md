# Review

For `/code-review` and for a person reading a diff. Review in a fresh session,
not in the one that wrote the code.

## Always important

- The model gets a tool that changes a reservation, or a way around a proposal.
- A change runs without the exact yes, or a cancellation without the email
  click.
- A reservation is read or changed without the ownership check.
- A reply can claim a result that was not read back from the reservation
  system.
- Customer text, a phone number or an email reaches the model or a log
  unmasked.
- A write to the reservation system is retried without checking first.
- A secret in code, a test or a log.
- A code or token that does not come from `secrets`, or is compared with `==`.
- SQL built by joining strings.
- A tool call, API call or check that writes no `steps` row.
- The diff does something `docs/spec.md` does not say or the plan did not name.
- A dependency the plan did not name.
- A test that was deleted, skipped or weakened so that it passes.
- A field, parameter or abstraction that nothing uses yet.

## Also check

- Fees and times: the 48-hour edge, Turkey time against UTC, a started day.
- What happens on a timeout, a 5xx, a restart, and the same request twice.
- The Turkish and English texts say the same thing.

## Nits

At most five.

## Skip

- Formatting, import order and naming style. Ruff decides those.
- `uv.lock` and plans of finished slices.
- Missing comments.

## Report

For each finding: file and line, the rule it breaks, and an input that shows it.
If a finding comes up a second time, propose a line for `CLAUDE.md` or a test.

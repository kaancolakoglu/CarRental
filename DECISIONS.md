# Decisions

What we chose, what we rejected, and what it costs. The goal and the
assumptions about ACME Rent are in `docs/intent.md`.

## 1. Release scope

Build all five capabilities. Pilot one branch with lookup, cancellation, damage
reports and handover. Booking follows.

Build order: cancellation first, end to end, with the identity check, lookup and
handover it needs. Then the review of about 100 test conversations (decision 8).
Then damage reports, then booking.

- Rejected: cancellation only.
- Reason: ACME needs cancellations first, but a customer brings any of the five.
- Cost: less time for each capability.

## 2. Who is the customer

On web chat, the assistant sends a one-time code to the phone stored on the
reservation. If the customer cannot use that phone, the code goes to the stored
email. After three failures a human takes over. A code never goes to a contact
typed in the chat.

- Rejected: reservation number and surname, because anyone who saw the
  confirmation email knows both. Customer accounts, because the contract has
  none.
- Cost: ACME needs an SMS sender. Here a fake one stands in.

## 3. How a change is confirmed

Code writes a summary from the real reservation, and the customer says yes to
that exact action. Code then runs that action and nothing else.

A cancellation also needs a click on a link sent to the reservation's email:

- The link opens a page with a button. Opening it changes nothing, because mail
  scanners open links.
- It works once, expires, and covers one cancellation.
- On the click, code checks the reservation and the fee again. If the fee
  changed, the customer is asked again.
- A customer without access to that inbox goes to a human.

- Rejected: a chat "yes" alone for cancellations, because a wrong cancellation
  is the failure ACME cannot have again. An email link for every change,
  because it is slow, and bookings and damage reports are easier to undo.
- Cost: the most common task takes longer, and some customers will not finish.

## 4. When a human takes over

Even if the customer has confirmed, when:

- they ask for a person
- their identity cannot be proven
- someone is hurt
- they want a date change or dispute a fee
- we cannot tell whether a change happened

The handover goes to a waiting list in our own database. Each entry holds the
customer, whether they are verified, the reservation, the reason, and what was
already done. Agents can list the waiting entries and take one.

- Rejected: ACME's call center software, because we do not know what it is.
  Email, because two agents may answer the same customer.
- Cost: agents have one more place to check.

Outside working hours the entry waits, and the customer hears "after 08:00".
"Call 112" is said at any hour. The entry keeps the time of the request and the
fee at that time, because a free cancellation can run out during the night. ACME
decides what to do about it.

- Rejected: asking the customer to write again tomorrow, because then they
  explain everything twice.

## 5. When a change may or may not have happened

A timeout is neither success nor failure. The assistant says it is checking,
then looks:

- Cancellation: read the reservation again.
- Booking: search by phone before trying again.
- Damage report: the API cannot read one back, so send it again with our
  `action_id` in the description.

The log holds the exact error. The customer hears the state of the reservation
and what happens next.

- Rejected: a blind retry, because it can book twice.
- Reason for allowing a second damage report: a duplicate is annoying, a lost
  report is worse.
- Cost: the branch may see two reports with the same `action_id`. Our key cannot
  prevent that, because ACME's API does not check it.
- To ask ACME: accept an idempotency key on create, cancel and damage report.
  With it every write could simply be sent again, and this section would shrink
  to one line.

## 6. Following a request in the logs

- `conversation_id`: one per conversation.
- `trace_id`: one per incoming request.
- `action_id`: one per confirmed change. It is also the idempotency key, so a
  double click or a restart runs the change once.

Every step is stored in a `steps` table with these ids, whether it worked, and
the error.

A review page shows one conversation with its steps and the final reservation.
The reviewer marks pass or fail, the first step that went wrong, and a note. A
matrix on the same page counts the last step that worked against the first step
that broke, as a count and as a rate. It shows which tool calls fail.

- Rejected: Langfuse, because it adds ClickHouse, Redis and blob storage.
  Grafana and Phoenix, because each is one more container for a single page.
  Reading the JSON with `jq` or in a spreadsheet, because the chat, the steps
  and the reservation are not on one screen.
- Cost: a step can work and still be wrong, such as picking the wrong
  reservation. Only a test, the judge or a person can mark that.

## 7. Personal data

- The model gets an allowlist of reservation fields: id, dates, class, branch
  and price. It never gets the phone, email or name.
- Presidio, with patterns only, masks what customers type. Code puts the real
  value back when it calls the API. Plates are masked only in damage reports.
- Logs hold ids and masked text.

- Rejected: our own patterns, because Presidio already has Turkish ids and
  plates. An AI model for names, because it is heavy and still misses many.
- Known gap: a name typed in the chat reaches the model provider.

## 8. How we test the assistant

30 conversations written by hand, then 70 or more generated and approved by a
human. They come from three dimensions:

- Task: ask, cancel, damage, book, something we cannot do.
- Trouble: none, wrong person, system down, rule says no, changes mind.
- Message clarity: clear, details missing, ambiguous, several requests.

Language, mood and channel are spread across them. AI flags the combinations
that make no sense, and a human approves the list before any message is written.

Every check is yes or no. A failed conversation is counted once, under the first
thing that went wrong:

- Blocks go-live: wrong person, change without confirmation, false claim,
  personal data leak.
- Also counted: wrong fee or rule, misunderstood request, wrong handover, wrong
  language or asking twice. These four are guesses made before any conversation
  existed.

After the cancellation milestone, about 100 generated conversations are run and
read on the review page, at least the first 30 by a person. The notes are
grouped and counted, and those groups replace the guesses. The biggest group is
fixed first. A failure gets an automated check only if it keeps coming back.
After each later slice, 20 to 50 conversations are read again.

Go-live needs none of the first four and about 90% of tasks completed. An LLM
judge is used only where code cannot decide, and its TPR and TNR are measured
against human labels.

- Rejected: scores from 1 to 5, because nobody can act on a 3.
- Cost: 100 clean runs only show a failure rate below about 3%. So the four
  blocking failures are prevented in code, not only tested.

## 9. How we measure the pilot

- Solved without a human.
- Contacted again within 48 hours about the same thing.
- Cancellation email links completed.
- Damage reports where the branch had to ask again.

- Rejected: churn, because people rent rarely and leave for many reasons.

## 10. What the model does and what code does

The model leads the conversation: it understands the message, asks for missing
details, picks a tool and words the ordinary replies. It has no tool that
changes a reservation, only tools that propose a change.

Code decides who the customer is, which reservations can be reached, and what
the fee is. It writes the confirmation and result messages, runs the change, and
checks that it happened.

- Rejected: a model that calls ACME's API directly, because one confused id
  cancels the wrong reservation. Fixed steps with the model only reading the
  text, because the customer feels stuck with a robot.
- Reason: if the model is wrong or tricked, the worst it can do is propose a
  change that the real owner then has to confirm.
- Cost: two parts to keep in step, and fixed Turkish and English texts that
  sound more formal than the rest of the chat.

## 11. Stack

- **Python with FastAPI.** Presidio runs inside the app, and each message waits
  seconds for the model and for ACME, so the server has to handle many waiting
  requests at once. The `/docs` page lets anyone try the API.
- **Postgres.** Many small writes, and a lock on one conversation while the
  others continue. A customer can click the email button while sending a message.
- **Pydantic AI** runs the model loop. Our code sits in its tools and hooks:
  ownership, masking, and the `steps` log. The version is pinned.
- **pytest** for the rules, for the loop with a fake model, and for full
  conversations. A second agent plays the customer, and the test checks the
  state of the mock reservation system.
- **psycopg 3** with an async connection pool, on Python 3.14 and Postgres 18.
- **dbmate** applies the SQL files in `migrations/`. The assistant container
  runs it before it starts, and the tests run the same command. It comes as the
  `dbmate-bin` wheel, which holds dbmate's own release binary.
- **testcontainers** gives each test run its own Postgres, so `uv run pytest`
  is one command.
- **A package must be 7 days old** before uv installs it. `pyproject.toml`
  sets this, so the lockfile means the same on every machine.

- Rejected: Go, because Presidio would need its own service. Flask, because it
  handles one request at a time per worker. Django, because it is more than an
  API needs. Litestar, because its community is much smaller.
- Rejected: SQLite, because it locks everything on a write and stays on one
  machine. DuckDB, because it is built for a few large queries, not for many
  small changes. MongoDB, because the matrix query is harder there.
- Rejected: our own model loop, because Pydantic AI already has hooks for
  masking and logging, checks tool arguments, and includes a fake model.
  LangGraph, because our approval lives in code, not in a paused graph.
- Rejected: DeepEval and promptfoo, because they judge the text and our main
  check is the reservation. Pydantic Evals joins if the report gets hard to read.
- Rejected: our own migration runner, because we would have to maintain and
  defend it. yoyo, because its last release was in August 2024. Alembic,
  because it needs SQLAlchemy and we write plain SQL.
- Cost: Pydantic AI hides the loop and changes fast.
- Cost: `dbmate-bin` is repacked by a third party and `uv audit` cannot see
  inside the binary. The lockfile pins its hash.

## 12. Model

Claude Haiku 5.5. It is the cheapest Claude model and supports tool calls. The
model name is a setting, so another one can be tried without changing code.

- Rejected: Kimi and Grok, because their main models cost far more. Claude
  Sonnet, because it costs twenty times as much. It is the next step if Haiku
  fails the tests.
- Not compared: GPT-6 Luna, which has the same list price.
- Not proven yet: Haiku's Turkish. The 30 conversations written by hand decide.
- If ACME's lawyers do not allow a provider outside Turkey, an open model on a
  server in Turkey replaces it.

## 13. How we work with the coding agent

- One slice at a time. The agent writes `docs/plans/NN-name.md`, the plan is
  corrected and approved, then the agent implements it, runs the checks and
  stops. Commits are made by hand.
- Each slice is reviewed in a fresh session with `/code-review`, which follows
  `REVIEW.md`. A finding that comes up twice becomes a line in `CLAUDE.md` or a
  test.
- CI runs ruff, pytest, `uv audit` and a secret scan from the first slice.
- The agent cannot read `.env`.
- Every model call stores its tokens in `steps`.

- Rejected: typing every edit by hand, because it is too slow for 12 hours and
  the skill to practise is planning and review.
- Rejected: our own review command, because `/code-review` already reads
  `REVIEW.md`. An MCP server, RAG and sub-agent teams, because nothing in the
  case needs them. OpenTelemetry, because the `steps` table answers the same
  question.
- Cost: a review on every slice takes time.

## Left out

- Voice: after the text version works, tested with Pipecat evals.
- A live view for agents, scheduled messages.

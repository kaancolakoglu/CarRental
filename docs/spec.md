# Spec: customer assistant for ACME Rent

Status: draft. The goal is in `docs/intent.md`, the reasons are in `DECISIONS.md`.

## 1. Parts

```mermaid
flowchart LR
  C[Customer channel] --> A[assistant]
  A --> M[Claude Haiku 5.5]
  A --> R[mock: reservation system]
  A --> I[mock: SMS and email inbox]
  R -- webhook --> A
  A --> P[(Postgres)]
  H[Agent, engineer] --> A
```

`docker compose up` starts `assistant`, `mock` and `postgres`. The mock also
plays the SMS and email provider: its `/inbox` page shows the codes and links.

The assistant keeps no copy of a reservation. It reads the reservation system
again before every answer and every change.

## 2. API

| Method | Path | Purpose |
|---|---|---|
| POST | `/conversations` | Start one: `channel`, optional `phone` |
| POST | `/conversations/{id}/messages` | Send `text`, receive `reply` and `status` |
| GET | `/conversations/{id}` | Full history and status |
| GET, POST | `/cancel/{token}` | Page behind the email link, and its button |
| POST | `/webhooks/reservations` | Status updates from ACME |
| GET | `/handovers` | Waiting list |
| POST | `/handovers/{id}/take` | An agent takes one |
| GET | `/conversations/{id}/steps` | Every step of one conversation |
| GET | `/review` | Review page and the from-step to-step matrix |
| POST | `/conversations/{id}/label` | Store a review label |

The last five need an API key. A conversation is `open`, `waiting` for an agent,
or `with_agent`. Messages of one conversation are handled one at a time, and
conversations do not wait for each other.

## 3. Who the customer is

- WhatsApp: the channel's phone number is trusted.
- Web chat: a phone number is proven with a 6-digit code, valid for 10 minutes,
  three tries.
  - The customer gives a phone number, or a reservation number. For a
    reservation number, the code goes to the phone stored on it.
  - If they cannot use that phone, the code goes to the stored email and
    unlocks that one reservation.
- A proven phone unlocks only the reservations stored under it.
- The reply is the same whether or not a reservation exists: "If it matches, I
  have sent a code."
- A new booking on web chat also needs a proven phone. With a typo in it, the
  customer could never reach their own reservation again.

## 4. What the model can call

| Tool | What code does |
|---|---|
| `send_code`, `check_code` | Section 3 |
| `list_reservations` | Returns the unlocked ones: id, status, dates, class, branch, price |
| `check_availability` | Returns classes and daily rates |
| `propose_booking` | Checks, then shows a summary |
| `propose_cancellation` | Checks, then shows a summary |
| `propose_damage_report` | Checks, then shows a summary |
| `hand_over` | Section 9 |

No tool changes a reservation. The model's instructions hold the list of
branches, the current time in Turkey, and the cancellation policy.

Code writes every summary, result and refusal, in Turkish or English. Before a
reply from the model goes out, code checks it:

- Every reservation number and amount in it came from the reservation system.
- It says something was booked, cancelled or reported only if that is true.

If a check fails, the model writes the reply again. After a second failure the
customer gets a fixed text.

## 5. Changes

Every change is one row with an `action_id`:

`proposed` → `confirmed` → `running` → `done`, `failed` or `unknown`

- A proposal is confirmed only by a message that is exactly a yes, such as
  "evet", "onaylıyorum", "yes" or "yes please". Code compares the text; the
  model does not decide. Anything else goes to the model and confirms nothing.
- A new proposal replaces the old one. A proposal expires after 30 minutes.
- Only one request can move a change to `running`, so a double click runs once.

### Cancellation

1. Code checks that the reservation is unlocked, is `confirmed`, and that its
   pickup time is in the future. Otherwise it explains why not. If the pickup
   time has passed but the car was never picked up, a human takes over.
2. Fee: 0 TL up to and including 48 hours before pickup, one `daily_rate` after
   that. The summary shows it.
3. After the yes, a link goes to the reservation's email. It works once, for 30
   minutes.
4. The page shows the reservation, the fee and a button. On the click, code
   repeats steps 1 and 2. If the fee changed, the page shows the new fee and
   asks again.
5. Code cancels, reads the reservation back, and writes the result to the page,
   the chat and an email.

### Booking

1. The model collects branch, class, pickup, return, name, phone and email.
   Times are Turkey time and are sent as UTC. A started day counts as a full
   day.
2. The summary shows the price from the reservation system.
3. After the yes, code checks the price again. If it changed, it asks again.
4. Code creates the reservation and shows the number and total that came back.

### Damage report

1. First question: is anyone hurt? If so, the reply is "call 112" and a human
   takes over.
2. Only for an `active` reservation. Otherwise a human takes over.
3. The model collects what happened, which part of the car, when, where, whether
   the car can be driven, and the other driver's plate and the police report if
   there are any.
4. The contract has three fields for all of this, so everything goes into
   `description` as labelled lines, in Turkish, followed by the customer's own
   words and the `action_id`.
5. The customer gets the return branch's name and phone number.

## 6. When the reservation system is slow or fails

One client makes every call. It stays under 10 requests per second and waits 10
seconds for an answer.

| Call | Error answer (5xx) | No answer |
|---|---|---|
| Read | Try twice more | Try twice more |
| Cancel | Read, then cancel again if still `confirmed` | The same |
| Booking | Search by phone, then create once more if it is not there | Search for 15 seconds. Never create again; a human takes over |
| Damage report | Send again, twice at most | The same |

A booking is treated differently because it creates something new. An error
answer means the request is over, so code can look and then try once more. No
answer means the first request may still finish a moment later, and a second
request could then create a second reservation. So code only looks.

The assistant's own `action_id` stops the assistant from sending a change twice.
It cannot stop the reservation system from creating twice, because that API has
no idempotency key and treats every create as a new reservation.

- If the result is not known within 30 seconds, the customer hears: "Your
  request was sent, but the system has not confirmed it yet. Please do not count
  on it until I write again."
- A background check looks at every `running` or `unknown` change, also after a
  restart, and writes the result to the chat. After 10 minutes a human takes
  over.
- If the model does not answer, the customer gets a fixed text and a human takes
  over.

## 7. Webhooks

- An `event_id` that was seen before is ignored.
- An event is only a hint: code reads the reservation again and trusts that. So
  repeated, late or forged events do no harm.
- If the reservation is no longer `confirmed` and a cancellation is open for it,
  the proposal and its link stop working and the customer is told.

## 8. Personal data

- What the customer types is masked before the model or a log sees it: phone,
  email, national id, card, IBAN, and plates in a damage report. The model sees
  `<PHONE_1>`; code puts the real value back when it calls the API.
- The original text stays in Postgres, because the history needs it.
- Known gap: names typed in the chat are not masked.

## 9. Handover

When: the customer asks, identity fails three times, someone is hurt, a date
change or a fee dispute, an unknown result, or no access to the email inbox.

The agent sees: customer, proven or not, a phone number to call, the
reservation, the reason, what was already done, the time of the request, and the
cancellation fee at that time.

Agents work 08:00 to 22:00, Turkey time. Outside those hours:

- The customer hears that an agent will reach them after 08:00.
- If the car cannot be driven, they also get the branch's phone number, without
  a promise that anyone answers.
- The assistant still helps with other questions.
- If a free cancellation runs out before 08:00, the entry shows that the
  customer asked in time. The assistant promises nothing; ACME decides.

Once an agent takes the conversation, the assistant stops replying.

## 10. Following a conversation

Every step is one row: `conversation_id`, `trace_id`, `action_id`, step name,
worked or not, error, duration. Each tool call, API call, code check, email and
webhook is a step. A model call also stores its input and output tokens.

A trace is everything one incoming request caused. A message, a click on the
email button, a webhook and a background check each start a new trace. Every
response carries its id in the `X-Trace-Id` header, and the reply to a message
also has it as `trace_id`. One cancellation spans several traces, and its
`action_id` ties them together.

`/review` shows one conversation at a time: the messages, the steps with their
tool calls, and the reservation as it is now in the reservation system. The
reviewer stores a label: pass or fail, the first step that went wrong, and a
note. The page shows how far the reviewer is, such as "12 of 100", and moves on
with one key.

The same page has the matrix. For each failed conversation it counts the last
step that worked and the first that broke, as a count and as a rate. The first
broken step comes from the label, or from the first step that did not work. It
can be filtered by the test dimensions.

## 11. The mock

It follows ACME's contract, checks the API key, returns 429 above 10 requests per
second, and starts with example reservations in every status. Switches make it
slow, return 5xx, or do the work and then not answer. A branch change can be
simulated and sends its webhook twice.

## 12. Done means

These pass with the fake model, without an LLM:

1. The model proposes cancelling someone else's reservation. Nothing happens.
2. The model claims a cancellation that did not happen. The customer never sees
   the claim.
3. Opening the email link without pressing the button cancels nothing.
4. Pressing the button twice cancels once.
5. The free period ends between the summary and the click. The customer sees the
   new fee before anything is cancelled.
6. The mock creates a booking and does not answer. There is exactly one
   reservation, and the customer gets its number.
7. The app restarts while a cancellation is running. The customer gets the right
   result.
8. The branch picks up the car while a cancellation link is open. The link stops
   working.
9. The same webhook arrives twice. It counts once.
10. A phone number typed in the chat is in neither the model's input nor the
    logs.
11. Two customers write at the same time. Neither sees the other's data.
12. At 02:00 a customer asks for a human. The entry is in the list, and the reply
    says "after 08:00".

And with the real model: the three example conversations of the case, then the
100 test conversations at the level set in `DECISIONS.md`.

## 13. Order

1. Skeleton, identity and lookup, handover, cancellation.
2. The review page, then a review of about 100 generated conversations.
3. Damage report, then booking.
4. Webhooks, slow and failing reservation system, restart.

If time runs out, cut in this order: the matrix, the webhook, booking.

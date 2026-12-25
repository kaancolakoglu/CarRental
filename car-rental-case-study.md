# Software Engineer Case Study

## Project: AI Customer Assistant for a Car Rental Company

## Overview

Design and build an AI assistant that handles customer conversations for a car rental company. The assistant talks to customers over text, works with the company's reservation system, and hands the conversation to a human agent when needed.

You may use any programming language, framework and LLM provider. Using AI tools while building is encouraged.

## Business Context

ACME Rent is a car rental company with 14 branches across Turkey. Its call center receives around 2,000 customer contacts a day, in Turkish and English. Most of them are about an existing reservation, a new reservation, a cancellation or a damaged car. Human agents work between 08:00 and 22:00, Turkey time.

ACME Rent wants to go live with one branch first and then expand to the others. This is the message their operations director sent us after the first meeting:

> Our agents are overloaded, especially in the summer and before holidays. We want the assistant to handle as much as possible on its own, and customers should not feel that they are stuck with a robot.
>
> Cancellations take most of our time, so please start there. Last year one of our agents cancelled the wrong customer's reservation and the customer found out at the airport. We cannot have that again.
>
> Damage reports are also important. Today customers call, wait, and then have to explain everything a second time to the branch.
>
> Our IT team is small. They can give you access to the reservation API but they cannot change it for you.

## Functional Requirements

### 1. Conversation API

- Start a conversation, with the channel (`web_chat` or `whatsapp`) and, if known, the customer's phone number
- Send a customer message and receive the assistant's reply
- Retrieve a conversation with its full history and current status
- Support many conversations at the same time

The shape of this API is up to you.

### 2. Assistant Capabilities

The assistant should be able to:

- Answer questions about an existing reservation
- Check availability and create a reservation
- Cancel a reservation according to the cancellation policy
- Take a damage report and send it to the right branch
- Hand the conversation over to a human agent

The assistant replies in the language the customer uses. Reservation details may only be shared with, and changed by, the person the reservation belongs to.

### 3. Reservation System Integration

The assistant reads from and writes to ACME Rent's reservation system. You will not get access to the real system. Build a mock of it from the contract below and run it as a separate service.

### 4. Reliability

Designed by the candidate. Customers and branches act on what the assistant says and does, so what the assistant tells the customer should match what is in the reservation system.

### 5. Observability

When ACME Rent asks "what happened in this conversation?", an engineer should be able to answer. How you support this is up to you.

## Reservation System Contract

Base path: `/api/v1`. Requests carry an API key in the `X-Api-Key` header.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/branches` | List branches |
| GET | `/availability?branch_id=&pickup_at=&return_at=` | Available vehicle classes and daily rates |
| GET | `/reservations/{id}` | Get one reservation |
| GET | `/reservations?phone=` | Find reservations by phone number |
| POST | `/reservations` | Create a reservation |
| POST | `/reservations/{id}/cancel` | Cancel a reservation |
| POST | `/damage-reports` | Create a damage report for a reservation |

General notes from ACME Rent's IT team:

- Timestamps are ISO 8601 in UTC. Amounts are in Turkish lira.
- The limit is 10 requests per second.
- Most requests are answered in under a second. At busy hours responses can take much longer, and some requests fail with a 5xx error.

**Reservation**

```json
{
  "id": "R-48213",
  "status": "confirmed",
  "customer": {
    "full_name": "Elif Demir",
    "phone": "+905551234567",
    "email": "elif.demir@example.com"
  },
  "pickup_branch_id": "IST-SAW",
  "return_branch_id": "IST-SAW",
  "vehicle_class": "economy",
  "pickup_at": "2027-01-15T07:00:00Z",
  "return_at": "2027-01-18T07:00:00Z",
  "daily_rate": "1450.00",
  "total_amount": "4350.00",
  "created_at": "2026-12-20T14:32:10Z"
}
```

`status` is one of `confirmed`, `active`, `completed`, `cancelled`.

**Branch**

```json
{
  "id": "IST-SAW",
  "name": "Istanbul Sabiha Gokcen Airport",
  "city": "Istanbul",
  "phone": "+902165550100"
}
```

**Damage report request**

```json
{
  "reservation_id": "R-48213",
  "description": "Scratch on the rear left door",
  "drivable": true,
  "location": "Kadikoy, Istanbul"
}
```

**Status updates**

Branches also change reservations themselves. When that happens, the reservation system sends a `POST` request to a URL you provide. Each event is delivered at least once.

```json
{
  "event_id": "evt_9f31c2",
  "type": "reservation.updated",
  "reservation_id": "R-48213",
  "status": "active",
  "occurred_at": "2027-01-15T07:12:45Z"
}
```

Anything the contract does not cover is yours to define. Write your assumptions down.

## Cancellation Policy

- Free of charge until 48 hours before pickup
- One day's rental is charged for later cancellations
- A reservation cannot be cancelled after pickup

## Example Conversations

These show the expected outcome, not the exact wording.

**New reservation**

> **Customer:** Hi, I need a small car from Sabiha Gokcen, 15 to 18 January, pickup at 10 in the morning.
>
> **Assistant:** An economy car is available from 15 January 10:00 to 18 January 10:00 for 1,450 TL per day, 4,350 TL in total. Shall I book it?
>
> **Customer:** Yes please.

Expected: after collecting the details it needs, the assistant creates one reservation and gives the customer the reservation number.

**Cancellation**

> **Customer:** Rezervasyonumu iptal etmek istiyorum.

Expected: the assistant finds the right reservation, tells the customer whether there is a charge, and cancels it. The conversation is in Turkish.

**Damage**

> **Customer:** Someone hit the car while it was parked. What do I do now?

Expected: the assistant collects the details, creates a damage report, and the branch does not need to ask the customer the same questions again.

## Open Decisions

This specification is intentionally not exhaustive. How you handle ambiguity is part of the assignment. Among other things, we expect you to decide:

- What goes into the first release and what waits, given the operations director's message
- How the assistant establishes who it is talking to
- What the assistant may do on its own, and what needs a confirmation or a human
- When a conversation is handed over, what the human agent receives, and what happens outside working hours
- What the customer hears when the reservation system does not respond
- What the model is responsible for and what your code is responsible for
- Where conversation state lives and what happens to it after a restart
- Which model you use, and why
- How you measure whether the assistant is good enough to go live

There is no single right answer to these. We are interested in your reasoning.

## Bonus (Optional)

- Voice channel
- Live view for human agents who take over a conversation
- Scheduled messages, such as a pickup reminder
- Rollout plan from one branch to all 14
- CI pipeline

## Deliverables

1. **Source code:** Git repository with a clean commit history
2. **One-command setup:** `docker compose up` starts the assistant and the mock reservation system. LLM credentials are read from environment variables
3. **README.md:** setup instructions, architecture overview, API examples
4. **DECISIONS.md:** the decisions you made, the alternatives you considered, your assumptions, and what you left out
5. **Tests:** runnable with a single command, including a way to check the assistant's behavior in full conversations

## Evaluation

We will:

1. Run your project and talk to the assistant
2. Check the state of the reservation system after each conversation
3. Review your code for quality and structure
4. Read your decisions and assumptions
5. Ask you to walk us through your solution, as you would present it to the customer

You are expected to understand and explain every part of your submission, whether you wrote it by hand or with the help of an LLM.

## Timeline

Expected duration: 12 hours. A small, working solution with clear decisions is better than a large, unfinished one. If you run out of time, write down what you would do next.

If something is unclear, make a reasonable assumption, write it down and continue.

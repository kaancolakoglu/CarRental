# Intent: customer assistant for ACME Rent

Author: Kaan Colakoglu. Source: `car-rental-case-study.md`. Status: accepted.

## Problem

ACME Rent's call center gets about 2,000 customer contacts a day, in Turkish
and English. Agents are overloaded, most of all in summer and before holidays.

- Cancellations take most of their time. Last year an agent cancelled the
  wrong customer's reservation, and the customer found out at the airport.
- A customer with a damaged car calls, waits, and then explains everything
  again to the branch.

## Proposed outcome

Customers settle common requests by text, without waiting for an agent. The
assistant answers questions about a reservation, cancels it, takes a damage
report, books a new one, and hands over to a human.

It works when all of these are true:

- Through the assistant, only the owner of a reservation can see it or change
  it.
- What the assistant says happened is what the reservation system shows. It
  checks there before it reports success.
- Nothing changes until the customer has confirmed that exact change.
- The branch gets a complete damage report and asks nothing twice.
- A customer can ask for a human at any point. Outside working hours they are
  told when one will answer.

First release: one branch, with lookup, cancellation, damage reports and
handover. Booking is built now and goes live once those four prove safe.

Later, once the text version works: voice.

Not planned for now: a live view for agents, scheduled messages.

## Affected users and systems

- Customers, on web chat and WhatsApp.
- Call center agents, who receive the handovers.
- Branch staff, who receive the damage reports and also change reservations
  themselves.
- The reservation system, which stays the only source of truth.

## Constraints

- The reservation API cannot be changed. It allows 10 requests per second, can
  be slow at busy hours, and sometimes fails.
- That API has no way to edit a reservation, so a date or car change goes to a
  human.
- Cancellation is free until 48 hours before pickup, costs one day's rental
  after that, and is not possible after pickup.
- The assistant replies in the customer's language.
- Human agents work 08:00 to 22:00, Turkey time.
- 12 hours of work. The result starts with one command.

## Assumptions

Decided for this build. ACME Rent still has to confirm them before go-live.

- The first branch is Istanbul Sabiha Gokcen.
- The reservation system collects the late cancellation fee when it cancels.
- Customer messages may go to a model provider outside Turkey (KVKK), with only
  the personal data the conversation needs.
- Agents receive handovers in a waiting list in our own system, because the
  contract has no place for one.

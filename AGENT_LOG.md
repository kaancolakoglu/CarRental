# Agent log

Suggestions the coding agent made that were not taken. Newest last.

## 2026-12-27: migration runner (plan 01)

- **Suggested:** our own runner, about 20 lines, run at assistant start.
- **Chosen:** dbmate, installed through `dbmate-bin`.
- **Why not, in Kaan's words:** "isnt that a library for that makes more
  sense", and "I am not sure if that would be reliable if we write our own
  database migration".
- **What the agent got wrong on the way:**
  - It said yoyo would bring a second Postgres driver. yoyo supports
    psycopg 3.
  - It said uv could not install dbmate. The `dbmate-bin` wheel does that.
  - It listed checksums as something a library gives. Neither yoyo's nor
    dbmate's docs say so.
- **What settled it:** all three options were run against Postgres 18 and all
  three worked. So the choice was about who owns the code. dbmate is
  maintained, and its binary in the wheel is the same file as the official
  release.

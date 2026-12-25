# Next steps

What is in `main` runs and passes its tests. Step 2 belongs before the link is shared widely. The steps below are small on purpose: each one can be done alone, ends in
its own pull request and leaves `main` working. Stopping after any of them is fine.

**Version 1 is finished when** the city runs smoothly on a real phone and a real computer, steps 1 to 4 are done, and it is live at a public
link. Everything after that is extra.

| Step | Who | Done when |
| --- | --- | --- |
| 1. Try it on a phone and a computer. Note the device, what stutters, what looks wrong, and how the sound is (M turns it on) | A person | The notes are in a GitHub issue |
| 2. Choose a licence for the code, and have a neutral person read the texts about SpaceX and Colossus | A person | `LICENSE` exists, and the wording is approved |
| 3. Fix speed, if step 1 found it slow. Start with `src/render/quality.ts`; add `?bench` to the address to measure | Code | The devices of step 1 run smoothly |
| 4. Fix what step 1 found wrong, then the roof at Main and Beale and the low rails over Riverside Drive | Code and data | The entries are gone from [OPEN.md](OPEN.md) |
| 5. Small faults that need code only: the camera hint, the Sun Studio view, the lamps under the M Bridge, the zoo's parked cars | Code | As above |
| 6. More life: Beale Street late at night, crowds after Grizzlies games and on New Year's Eve | Code | As above |
| 7. A critical look at one district at a time. Downtown first | Code and data | Its name is gone from "Not reviewed" in OPEN.md |

## How to work on a step

1. Start a new session or branch from `main` and name one step only. For example: "Read docs/NEXT.md and docs/OPEN.md. Do step 5 only.
   Open a pull request when the checks pass, then stop."
2. Run `npm run lint`, `npm test` and `npm run build`. GitHub runs the same on every pull request.
3. Remove what was fixed from OPEN.md in the same pull request.

Steps marked "data" need the pipeline and its raw downloads (about 25 GB, see [pipeline/README.md](../pipeline/README.md)). These are not in
the repository and have to be fetched again, so do such fixes together. Steps marked "code" need nothing but `npm install`.

The unfinished traffic change (commit b227e7e) is in the history of pull request 1, not in `main`.

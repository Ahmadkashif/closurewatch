# Spec: closurewatch

## User
Someone who has to decide which private colleges to look at first: a state agency, a lender, a board member, or a company that sells to colleges.

## Acceptance criteria
1. **Outcome.** A college "leaves" when its federal number stops appearing in the yearly College Scorecard files and no college with the same name and state carries on. Losing one campus, getting a new number, or being taken over under the same name does not count.
2. **Honest timing.** Full figures arrive about two years late. A forecast from year Y covers colleges still open in Y + 2 and asks whether they are gone from the next three files. Training uses only outcomes already published by then.
3. **Held-out test.** Settings are tuned on early years. The test uses three later years whose outcomes do not overlap, against three simple rules, with a 95% interval.
4. **Reasons.** Each score splits exactly into the push from each figure.
5. **Ranking command.** `closurewatch rank` reads the public download and gives a CSV of colleges open now, with chance and main drivers. Colleges already marked closed are left out. Bad input gives a clear message and a non-zero exit code.
6. **Demo.** `closurewatch demo` works offline in under 60 seconds and writes one self-contained page. It shows recorded results and scores made-up colleges only.

## Out of scope
- Public colleges, for-profit colleges and two-year colleges.
- Saying why a college left, or telling a closure from a merger.
- Credit ratings, audited accounts and news.

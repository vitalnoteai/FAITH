# Question 12 brief · Who decides FAITH is ready

Status: answered 2026-12-23. You approved the two keys inside a much larger design: triage of everything FAITH finds, human attention as a limited resource, independent checks, manual capacity, and governance that FAITH mostly runs itself. Logged as Q12-A and D44 to D61. discovery/Q12-IMPACT.md walks through it. The text below is kept as it was asked.

## The decision

Who decides FAITH is ready to do a job on its own?

## Why it comes next

Your answer to Question 11 ties authority to demonstrated reliability. It says FAITH can ask for more authority and never grant it, and that its opinion of itself is never the final word. So somebody else has to look at the record and say yes. The answer doesn't say who, and nearly everything about the pilot waits on it: what FAITH does on the first day, how it earns more, who signs a restart after a problem, and who carries the responsibility.

## An example

FAITH has sent 500 signature requests for one agency. The records lead approved every one. Two went to a wrong fax number in the first week, and the last 400 were clean. She's tired of tapping yes and wants FAITH to do it alone.

Is 500 enough? At the usual 95 percent confidence:

| Clean results in a row | The real error rate could still be as high as |
|---|---|
| 100 | 1 in 34 |
| 500 | 1 in 167 |
| 1,000 | 1 in 334 |
| 3,000 | 1 in 1,002 |

A small agency might take years to reach 500. With enough customers, Vitalnote could see that many in a month.

## What the rules and your earlier work already say

- A paramedic can perform a skill only when educated, certified, licensed and credentialed. The first three come from outside. The last is the local medical director's decision (S169).
- Guidance from the Joint Commission and an AI coalition says the organization using a tool should review the vendor's testing and check it locally before use. It's voluntary, and it doesn't say who gives the final yes (S170).
- Version 0.4 already separates approvals: Vitalnote's owners approve the baseline and its safety, an independent reviewer approves the evidence, and the customer approves its own activation. No agent accepts its own work (DOC-24).
- URAC accredits organizations that build or use AI, and the Joint Commission certifies organizations. Neither signs off on a single task (S161, S163).
- Nobody can give FAITH more authority than they have (D33).

## Recommendation

**Two keys.**

1. **Vitalnote's key is a floor.** For each kind of action, Vitalnote sets the least proof it needs: passed in simulation, right while running silently, right under supervision, a working last check, a working stop and a manual way that's been practiced. Below that, the action can't run alone, even if a customer wants it to.
2. **The agency's key is a choice.** Once the floor is met, the person who holds that authority decides whether to turn it on, inside their own limits. They can ask for more proof, or never turn it on.

After a problem, coming back takes both keys again.

**Why.** Each side can see what the other can't. Vitalnote sees how FAITH fails across many agencies, and doesn't know that this doctor's office changed its fax number. The agency knows its offices, and a ten-person agency can't judge whether 500 is enough.

**What it costs.** Vitalnote takes on responsibility for the floor, which raises the question of who answers when something goes wrong (O47). Someone has to write a floor for every kind of action. Some customers will want to move faster than the floor allows.

## Alternatives

| Option | Why someone would choose it | What it costs |
|---|---|---|
| The agency decides alone | It's their license and their patients. It's the fastest, and Vitalnote stays out of their business | Most agencies can't judge the proof. One in a hurry could turn on something that isn't proven anywhere |
| An outside board decides for everyone, the way a region approves EMS protocols | The most believable. Nurses, billers, compliance and counsel with nothing to gain would set the bar | It doesn't exist yet. It costs money and moves slowly, and the pilot would wait or run with a person approving everything |
| Set the bar ahead of time and let the record open the door | The least meetings. Someone signs once: after 500 in a row with none wrong, FAITH goes alone | Nobody looks on the day it changes. The person who signed may be gone by then, and it sits close to FAITH granting itself authority |

## What each answer changes

- **Recommended.** PRP-11 and HH-212 are settled. The next step is a floor for each kind of action, starting with the ones in registers/ACTION-CATALOG.csv that could run alone.
- **Agency alone.** Vitalnote publishes the record and can't block anything. The warning about authority running ahead of proof (WM-55) becomes the main protection.
- **Outside board.** Someone has to recruit it, pay for it and keep it independent. Every action starts with a person approving.
- **Bar set ahead of time.** The stop triggers have to be much tighter, and somebody has to be told the day the door opens.

## Where it reaches in the product

- **Permission records** hold both keys, with dates (specs/12).
- **FAITH's own twin** shows proof beside permission (specs/13).
- **Pilot.** What runs alone on day one (O18).
- **Contract and insurance.** Who's answerable for which key (O47).
- **Outside checks.** Whether the reviewer in O39 looks at Vitalnote's floors too.

## What it opens next

- How much proof each kind of action needs.
- Who answers when an automatic action goes wrong (O47).
- Which actions go first (O11).

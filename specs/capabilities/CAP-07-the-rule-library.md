# CAP-07 The rule library

First draft, checkpoint 0015. This is row CAP-07 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Holds every rule that applies to this agency, with its exact text, kind, place, dates, versions and tests, and says which one governs a given patient on a given day.

**Carries** HH-017, HH-039, HH-346, HH-348. **Also serves** HH-014, HH-110, HH-116.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Rule text: federal law, CMS guidance, state law (DAT-26) | Verified | Federal text is public. State rules have to be collected one state at a time. |
| Accreditation and professional standards (DAT-27) | Unavailable | Many are licensed. Vitalnote holds no license today. |
| Medicare rates, payment grouper and value-based purchasing files (DAT-24) | Verified | Public, dated and downloadable. |
| OASIS specifications and the CMS validation tool (DAT-25) | Verified | Public and final for version E2. |
| Policies, organization chart, delegated authority and ownership (DAT-32) | Inferred | Required by rule in some form. Quality varies. |
| Payer contracts, rates and rules (DAT-23) | Inferred | Every agency has them somewhere, often on paper. |

**3. Integrations.** Federal and state rule sites, CMS manuals, payer documents and the agency's own policies.

**4. Permissions.** Vitalnote's clinical and compliance reviewers approve shared rules. The agency approves its own policies. Counsel settles a disputed meaning.

**5. Data contracts.** Gives out Rules: exact words and citation, kind (one of eight), who and where it covers, start and end dates, version, who read it and when, tests, and what it conflicts with.

**6. Processing logic**

1. Save the source text and its fingerprint.
2. Write the rule in a form software can check.
3. Mark what's unclear.
4. Test it on both sides of each date and limit.
5. Choose by patient, payer, state, setting and service date.
6. When two rules collide, apply the stricter one where both can be met, and send the rest to review.

**7. Dependencies.** Has to exist first: Evidence and protected history (CAP-03). From outside: qualified clinical, coding, compliance and statistics reviewers (DEP11); licensed code sets and standards (DEP16); counsel for employment, antitrust, research, device and compliance questions (DEP22). Build layer 3 of 10.

**8. Validation.** Two qualified people read each rule separately. Test cases sit on both sides of every date and limit. An outside expert checks a sample.

**9. Decision boundaries.** FAITH may: pick the rule that fits and show why. FAITH never does this: invent a rule, stretch one to fit, or present habit or advice as law.

**10. Failure conditions.** An old version keeps running. A state exception gets missed. A summary gets treated as the rule itself.

**11. User experience.** The rule in plain words, the exact text under it, its kind, its dates and who approved the reading.

**12. Exceptions.** Two states in one visit area, a payer stricter than Medicare, a court order that pauses a rule, and guidance that conflicts with the regulation.

**13. Monitoring.** Rules waiting for review (M11.06), assessment version mismatches (M16.03) and duties the rules missed (M14.08).

**14. Security.** Only named reviewers can release a shared rule, and it takes two of them.

**15. Auditability.** Text, reading, reviewer, tests and every version, kept for good.

**16. Recovery.** Go back to the last good version and recheck everything the bad one touched.

**17. Acceptance tests.** The tests for HH-017, HH-039, HH-346, HH-348 in registers/REQUIREMENTS.csv, and this one: One visit on December 31 and one on January 1, with a rule change between them. Each has to use its own version.

## What it needs to see

| | |
|---|---|
| The least it can work with | The rules themselves (DAT-26) |
| What full strength takes | Medicare's rate files (DAT-24); OASIS specifications (DAT-25); policies and the organization chart (DAT-32) |
| Other places to look | The Medicare contractor's bulletins, the payer's manual and counsel. |
| How late is too late | A rule has to be in before the day it takes effect. |
| How the information gets checked | The official text, read by a qualified person before it runs. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote's reviewers for shared rules. The agency's compliance lead for local ones. |
| What has to stay true | The source text hasn't changed and the reviewer's approval hasn't expired. |
| When a person steps in | The meaning is uncertain, two rules collide, or a rule is new. |
| When it's cut back or stopped | A rule is found to be wrong or withdrawn. Everything that used it holds. |
| What happens to unfinished work | Open decisions under a paused rule wait for a named reviewer. |
| Who can change, take back or restore it | The reviewers, by the same two-person step. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Choosing the right rule for thousands of made-up patients, dates and states. |
| A real agency | The agency's own policies. |
| Access someone has to grant | Licensed accreditation text. |
| Independent validation | An outside compliance review of a sample. |
| A licensed or qualified professional | Counsel and clinical reviewers for every reading. |

## Where it stands

- Open decisions: O05, O22, O28, O31. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: licensed accreditation text.
- Earlier work it carries: REQ-031, REQ-032, REQ-033, REQ-034, REQ-035, REQ-036, REQ-037, REQ-065, REQ-090, REQ-119, REQ-135, DOC-06, DOC-20, Ed4-G04, Ed4-G05.
- Built, simulated or approved: no.

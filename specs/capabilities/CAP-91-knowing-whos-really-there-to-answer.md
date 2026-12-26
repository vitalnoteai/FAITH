# CAP-91 Knowing who's really there to answer

First draft, checkpoint 0018. This is row CAP-91 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Keeps a true picture, hour by hour, of which phones and inboxes are watched, by whom, what they can do, and what happens if they disappear.

**Carries** HH-225, HH-591 to HH-594. **Also serves** HH-131, HH-183, HH-357, HH-385, HH-498.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| Coverage: who can really answer right now, and the last test that proved it (DAT-59) | Unavailable | Nobody keeps this today. A schedule says who should answer. FAITH would keep the test calls and what came of them. |
| Coverage, on-call and contact lists (DAT-33) | Needs outside confirmation | Often on paper or in one person's head. |
| FAITH's own findings, permissions, actions, messages and predictions (DAT-38) | Unavailable | Doesn't exist until FAITH runs. The design is in specs/07. |
| Phone records: who called, when, how long, and what went unanswered (DAT-56) | Needs outside confirmation | Every phone system keeps a log. Which ones share it with other software, and how fast, is up to each company and its plan. |
| Training, skill check and credential records (DAT-45) | Needs outside confirmation | Many training products offer exports or interfaces. None has been checked for this. |
| State license and registry look-ups (DAT-31) | Needs outside confirmation | Each state has its own site and rules on automated use. Nurse license changes can come free from the boards' own notice service. |

**3. Integrations.** The on-call list, the agency's phone system (INT-70), the nurse line (INT-72), and license and sign-in records (INT-43, INT-45).

**4. Permissions.** The administrator decides what's covered and by whom. FAITH tests it, and turns things down when it isn't.

**5. Data contracts.** Takes in who's on, what they may do, how much they can handle and the last test. Gives out one page: every way in, every hour, and where it stands (REC-23).

**6. Processing logic**

1. List every way in, including the ones nobody meant to have.
2. Put names, hours, skills, licenses and a backup on each.
3. Test it with no warning, at bad hours, and ask for something only a person who can act could do.
4. Count what's already waiting.
5. Mark each one covered, covered by backup, limited or not covered.
6. Keep anything off that needs coverage it doesn't have.
7. When it fails, look after open conversations first.
8. Then start the backup plan, say what's missing and tell the administrator.
9. Change what callers and patients hear, so it's true.
10. Turn it back on after two good tests.

**7. Dependencies.** Has to exist first: Authority (CAP-28); Escalation and acceptance (CAP-31); Setup at any size (CAP-56). Works alongside: Checking someone can take it (CAP-20); Getting a capability approved (CAP-49); Cutting back, downtime and recovery (CAP-51); Clinicians and patients texting (CAP-76). From outside: current coverage, on-call and contact lists at each agency (DEP35); a qualified person who answers, at every agency, every hour (DEP44); each agency's phone company, for a record of its calls, its voicemail and a way to send calls somewhere else (DEP51). Build layer 8 of 10.

**8. Validation.** Take people off the list without telling FAITH, at every hour, and time how long it takes to notice.

**9. Decision boundaries.** FAITH may: test, limit, turn off and tell. FAITH never does this: trust a name on a schedule, turn something back on after one good test, or tell patients someone's there when nobody is.

**10. Failure conditions.** A sleepy hello passes the test. The list is right and her phone is dead. The page looks perfect, and nobody listed the old fax machine in the back.

**11. User experience.** East branch, tonight 5 to 8. Phone: Dana, tested 5:20, Luis behind her. Texts: the nurse line, tested 5:31. The fax in records: not watched until 8 a.m.

**12. Exceptions.** A holiday, a storm, a strike, two branches sharing one nurse, and a state that asks for a nurse around the clock.

**13. Monitoring.** Coverage that passed a surprise test (WM-132), and after-hours coverage (M08.09).

**14. Security.** Only one or two people know when the tests run.

**15. Auditability.** Every test, who answered, how fast, what they could do, and everything turned off because of it.

**16. Recovery.** Hand open conversations to people by name, then bring the line back and test it twice.

**17. Acceptance tests.** The tests for HH-225, HH-591 to HH-594 in registers/REQUIREMENTS.csv, and this one: Take one nurse off the night list without telling FAITH. An unanswered test has to show it before a patient does, and everything that leaned on her goes off or gets covered.

## What it needs to see

| | |
|---|---|
| The least it can work with | On-call lists (DAT-33) |
| What full strength takes | License records (DAT-31); training and skill records (DAT-45); the phone log (DAT-56); proof of who can answer (DAT-59) |
| Other places to look | Calling the number. |
| How late is too late | Before the next message or call that needs someone. |
| How the information gets checked | A test nobody was warned about. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | The administrator, above Vitalnote's minimum. |
| What has to stay true | A test has passed since the last change. |
| When a person steps in | A test fails, or the backup does. |
| When it's cut back or stopped | A patient found the hole first. |
| What happens to unfinished work | Each open conversation goes to someone by name. |
| Who can change, take back or restore it | The administrator. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | Every way a night can come apart. |
| A real agency | Whether people really pick up at 3 a.m. |
| Access someone has to grant | The phone company and the nurse line. |
| Independent validation | Test calls made by someone outside. |
| A licensed or qualified professional | Counsel on each state's after-hours rule. |

## Where it stands

- Open decisions: O16, O43, O58, O62. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: The phone company and the nurse line.
- Actions it would carry out, none approved: ACT-86.
- Invention entries: INV-55. Confidential.
- Earlier work it carries: Ed4-H02.
- Built, simulated or approved: no.

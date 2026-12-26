# CAP-62 The connector framework

First draft, checkpoint 0015. This is row CAP-62 of registers/CAPABILITIES.csv, written out. If the two ever differ, the register governs. It isn't permission to build. Numbers in the examples are made up.

Gives every connection the same parts, so one can be built, tested, turned on, watched, updated, walled off, replaced or retired without touching anything else.

**Carries** HH-413, HH-416 to HH-419, HH-462, HH-463. **Also serves** HH-411, HH-412, HH-454, HH-457, HH-467.

## The seventeen parts

**1 and 2. Source data, and whether we can get it**

| Source | What we can say | What we know |
|---|---|---|
| The simulated agency (DAT-41) | Unavailable | Has to be built. CMS synthetic claims give a shape and little home health detail. |
| Status pages, change notices and outage updates from connected systems (DAT-47) | Inferred | Vendors post them on their own terms and timing. WellSky did during its December 2026 outage. |
| The agency's contracts with its vendors, and interface terms (DAT-48) | Needs outside confirmation | Each agency holds its own. One Homecare Homebase contract from 2014 is public, and so are the outside developer terms of four chart companies. |

**3. Integrations.** Every connection runs inside this layer. It reaches nothing by itself.

**4. Permissions.** Vitalnote approves a connector for use. Each agency turns on each ability separately. No ability gets turned on because the one beside it works.

**5. Data contracts.** Takes in a definition with thirty facts, twenty-two of them yours (registers/CONNECTOR-DEFINITION.csv). Gives out Connection records, with a state for every ability.

**6. Processing logic**

1. Write the definition from a real document, and mark each unknown part unknown.
2. Build against the definition.
3. Test it against a labeled stand-in.
4. Test it in the vendor's own practice system, once you've approved asking.
5. Prove it with real records at one agency.
6. Turn on one ability at a time.
7. Compare every delivery with the definition.
8. Step back to the last good version when something changes.

**7. Dependencies.** Has to exist first: Privacy, security and walls between customers (CAP-53); The simulated agency (CAP-60); One picture of health care (CAP-63). From outside: licensed code sets and standards (DEP16); practice systems and developer documents from each vendor (DEP39); people who look after connections every day (DEP42). Build layer 4 of 10.

**8. Validation.** Twenty-three tests, each tied to the state it unlocks (registers/CONNECTOR-TESTS.csv). One of them swaps a connector overnight and checks that nothing else was edited.

**9. Decision boundaries.** FAITH may: try again, step back to the last good version, and stop one connector. FAITH never does this: invent a field or an address, call a stand-in real, or let one working ability vouch for another.

**10. Failure conditions.** A vendor renames a field on a Friday. A test passes because the stand-in was built from the same wrong guess. An old version never gets retired.

**11. User experience.** One card for each connector: what it can do, the state of each ability, the document it was built from and what changed last.

**12. Exceptions.** A vendor with no documents, two versions running at once, a vendor that gets bought, and a standard with local twists.

**13. Monitoring.** Fields promised and fields that arrive (WM-87), interface health (M12.01) and days to approve a changed interface (M11.12).

**14. Security.** Each connector runs alone with its own key, and can reach only its own vendor.

**15. Auditability.** Every version, who tested it, against which document, and every time it was stopped.

**16. Recovery.** The last good version comes back. Then the gap gets filled and counted.

**17. Acceptance tests.** The tests for HH-413, HH-416 to HH-419, HH-462, HH-463 in registers/REQUIREMENTS.csv, and this one: Rename one field and quietly change what another one means. FAITH has to catch both, stop only that connector and name every answer it touched.

## What it needs to see

| | |
|---|---|
| The least it can work with | The simulated agency (DAT-41) |
| What full strength takes | Vendor notices (DAT-47); vendor contracts (DAT-48) |
| Other places to look | Public specifications, the agency's contact at the vendor, and what really arrives. |
| How late is too late | The day a vendor posts a change. |
| How the information gets checked | A test against the written definition, by someone who didn't write it. |

It holds at full strength under all six information conditions (HH-470), because it runs on FAITH's own records, public files or the agency's own papers. That's worked out on paper, and nothing has been run.

## Before anyone turns it on

Your eleven facts (HH-368). Five are above: what it may do (9), what proves competence (8), what information it needs (1), how it could fail (10) and how it's measured (13). These are the other six.

| Fact | Draft |
|---|---|
| Who can authorize it | Vitalnote for the connector, and the agency for turning it on. The vendor too, where its program requires a yes. |
| What has to stay true | The document it was built from is still current, and its tests still pass. |
| When a person steps in | A vendor changes its terms, a test fails and nobody can say why, or a field's meaning is in doubt. |
| When it's cut back or stopped | A test fails, the vendor moves to a version it doesn't support, or its key may have leaked. |
| What happens to unfinished work | Records wait in order. Actions waiting to go out get listed for a person. |
| Who can change, take back or restore it | The integration owner, with someone who didn't write the connector. The agency for its own switches. |

## What simulation can show, and what it can't

| Kind of proof | What it covers |
|---|---|
| Simulation | The framework itself, every test, and connectors running against labeled stand-ins. |
| A real agency | Real field contents and real habits on each chart. |
| Access someone has to grant | Vendor documents and practice systems. |
| Independent validation | A reviewer who tries to break one. |
| A licensed or qualified professional | Counsel on each vendor's terms and licenses. |

## Where it stands

- Open decisions: O15, O21, O55. Titles are in discovery/OPEN-ISSUES.md.
- A fifth state, waiting for authorization, shows at a real agency until someone says yes. Here that means: vendor documents and practice systems.
- Earlier work it carries: REQ-006, REQ-071, REQ-072, REQ-073, DOC-05, Ed4-I01, Ed4-I02.
- Built, simulated or approved: no.

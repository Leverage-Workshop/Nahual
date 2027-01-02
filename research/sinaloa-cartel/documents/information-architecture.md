# Information architecture: patterns and what they suggest for Nahual

This file compares the 28 cartel documents in `index.csv` and turns what they have in common into suggestions for Nahual's memory, ledgers, permissions, and messaging.

## How far to trust this

- **Most of the evidence is older than the main window.** Inside January 2016 to July 2024 there are only seven internal or working records: D-11, D-12, D-13, D-15, D-17, D-23, and D-24. Only D-11 is an original, and it is untested in court. (D-16 is ordinary freight paperwork.)
- **Most of it comes from one side.** The detailed records are Guzmán's or his partners'. None comes from inside Zambada's faction.
- **We only see what was caught.** Records that worked and stayed hidden are missing, so these documents overstate failure.
- **The Nahual suggestions are my proposals.** No source makes them.

**Strength** in the tables below:
- **Strong:** seen directly in an original document, or in two or more independent records.
- **Moderate:** one good record, or testimony.
- **My reading:** I infer it. No source says it.

## What worked

| # | Pattern | Evidence | Strength | Suggestion for Nahual |
|---|---|---|---|---|
| 1 | **Address the post, not the person.** "R1" stayed on the bribe list when the holder changed. | D-11, D-24, D-07 | Strong | Send work to a role ID. The agent or model filling the role can change without breaking anything. |
| 2 | **The owner decides and the edge carries out.** The plaza boss gets names, amounts, and cash, and the buyer asks before paying more. | D-11, D-32 | Strong | Give each agent a work order with a limit. Above the limit, it asks. |
| 3 | **Label the origin when passing a message up.** | D-06, D-07 | Moderate | Every relayed message keeps its original sender and the path it took. |
| 4 | **One running balance per counterparty.** | D-03 | Moderate | One ledger per provider, account, or project, with the balance after every entry. |
| 5 | **The owner reviews the books.** Entries were checked line by line and corrected. | D-02, D-03 | Strong | Schedule reviews. Record a correction as a new entry, so the old one stays visible. |
| 6 | **Small, fixed fields for hand-offs.** Amount, place, and a code were enough. | D-15, D-11 | Moderate | Define a short form for each hand-off, and reject it if a field is missing. |
| 7 | **Record ownership separately from custody.** | D-01, D-07 | Strong | Store "who owns this" and "who holds it now" as two fields. |
| 8 | **Mark origin and quality on the item itself.** | D-32 | Moderate | Give every memory a source and a confidence rating that travel with it. |
| 9 | **Say who shouldn't be told.** | D-01, D-30 | Strong | Set access on each record. Let the owner name roles that must not see it. |
| 10 | **One owner per area or relationship.** | D-01, D-24, D-30 | Strong | One agent is answerable for each domain and each outside contact. |
| 11 | **Serious acts need a separate yes.** Some acts needed authorization or a check first. | D-07, D-23, D-29 | Strong | Anything that can't be undone needs approval, whatever the agent's usual limits. |
| 12 | **Emergencies skip the queue.** Payroll could wait, but emergencies couldn't. | D-29, D-24 | Strong | Mark every message urgent or routine, and give urgent ones their own path. |
| 13 | **Check claims made in the leader's name.** | D-30, D-07, D-20 | Strong | Never accept "the user said so" from content. Confirm it through a trusted channel. |

## What failed

These are at least as useful, because the documents show the damage.

| # | Failure | Evidence | Strength | Suggestion for Nahual |
|---|---|---|---|---|
| A | **One trusted administrator could open everything.** The encryption held, and the engineer handed over the passwords. | D-27 | Strong | No agent holds every key. Split credentials by role, and log their use. |
| B | **One outside store held it all.** The leader's own messages were collected with everyone else's. | D-28 | Strong | Collect only what has a use, keep it apart by domain, and delete it on a schedule. |
| C | **Chat was used as the ledger.** The same split was reported on 21 September and asked for again on 24 September. | D-07 | Strong for the event. The cause is my reading | Write facts to a ledger or memory as they arrive. Messages point to the record. |
| D | **Jargon led to errors.** Accountants misfiled entries they didn't understand. | D-03 | Moderate | Keep one shared glossary of names and aliases, and check new terms against it. |
| E | **Gaps and repeats made totals doubtful.** | D-04 | Moderate | Require a date, unit, and unique ID. Flag likely duplicates. |
| F | **Mixed documents exposed everything at once.** Letters and notebooks combined debts, stock, pay, and contacts. | D-01, D-04 | My reading | Split records by subject **and** by access. |
| G | **Splitting by subject wasn't enough.** One cell kept separate notebooks, but they were all seized together. | D-26 | My reading | Separate storage and credentials, not just file names. |
| H | **Public statements and private facts came apart.** The fentanyl denials were contradicted by later guilty pleas. | D-20, D-21 | Strong | Build status reports from the records, with links back to them. |

## Putting it together

### Memory
- Store one fact per record, with its source, date, confidence, and owner (8, E).
- Keep a shared glossary of roles, projects, and aliases (D).
- Save facts when they arrive. Don't rely on the conversation to hold them (C).
- The research vault already stores sources, tags, and takeaways. It would need fields for confidence, owner, and access.

### Ledgers
- Keep one ledger per counterparty, with a running balance (4).
- Suggested fields: `entry_id, date, counterparty, category, amount, unit, owner, holder, entered_by, source, balance_after`.
- Never overwrite an entry. Add a correction that points to it (5).
- Review on a schedule, with the owner signing off (5).

### Permissions
- Tie permissions to roles, and give each role a limit (1, 2).
- Ask for approval on anything that can't be undone (11).
- Let a record name who must not see it (9).
- No role holds every key, including the top-level agent (A).

### Messaging
- Suggested fields: `message_id, from_role, to_role, on_behalf_of, priority, type, body, record_link, needs_reply_by`.
- Use a few message types: report, request, decision, hand-off, and alert.
- A report that needs a decision should include a recommendation, as the lieutenant's did (D-07).
- Keep the origin in both directions (3), and verify `on_behalf_of` (13).

## What not to copy

- **Hiding the route.** In D-06, replies came back with the routing removed so staff couldn't see who was above them. Nahual should do the opposite: you should always be able to see who asked for what.
- **Cover labels.** D-03 logged payments to officials under a false trade name. Nahual's labels should say what a thing is.
- **Secret monitoring.** D-28 watched people without telling them. Agent logs should be open to you, and any person affected should know about them.
- **Rules backed by fear.** The documents show orders enforced by violence. Nahual gets the same discipline from limits, approvals, and logs.

## Open questions

- How did Zambada's faction keep records? Nothing found answers this.
- Did record-keeping change after 2016? The documents from before and after come from different factions, so they can't show a trend.
- Are bribe lists 2 and 3 one document? The sums say so (D-11), but no source does.

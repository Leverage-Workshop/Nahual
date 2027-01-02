# Sinaloa Cartel Org Research: To-Do

**Status:** All phases (0 to 4) are done. 102 sources saved. What's still open is under Gaps.
**Last updated:** 2027-01-01

## Why we're doing this

Nahual is a personal AI OS built from first principles. This research maps how a large, distributed, adversarial organization divides work, delegates authority, moves information, and survives losing people. Those patterns will inform how Nahual's agents are structured.

The output is a sourced, historical study of the organization, plus agent designs that borrow its **structure**.

## Scope

| | |
|---|---|
| **Main window** | January 2016 (Guzmán's last capture) to July 25, 2024 (Zambada's arrest) |
| **Earlier evidence** | Allowed when it explains a role, route, or document type. Tag it `pre-window`. Much of the detailed trial testimony describes years before 2016. |
| **After July 2024** | Only court records and reporting that look back at the main window |
| **Languages** | English and Spanish |

**Open debate to capture, not settle:** the US government calls Zambada the cartel's sole top leader after January 2016. Other sources may describe a looser federation with semi-independent factions, including Guzmán's sons (the Chapitos). Record both views, and don't force everything into one clean hierarchy.

## Ground rules

1. **Cite every claim.** Use a source ID from `sources.csv`, with a page or paragraph number where there is one.
2. **Rate confidence.** `high`: court finding, guilty plea, or several independent sources. `medium`: sworn testimony, or one strong source. `low`: allegation, anonymous source, or inference.
3. **Keep allegation and proof separate.** Indictments are allegations. Cooperating witnesses had incentives.
4. **Never invent.** If something can't be found, log it under Gaps. Never present a reconstruction as an original document.
5. **Roles, not people.** Name someone only when a source needs it, such as a case name or a convicted defendant. Leave out victims, witnesses' personal details, and private individuals.
6. **History, not a how-to.** Keep routes at the level of cities, highways, ports, and official crossings. Leave out concealment and detection-avoidance methods, drug production, and any judgment about what would work today.
7. **Public sources only.** Use published reporting about leaked material, not the raw leaks. Ask before paying for anything, including PACER.

## Deliverables

### 1. Org chart by role

- [x] `roles.csv`: `role_id, title, spanish_term, function, tier, faction, reports_to, relationship_type, period, confidence, source_ids`
  - `relationship_type` is one of `commands`, `pays`, `contracts`, `allied`, because not every link is a boss and a subordinate
  - One row per **link**, so a role can have several rows. `faction` is `Zambada`, `Chapitos`, `shared`, or `Guzmán/federation` (before 2016)
  - `reports_to` is a `role_id` in the same faction, or `role_id@faction` in another. `confidence` rates the link
- [x] `roles/<role_id>.md`: one file per role, in two parts
  - **Documented role:** responsibilities, who it reports to, what information it receives and sends, what it can decide alone, what it escalates, how it's replaced, and sources
  - **Agent translation:** written with the `structured-agent-instructions` skill (Identity, Mission, Methodology, Boundaries, Examples) for the role's **lawful Nahual counterpart**
- [x] `org-chart.html`: interactive chart generated from `roles.csv`. After editing the CSV, run `python3 build_org_chart.py`

Example translations:

| Documented role | Nahual counterpart |
|---|---|
| Border lookout | Monitoring and alerting agent |
| Plaza boss | Regional or domain orchestrator |
| Regional security chief | Security and access-control agent |
| Transport coordinator | Workflow and logistics agent |
| Accountant | Budget and ledger agent |

Roles that exist only to do harm, such as hitman, get the documented part and a note saying "no direct counterpart".

### 2. Routes

- [x] `routes.csv`: `route_id, name, origin, destination, mode, cargo_type, period, controlling_faction, status_in_sources, confidence, source_ids`
- [x] `waypoints.csv`: `route_id, sequence, place, type, function, roles_present, controlling_group, payoff_recipient, payoff_purpose, payoff_amount, proof_level, period, confidence, source_ids`
  - `payoff_recipient` is the institution and rank that sources say **was** paid, such as "state police commander"
  - `proof_level` is one of `convicted`, `pleaded`, `testified`, `alleged`, `reported`
- [x] `routes.md`: a readable summary of each route
- [x] `route-map.html`: interactive map, requested by the user. After editing a CSV, run `python3 build_route_map.py`. It also needs `route-map.template.html` and `basemap.json` (Natural Earth, public domain)
- [x] `payoffs.csv`: every payoff record, because most name an office and not a route. `waypoints.csv` shows a payoff only where a source ties it to that route
- [x] `places.csv`: map points, with `precision` (`city`, `state`, `country`, `area`, `off-map`)

In `waypoints.csv`, places that share a `sequence` number have no stated order between them.

### 3. Documents and record-keeping

- [x] `documents/index.csv`: `doc_id, type, what_it_is, evidence_level, period, case_or_publication, exhibit_number, url, source_ids`
  - `evidence_level` is one of `original` (image or full text), `quoted` (read into the record), `described` (someone explains it)
- [x] `documents/<doc_id>.md`: what it shows, its fields and layout, who wrote it, who read it, how often it was updated, and how it was stored or sent
- [x] `documents/information-architecture.md`: the patterns across all documents, and what they suggest for Nahual's memory, ledgers, permissions, and messaging

Look for payment and bribe ledgers, drug and cash ledgers, payroll, dossiers on rivals, surveillance reports, intercepted messages, letters, and communications-system designs.

**Expectation:** original documents will probably be scarce, and many will only be quoted or described in testimony. That still shows how the information was structured.

## Work plan

### Phase 0: Setup
- [x] Confirm the vault and Exa work
- [x] Confirm the scope dates against court records
- [x] Save the first source to the vault
- [x] Create `sources.csv`: `source_id, title, publisher, type, date, language, url, reliability_notes, in_vault`

### Phase 1: Court records
- [x] Zambada case: plea agreement, plea hearing, sentencing records (agreement read only in press summary; see Gaps)
- [x] Guzmán trial: testimony and government exhibits (ten trial days read at least in part; others blocked)
- [x] García Luna trial: testimony on payments to officials
- [x] Cases against the Chapitos and their associates
- [x] Cases against logistics, finance, and security figures
- [x] US Treasury (OFAC) sanctions notices and network charts

### Phase 2: Reporting and research
- [x] US government reports: DEA threat assessments, Congressional Research Service
- [x] Mexican press: Ríodoce, Proceso, Animal Político, Milenio, El Universal
- [x] InSight Crime and major international outlets
- [x] Academic studies of cartel structure, recruitment, and governance

### Phase 3: Build the deliverables
- [x] Documents first, since they are the hardest to find
- [x] Roles and org chart
- [x] Routes and waypoints

### Phase 4: Check
- [x] Every row and claim has a source
- [x] High-confidence claims were checked against the original source (results in `notes/roles.md` and `notes/routes.md`)
- [x] Ground rules were followed
- [x] Gaps and disagreements are written up (here, and under "Disagreements to keep" in `notes/roles.md`)

## First source

[Government sentencing letter, *US v. Zambada Garcia*](https://storage.courtlistener.com/recap/gov.uscourts.nyed.294053/gov.uscourts.nyed.294053.806.0_3.pdf) (EDNY 09-CR-466, Doc. 806, July 13, 2026). It lists workers, lieutenants, security personnel, plaza bosses, pilots, truck drivers, money launderers, and leaders. This is the prosecution's account.

## Progress log

| Date | What happened | Next |
|---|---|---|
| 2027-01-01 | Wrote the plan, tested the tools, saved the first source | Start Phase 1 |
| 2027-01-01 | Zambada case: indictments, both sides' sentencing memos, plea statement, judgment (S001-S007, S049, S052) | Guzmán trial |
| 2027-01-01 | Guzmán trial: testimony, appeal brief, ledger and letter exhibits (S008-S017, S021, S022, S051, S053, S054) | García Luna trial |
| 2027-01-01 | García Luna trial: bookkeeper testimony and post-trial brief (S023-S025) | Chapitos cases |
| 2027-01-01 | Chapitos cases: indictments, two guilty pleas, state officials' indictment with photographed bribe lists (S019, S026-S028, S045-S048) | Logistics, finance, security |
| 2027-01-01 | Logistics, finance, security: San Diego transport cases, Los Angeles laundering case, two security and transport pleas (S018, S020, S029, S030, S041-S044, S050) | OFAC |
| 2027-01-01 | OFAC: eight notices and two charts (S031-S040). Phase 1 finished | Review findings, then decide on Phase 2 |
| 2027-01-01 | Guzmán's letters: text supplied by the user, D-01 upgraded to `original` (S055) | Mexican press |
| 2027-01-01 | Mexican press on Zambada's faction, lookouts, disputes, payoffs, seized notebooks, public letters (S058-S061, S064-S073, S081, S083-S086, S089) | InSight Crime, academic work |
| 2027-01-01 | InSight Crime, Reuters, academic studies (S057, S062, S063, S074, S075, S077-S079, S082, S087, S088) | US government reports |
| 2027-01-01 | DEA 2020 and 2024 assessments, Congressional Research Service (S056, S076, S080). Phase 2 finished | Review findings, then decide on Phase 3 |
| 2027-01-01 | Documents deliverable: 28 document files, the index, and the patterns file. Found public transcripts of Guzmán's calls and messages (S090-S097) | Review, then roles and org chart |
| 2027-01-01 | Roles deliverable: read four sentencing letters (S045, S098-S100) and two transport-family sources (S101, S102), then wrote 27 role files, 63 links, and the chart | Review, then routes |
| 2027-01-01 | Routes deliverable: 33 routes, 112 waypoints, 29 payoff records, the summary, and the map. Corrections are listed in `notes/routes.md` | Review, then Phase 4 |
| 2027-01-01 | Phase 4: rechecked every `high` claim. Two role links downgraded, one meeting description corrected, two routes and one role link added from the unread part of S026. Now 64 links, 35 routes, 119 waypoints, 29 payoff records | Review. Nothing else is planned |

## Gaps and open questions

**Couldn't open or find**
- Zambada plea agreement, full text (15 pages). Scribd and a Mexican outlet host it, but neither copy was readable. Only a press summary was read (S052).
- Official transcripts of Zambada's plea and sentencing hearings. The plea statement comes from a press transcription (S004).
- Zambada's presentence report (sealed). S001 relies on it for the "sole leader" claim.
- Guzmán trial transcripts that returned 403: several days, including Dec 3 2018 (supplier ledgers), Jan 7-9 2019, and Jan 22 2019 (lieutenant's first day).
- Guzmán trial, Dec 11 2018 (Doc. 595): now returns 403, so it was never read.
- Transcript of Guzmán's 2010 supply-negotiation call: listed on the Internet Archive, but the text wouldn't load.
- Exhibit numbers for the three call transcripts (D-29 to D-31), which the public copies don't show.
- Images of the ledgers GX 301, 302, and 218-27, and the Otay Mesa ledgers (D-13).
- Spanish handwriting in Guzmán's letters (GX 806): only the typed translation was readable, with a few garbled lines.
- Army intelligence files: read only through press reports, by design (ground rule 7).
- Images of the Coronel family notebooks (D-26): described in the press, not shown.
- Read in part, not in full: S056, S057, S074, S076-S080, S087, S088, S093.
- S059 and S079 are in the vault as takeaways only; the page couldn't be archived. S059's text was also cut off.
- SD Cal 14-CR-658 superseding indictment (Doc. 6): seen only as a search excerpt, so not used.
- S041, S046, S048 were read in part, not in full. S026 was read to ¶97 (page 41 of 65), and S002 to ¶15 (page 11 of 27).
- Phase 4 covered claims rated `high`. Claims rated `medium` and `low` had their page citations checked by script where the text was saved, but weren't all reread.
- These saved texts couldn't be pulled back from the vault for rechecking: S006, S007, S049, S052, S077, S079, S087, S088. No `high` claim rests on them alone.
- Exhibit number for the 2012 purchasing messages (D-32): an earlier note gave GX 516, but no saved source confirms it.

**Not enough evidence yet**
- Zambada's faction from 2016 to 2024: its commanders are now mapped, but mostly from leaked army files seen through the press (`low`). Still no internal document, and nothing on how he communicated or kept records.
- No seized ledger or payroll from inside the window was found except the bribe lists (D-11). The best notebook find is from about 2012-2013 (D-26).
- In-window payoffs outside Sinaloa: one army report on Caborca (PO-30 to PO-34). The payer isn't named and payment isn't confirmed. Still nothing with amounts for Zambada's faction.
- Secretary, accountant, and warehouse roles in the window are still thin. Most detail is pre-window.
- Many role files say "No source found says" for what a role could decide, passed up, or how it was replaced. Regional lieutenant and personal guard are the emptiest.
- Nothing describes a secretary or message office for Zambada or the Chapitos.
- S059's saved text is cut off, so RT-30, RT-31, RT-32, and RT-39 couldn't be rechecked against it.
- Destination or origin is missing for RT-22 and RT-29, and the landing places for RT-10 and RT-11.
- Some chart links are my inference and say so in the role file: lookouts' boss, zone boss to leader, and the faction of the second Nogales family.
- Recruiter: no Sinaloa-specific source; the best study covers several cartels (S057).
- Replacement: one family handover (R-251), one reassignment (R-304), a named heir (R-301). No source describes a general rule.
- Date of the bribe lists (D-11), and what "Enfermera" means in one heading.

**Open questions**
- Who led after January 2016? See "Disagreements to keep" in `notes/roles.md`.
- Are bribe lists 2 and 3 one document? The totals say so (D-11), but no source does.
- SDNY 23 Cr. 180 is still active. Checked on 2027-01-01: no new document exhibits found. The four sentencing letters (Docs. 342, 344, 352, 366) have since been read (S098, S099, S100, S045).
- Supermemory wasn't signed in, so nothing was searched or saved there.

## Decisions

- Agent translations use lawful counterparts, so the role files can be used directly in Nahual.

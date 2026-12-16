# Review notes from the scene studies

## Where the work stopped

- Published: Scenes 1-85 and 87.
- Unfinished drafts, on the local disk only: `86-barabbas-released.md` and `88-crucifixion-the-two-criminals.md` (notes drafted, a few citation fixes left, no breakdown page yet).
- Not started: Scenes 89-94. Use `docs/scenes/assets/BRIEF.md` and `GUIDE.md`.
- Then the whole-book check: shorter quotation differences (`tools/site/check_quotes.py`), and a decision on the index and prediction changes listed below.

Points the scene writers raised that need a decision or a cross-scene fix. The reference index (`data/luke-ot-references.tsv`) and predictions file (`data/luke-predictions.tsv`) have **not** been edited yet; each scene's notes list its own proposed additions under "Not yet in the index", so those are not repeated here.

## Fixed across scenes

- Scene 36 now dates Moses' words to c. 1406 BC, matching `docs/dating.md`.
- Scene 2 now cites Farrar and Plummer for the Ein Karem tradition, and Farrar for the reading of the three names.
- Scene-number references checked against `docs/scenes.md` (`tools/site/check_scene_refs.py`); two corrected.
- Every Evidence Unseen link and quote in Scenes 1–67 checked against the live site.

## Keep consistent

- **Capernaum.** Scenes 15, 16, 24 flag Tell Hum as the modern consensus; G. A. Smith favored Khan Minyeh.

## Index entries questioned (consider downgrading or relabeling)

| Luke | Old Testament | Issue | Scene |
|---|---|---|---|
| 1:43, 1:56 | 2 Sam 6:9, 11 (ark) | No commentary in the archive supports it | 4 |
| 2:7 | Isa 1:3 | No commentary support; later Christian association | 6 |
| 2:8 | Mic 4:8 | In Micah the tower is Zion; background, not allusion | 7 |
| 2:22 | Mal 3:1 | Luke doesn't quote it; devotional only | 8 |
| 3:22 | Gen 22:2 | No commentary support; "possible allusion" | 11 |
| 3:22 | Ps 2:7, Isa 42:1 | "allusion, fulfilled" fits better than "quote" | 11, 36 |
| 4:34 | 1 Kgs 17:18 | Common idiom; possible echo only | 15 |
| 4:40 | Isa 53:4 | Matthew draws the link, not Luke | 16 |
| 5:10 | Jer 16:16 | In Jeremiah the fishers bring judgment; a reversal | 17 |
| 7:16 | Deut 18:15 | Crowd says "a great prophet"; fulfillment is 9:35 | 25 |
| 8:44 | Mal 4:2 | Only Henry reports "some" apply it; no Luke commentator | 32 |
| 9:22 | Isa 53:3 ("rejected") | The verb comes from Ps 118:22; Isaiah gives the pattern | 35 |
| 9:51 | Isa 50:7 | Shared idiom; "allusion (messianic)" more exact | 38 |
| 10:19 | Gen 3:15 | Sources call it a foretaste; "allusion" or "pattern" fits better than fulfillment | 40 |
| 10:28 | Lev 18:5 | An echo in Jesus' own words; "allusion", not "quote" | 41 |
| 12:32 | Dan 7:18 | Listed as fulfillment; no source links them; a promise, so "echo" | 47 |
| 12:19 | Isa 22:13 | Only TSK; Farrar reads it as a contrast | 47 |
| 12:49 | Isa 66:15–16 | No source links it; Edersheim says the fire is not judgment | 48 |
| 11:50–51 | Gen 4:8–10; 2 Chr 24:20–22 | "person or event named" fits better than "figure" | 45 |
| 11:29–30 | Jonah 1:17 | In Luke the sign is Jonah himself; Jonah 1:17–2:10 with 3:1–4 fits better | 44 |
| 13:6 | Mic 7:1 | No commentary or TSK support | 49 |
| 13:15 | Deut 22:4 | A fallen animal fits 14:5 better | 50 |
| 13:29 | Isa 25:6 | The feast is still to come: "promise", not "fulfilled" | 52 |
| 13:34 | Jer 26:20–23 | Luke doesn't name Uriah; "pattern", not "person named" | 52 |
| 13:35 | Ps 118:26 | Only partly fulfilled at 19:38; most sources look beyond the entry | 52 |
| 14:13, 21 | Lev 21:17–23 | Bars disabled priests from altar service only; "once excluded" overstates it | 53 |
| 14:34 | Lev 2:13 | Only TSK links it; light allusion | 54 |
| 16:18 | Mal 2:16 | The note "I hate divorce" doesn't match the WEB wording | 56 |
| 18:13 | Lev 16:15–16 | Support is Clarke, not JFB or Robertson as the check file says | 61 |
| 18:31–33 | Dan 7; Zech 12:10 | Not among the items Jesus lists | 64 |
| 20:25 | Dan 2, 6 | No source links them here | 73 |
| 21:4 | Deut 16:17 | Weak link | 76 |
| 21:8–9 | Deut 18; Jer 14:14; Dan 2:28 | No Luke commentator found | 77 |
| … | (more to come) | | |

## Predictions to add

- 1:14 → 1:58 (Scene 5); 1:35 → 3:22, 9:35 (Scenes 3, 11); 5:35 bridegroom taken away (Scene 20); 6:22, 6:25, 6:38 (Scene 23); 8:50, 8:52 (Scene 32); 9:26 (Scene 35, still future); 9:31 the "exodus" at Jerusalem (Scene 36); 10:15 Capernaum brought down (Scene 40); 11:13 the Spirit given → Acts 2 (Scene 43); 12:2–3, 12:8–9 (Scene 46); 12:50 the "baptism" fulfilled at the cross (Scene 48); 11:49 prophets and apostles killed (Acts), 11:50–51 required of this generation (AD 70) (Scene 45); 13:3, 13:5 "you will all perish in the same way" (AD 70) (Scene 49); 13:35 "your house is left to you desolate" (AD 70) (Scene 52); 14:14, 14:24 (Scene 53); 17:24, 17:30 (future; Scene 60); 18:8 (Scene 61); four items in 20:14–17 (Scene 72); 20:42–43, 20:47 (Scene 75).

# How to write a scene study

Each of Luke's 94 scenes (listed in [docs/scenes.md](../../scenes.md)) gets two files in `docs/scenes/`:

- `NN-slug.md`: the **research notes**. Every claim, with its source linked to the exact line.
- `NN-slug.html`: the **breakdown**. The same material as a designed, interactive page.

Finished examples: Scene 2, [notes](../02-gabriel-and-zechariah.md) and [breakdown](../02-gabriel-and-zechariah.html). Match their depth, tone and structure. (Scenes 1–2 carry their own CSS and JS inline. From Scene 3 on, pages use the shared `assets/scene.css` and `assets/scene.js`; start from [TEMPLATE.html](TEMPLATE.html).)

The purpose: a game that teaches the whole Book of Luke, with its cultural, historical, geographical and theological context, and a callback to the Old Testament whenever something is fulfilled or echoed. These pages are the research behind each scene.

## 1. Ground rules

1. **Everything comes from the archive.** Read the sources for the passage before writing. Do not write from memory and then look for a citation.
2. **Every claim cites its source at the exact line**, with a keyword that appears at that line (§3). `tools/site/check_scene.py` verifies this. Never guess a line number: get it from `grep -n`.
3. **Quotations are exact.** Text in quotation marks attributed to a source must appear in the archive file. OCR'd files (`.txt`) have errors: quote only what is legible, and fix obvious OCR damage silently only when certain.
4. **Mark anything that isn't from the archive.** In the notes say so in the sentence and list it at the end; on the page add `<span class="flag">My observation</span>` or `<span class="flag">Not from the archive</span>`. Use this sparingly. If an important fact has no archive source, flag it rather than drop it.
5. **Dating follows [docs/dating.md](../../dating.md)**: conservative, biblical dating (Luke written c. AD 57–62; crucifixion AD 33; Herod's death 4 BC with 1 BC noted; Daniel 6th century BC; Isaiah one author, c. 700 BC). **Plummer, Godet and Farrar date Luke late: use them for exegesis, never for dating or authorship.** Don't adopt any source's critical theories about late composition, legends or errors in the Gospels. Where a commentator doubts the text's history, leave that out.
6. **Trusted modern sources** are InterVarsity Press (Bock, Keener) and evidenceunseen.com. They are not in the archive. You may link to a relevant evidenceunseen.com page if you have fetched it and it says what you claim. List what should be checked against IVP in "Still to check."
7. **Differing views:** give the main views fairly with who holds each, then say which the evidence favors. Catholic and Protestant readings both appear in the sources (Catena Aurea vs. Calvin, Henry); attribute them and don't take sides beyond what the text says.
8. **Plain, concrete writing.** Short sentences. No hype. Spell out "Old Testament" in headings and prose (the table column "OT" is fine). Translate every Greek or Hebrew word. Write for a curious adult who has never studied the Bible.
9. **Only touch your own two files.** Never edit shared files (`assets/`, `scenes.md`, the archive, tools), run git, or build the site.
10. **Work alone and quietly.** Other writers are working on other scenes at the same time. Prefix every scratch file with your scene number (`s14_notes.py`). Do not use the Browser pane, start web servers, or run any git command (not even `git status`): the page is previewed and published centrally after you finish. Earlier scene files are finished work: read them for continuity, never edit them.

## 2. Where to find things

All paths are from the repo root. `archive/README.md` describes everything.

| What | Where | How to find your passage |
|---|---|---|
| Luke text (WEB, KJV, Greek) | `archive/luke/text/*.md` | One line per verse: `**c:v** text`. Run `python tools/site/verses.py c:v-v` to get the passage ready to paste, with line ranges. |
| Verse-by-verse commentary | `archive/luke/commentary/{matthew-henry, jamieson-fausset-brown, adam-clarke, albert-barnes, catena-aurea-aquinas}.md` | `grep -n "^### Luke c:" file`. Henry and the Catena comment on a block at its first verse. |
| Cross-references | `archive/luke/commentary/treasury-of-scripture-knowledge.md` | same |
| Robertson, *Word Pictures* (Greek words; conservative dating) | `archive/luke/commentary/robertson-word-pictures-luke.txt` | Chapters start `CHAPTER IV`; notes start `12. Word (greek).` Grep for an English phrase from the KJV/ASV. |
| Plummer (ICC), Godet, Farrar, Bruce, Calvin's *Harmony* | `archive/luke/commentary/*.txt` | Large OCR files. Grep for distinctive words from the passage or a verse marker. Use at least two of these for anything beyond the simplest scene. |
| Edersheim, *Life and Times* (Jewish background, scene by scene) | `archive/context/edersheim-life-and-times.txt` | Grep for names, places, and "Luke" references such as `St. Luke vii`. Often the richest source. |
| Edersheim, *The Temple* and *Jewish Social Life* | `archive/context/edersheim-*.txt` | Temple, feasts, synagogue, home life, trades |
| Josephus, *Antiquities* 14–18, 20 and *Jewish War* 1–2, 5–7 | `archive/context/josephus-*.txt` | Herods, Pilate, the census, John the Baptist's death, the fall of Jerusalem |
| Easton's *Bible Dictionary* (entries relevant to Luke) | `archive/context/eastons-bible-dictionary-luke.md` | `grep -n "^## Name"` |
| G. A. Smith, *Historical Geography* | `archive/context/smith-historical-geography-holy-land.txt` | Places, roads, the lake, the Jordan |
| Hobart, *Medical Language of St. Luke*; Ramsay (two books); Schaff | `archive/context/*.txt` | Healings and medical words; the census, Luke as historian |
| **Old Testament passages Luke uses** (WEB, Greek OT in English, commentary) | `archive/old-testament/NN-book.md` | `grep -n "^## " file` lists the passages. Each section lists the Luke verses that use it. |
| **The callback index** | `data/luke-ot-references.tsv` | Rows for your verses: `luke, ot, kind, prophecy, note`. Start here for §5. `data/luke-ot-references.check.tsv` shows which sources support each link. |
| Predictions made in Luke | `data/luke-predictions.tsv` | Rows `given, speaker, prediction, fulfilled, where` |
| Scene list and neighbors | `docs/scenes.md` | Your scene's row gives the planned callbacks and context hooks: cover all of them or say why not. |

Useful commands (Git Bash; use `python -I` for one-off scripts):

```
python tools/site/verses.py 4:16-30
grep -n "^### Luke 4:1[6-9]$\|^### Luke 4:[23][0-9]$" archive/luke/commentary/*.md
awk -F'\t' '$1 ~ /^4:(1[6-9]|2[0-9]|30)/' data/luke-ot-references.tsv
grep -n -i "nazareth" archive/context/edersheim-life-and-times.txt | head -40
sed -n '21400,21460p' archive/context/edersheim-life-and-times.txt
python tools/site/check_scene.py 14
```

The verse-keyed `.md` commentary files have very long lines: use `cut -c1-400` when listing, and read a whole line with `sed -n 'Np'` only when you need it.

If the index has callbacks the scene list omits (or the reverse), or a link looks wrong, cover it and say so under "Not yet in the index" or "Questioned." Don't edit the data files.

## 3. Citations

**In the notes (Markdown)**, link the source name and put the keyword in the link title:

```
([Robertson](../../archive/luke/commentary/robertson-word-pictures-luke.txt#L716 "Hebraistic"))
[Malachi 4:5–6](../../archive/old-testament/39-malachi.md#L499 "Malachi 4:5-6")
```

**On the page**, use the source key from `assets/scene.js` (`rwp`, `plummer`, `godet1`, `godet2`, `farrar`, `bruce`, `calvin1–3`, `henry`, `jfb`, `clarke`, `barnes`, `catena`, `tsk`, `elt`, `etemple`, `esocial`, `jos`, `war`, `easton`, `hobart`, `ramsayb`, `ramsayl`, `schaff`, `smith`, the Bible texts `web`, `kjv`, `grc`, and Old Testament books `gen`, `exod`, `lev`, `num`, `deut`, `judg`, `ruth`, `sam1`, `sam2`, `kgs1`, `kgs2`, `chr1`, `chr2`, `neh`, `job`, `ps`, `prov`, `eccl`, `isa`, `jer`, `ezek`, `dan`, `hos`, `joel`, `amos`, `jonah`, `mic`, `hab`, `hag`, `zech`, `mal`):

```html
<a class="cite" data-src="rwp" data-line="716" data-k="Hebraistic">Robertson</a>
```
```js
const c = Scene.cite;
c("Robertson", "rwp", 716, "Hebraistic")        // inside JS strings; keep each call on one line
```

Rules the checker enforces:
- The **line** is where the cited passage starts, and is not blank. Ranges are `data-line="9-L29"` / `#L9-L29`.
- The **keyword** is a short, distinctive word or phrase copied from that line (within 3 lines either way), exactly as the file spells it, OCR errors included. Case and line breaks don't matter. Bible text sources (`web`, `kjv`, `grc`) need no keyword.
- For Old Testament passages, cite the section heading line (`## Malachi 4:5-6`) with the heading text as keyword.
- At least 25 archive links in the notes and 30 citations on the page. Typical scenes have 60–150.

## 4. The breakdown page

Copy `assets/TEMPLATE.html` to `docs/scenes/NN-slug.html` and fill it in. Keep the section ids `text, history, culture, theology, questions, prophecy, takeaways, game, sources` (also `moves` and `geography` unless the scene truly has none; then say why in a sentence under that heading instead of dropping it). Add sections of your own between them when the scene calls for it: a word study, a comparison table, the structure of a parable or song, a who's-who.

**Headings state the point**, not the topic: "One priest among thousands, one moment in a lifetime," not "Priestly divisions."

**The centerpiece.** The right half of the hero holds one interactive made for this scene, the thing a player would remember. Choose what fits:
- a place you can explore and step through (Scene 2's Temple plan): a synagogue, a house with a roof opening, a boat on the lake, a courtyard, the hill of the crucifixion
- a text you can explore (Scene 1's Greek sentence): a song or prayer with its Old Testament echoes highlighted, a quoted prophecy beside its source
- a journey on a map with stops
- a parable's cast and turning points; a comparison (two sons, two debtors, two prayers); a genealogy; a sequence of trials
Use `Scene.stepper` for step-through content and draw the picture as inline SVG that changes with each step. It must work with keyboard and touch, at 360px wide, and in light and dark mode: use the CSS variables (`--c1`…`--c4`, `--red`, `--purple`, `--panel`, `--rule`, `--mute`, `--ink`, `--bg`) and `light-dark()`, never fixed colors that only suit one mode. Keep diagrams schematic and honest: a floor plan or dot map, not an attempt at realistic art. No images or external files.

**Helpers in `assets/scene.js`** (read the file; each is documented): `Scene.cite`, `Scene.stepper`, `Scene.timeline`, `Scene.map` (plots places by longitude/latitude with no coastline: use real coordinates and say when a site is uncertain), `Scene.qa`, `Scene.points`, `Scene.cards`, `Scene.rows`, `Scene.sources` (builds the sources table from the citations on the page), and `Scene.done()` last.

**Classes in `assets/scene.css`** worth knowing: `.two` (two columns), `.steps/.step`, `.cards/.card`, `.tag`, `.ledger` (prophecy → fulfillment), `.then` and `.pair` (side-by-side comparisons), `.names`, `.odds` (big-number facts), `.divs` (grid of small cells), `.poem` with `.ln`, `mark.ot` (highlight Old Testament words in a quotation), `.kv`, `.flag`, `.src`, `.scrollx` + `table.stack`, `.stage` and `.chips` for the centerpiece. Put only centerpiece-specific CSS in the page's own `<style>` (under 6,000 characters).

Paste the WEB and KJV text from `tools/site/verses.py`. For long passages (over about 25 verses) show the WEB in full and the KJV inside `<details><summary>King James Version</summary>…</details>`.

## 5. The research notes

Same eight sections as Scene 2's notes, in this order:

1. **The text** (WEB blockquote from `verses.py`, then what to notice)
2. **Verse by verse** (table: verse, phrase, Greek, what it tells us; the Greek words linked to Robertson)
3. **Context**: Historical, Cultural, Geographical, Theological
4. **Questions a player might ask** (table: question, short answer, sources)
5. **Old Testament callbacks and prophecy** (fulfilled prophecy first; then patterns, figures and laws; then "Not yet in the index" if any). Also list predictions made in this scene and where they are fulfilled.
6. **What the player should come away with**
7. **Ideas for the game** (seeds only; no design decisions)
8. **Sources** (table) and a closing "Check against IVP" / "From my own knowledge" paragraph

Start the file `# Scene N: Title (Luke c:v–v)` followed by the at-a-glance table (Arc, Setting, Characters, When, Old Testament callbacks, Predictions made).

Things to carry through every scene:
- **Parallels in Matthew, Mark and John**: note them briefly and what only Luke has.
- **Read the notes of the scene before yours** (and any scene your brief names), if they exist, so you build on them instead of repeating them. Don't cover the scenes on either side.
- **Links to other scenes** in Luke (earlier predictions now fulfilled, themes from "Patterns worth building on" in `scenes.md`: Temple bookends, Elijah and Elisha, paired men and women, meals, Emmaus as the payoff).
- **Luke the physician**: Hobart and Robertson on medical words, where relevant.
- **Geography**: every named place, with what the sources say about it.

## 6. Before you finish

1. Run `python tools/site/check_scene.py N` and fix everything it reports. Rerun until it prints OK.
2. Run `python -I tools/site/check_quotes.py N`. It lists quoted passages whose wording differs from the archive, with the archive's own text beside each. Fix every real misquote (copy the archive's words, or drop the quotation marks and paraphrase). Scan errors you silently repaired, your own phrases and short word meanings can stay.
3. Open the page's logic in your head once more: every element id used in the script exists in the HTML; every `c(...)` call has four arguments on one line.
4. Reread the page as the player: is anything unexplained, unsourced, or padded? Cut padding.
5. Report, in under 300 words: the two file paths, the checker's final line, the centerpiece you built, anything flagged as not from the archive, any callback you added or questioned, and anything you could not verify.

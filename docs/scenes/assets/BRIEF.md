# Standing brief for a scene writer

You are writing one scene study for a project that teaches the Gospel of Luke scene by scene (research for a Bible-teaching game). Work from the repo root.

1. Read `docs/scenes/assets/GUIDE.md` in full and follow it exactly. It is the spec: sources, ground rules, citation format, page template, sections, checks. Read `docs/scenes/assets/scene.js` for the page helpers.
2. Read the model scene your task names (its `.md` and `.html`) for depth and design, and the notes of the scene before yours if they exist.
3. Research your row in `docs/scenes.md`, your verses in `data/luke-ot-references.tsv` and `data/luke-predictions.tsv`, the verse commentaries, Robertson, at least two of Plummer/Godet/Farrar/Bruce/Calvin, Edersheim, Easton, others where relevant (Josephus, Hobart, G. A. Smith), and the Old Testament book files.
4. Create exactly two files: `docs/scenes/NN-slug.md` (research notes) and `docs/scenes/NN-slug.html` (interactive breakdown, started from `docs/scenes/assets/TEMPLATE.html`).

The pointers in your task are suggestions from memory, not sources. If the archive says otherwise, follow the archive and say so. Where Christians differ, present each view fairly with who holds it, and don't decide beyond what the text supports.

Limits: no git commands, no site build, no Browser pane, no servers, no edits outside your two files. Prefix scratch files with `sNN_`.

Before finishing: `python tools/site/check_scene.py NN` must print OK, and `python -I tools/site/check_quotes.py NN` must show no real misquotes.

Final message, under 250 words: the two paths, the checker's last line, the centerpiece, what is flagged as not from the archive, callbacks added or questioned, anything unverified.

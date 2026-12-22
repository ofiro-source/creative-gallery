# Creative Marketing Gallery: how it is built and updated

Owner: Ofir. Site: GitHub Pages from `main` of this repo. Everything a run needs is in this repo; Asana, the
creatives list and Drive are **read-only**: never change, comment on, move or share anything there.

## What the gallery shows
All work the creative department delivered, by month. Structure is fixed; do not change it unless Ofir asks:
month buttons (active = solid blue) → hero with one tile, **Files Delivered** → "Workload by department" (UA split
into Banners / Videos / Playables / Other) → sticky filter bar (brands, departments, "n of n creatives") → cards.
Order inside a department: New Video Design (LS before RP) → CAMPAIGN blocks → Video Iteration (other video types
join it with a tag) → banners → the rest. Social has no iterations. One card per task, one image per card.

## Counting rules
- **The Creative Requests Board is the source of truth** (Ofir, 2026-12-22): both dashboards must show the same Files
  Delivered in every month, Sep-Oct and Nov included. `tools/sync_board.py <key> <YYYY-MM> board.html` aligns the
  month's tasks and files and writes every month's total to `data/board-totals.js`, which the hero tile shows.
- **Month of a task** = the month its Asana Status FIRST became **Ready For Use**, Israel time. A later move back does
  not change it. Search without filtering by current status.
  - A task already in an earlier month's data is never added again.
- **Card weight = concepts** = Asana "Number of Files". More than one shows a red tag ("▶ N videos", "N designs").
- **Files Delivered** = all files incl. sizes, the board's number per task (Asana), plus every playable file incl. the
  copy for each ad network, plus external videos. The same rule for all months.
- **Creative type**: Asana's. UA "Tweak" tasks the list files as Video count as Video Iteration.
- **Playables Ad** exist only in the list; month = Creation Date; one card per game (tools/playables.py).
- **External videos without an Asana task** (Wider, Milkshake/Aurio…): one card per brand in `src/<key>-manual.json`,
  concepts = number of videos, totalFiles = list rows.
- Departments: UA, CRM, Social, SEO, Influencers & Partnership, Creative Marketing; everything else → ASO / VIP / HR.

## Asana facts
Project `1210781339169980`. Status field `1210781342699173`: Ready For Use `1210781342699176`, Live `1215362458708794`.
Number of Files `1210781339282661`, Number of Sizes `1213755497774406`, Total Files to Design `1216723283224769`,
Department `1210781477488120`, Brand `1210030575085855`, Creative Type `1210781342699188`.
- **Link** of a card = the first Drive folder link posted in the task's comments (the designer's delivery), normalised
  to `https://drive.google.com/drive/folders/<id>`. Ignore links in the description (brief assets).
- **Stories: always read one task at a time, oldest first, and page to the end.** Batch reads (task_ids) return only
  part of each task's history and silently miss approvals.

## Creatives list
Sheet `1FSu7kpaOtbd-lgKm1_jshLseK_v-q9BiST6g3IEN9S4`, tab **Builder**. Columns: G Product, I Creative Type, K Sub
Concept, L Iteration, M Department, O Artist, Q Creative Link, R Task Link, S Creation Date (dd/mm/yyyy).
`src/<key>-list.json` keeps a summary and `lastRow`; a daily run reads only rows after `lastRow`
(`Builder!A<lastRow+1>:S<lastRow+300>`) and appends them with `tools/list_summary.py <key> <mm/yyyy> new.json --append`
(`new.json` = `{"firstRow": lastRow+1, "values": [...]}`, keep only rows with a Creation Date).

## Images
Prefer a final file from the task's Drive folder (designer's Thumbnail_*.png, else a 1080x1920 → 1080x1350 →
1080x1080 png/jpg/mp4; never briefs, references, feedback screenshots, PSDs, Proxy_ files). Download a small version
with `curl -L -o work/<key>-thumbs/<gid>.img "https://lh3.googleusercontent.com/d/<fileId>=w600"` (rename to .jpg/.png
by content type; an html answer means no preview). Fallback: an image attachment of the Asana task. No image → use a frame
of the video (or of the playable) as the cover (Ofir, 2026-12-22). Only if that fails the card shows a placeholder; list it in the report.

## Daily run (10:07 Israel time)
1. Month key = current Israel month (`dec`, `jan`…). On the 1st, finish the previous month first (steps 2–6 for it),
   then start the new one: add `<script src="data/<key>-data.js">` before `js/gallery.js` in index.html and a
   `MONTHS` entry in js/gallery.js (`label: 'Jan 2027 – so far'`); when a month ends, drop "– so far" from its label.
2. Asana: search the project for tasks with Status Ready For Use, and separately Live, modified since the last run
   (`src/state.json` → `lastRun`; split by creation date if a search returns 100). For every task not yet in any
   month's `src/*-tasks.json`, read its full story history (rule above) and decide its month. Also re-read tasks
   of the current month that changed since the last run (a move-back may remove or re-date them).
   Add each new one to `src/<key>-tasks.json`: gid, name, department, brand, creativeType, concepts, sizes,
   totalFiles, firstReady (ISO, +02:00), link.
3. List: append new rows (above). New Playables rows and external videos appear automatically / via manual.json.
4. Images for new cards (above).
5. Save the live Requests Board page as board.html and run `python3 tools/sync_board.py <key> <YYYY-MM> board.html`;
   resolve every NEED / DIFF line. Then `python3 tools/build_month.py <key> "<Month YYYY>"`, then `python3 tools/prune_thumbs.py` and `python3 tools/stamp.py`.
   Check the counts it prints. If nothing changed, stop here and just report "no changes".
6. Commit to `main` with a message like "Dec 21: +6 cards" and push. Update `src/state.json` (`lastRun`).
7. Verify on the live site only: after ~60 s open `https://ofiro-source.github.io/creative-gallery/?r=<n>`, check the
   month's "n of n creatives", Files Delivered, order (new video before iterations) and no broken images.
8. Send Ofir a short Slack DM: cards added (name · department · concepts), new totals, GAP lines from the build
   (list vs Asana file differences, UA tasks missing from the list), cards without images, anything odd.
   Never say "updated" before step 7 passed.

## Open items
- Sep–Oct, Influencers: RP Generic video link (1Qz7w2rVwfTdti9Kg-EMZMv3jABtIhv1f) is broken and hidden; needs a new link.
- Sep–Oct = the deck's cards plus `data/sepoct-extra.js` (144 tasks the deck left out, added 2026-12-22). Six counted tasks
  have no card: four internal documents, and two whose Drive link is broken (RP - End Frame TikTok, RP_Logo_legal_all_sizes).
- The board counts a deleted task named "Test" (1 file) in November; it has no card here.
- The daily run is not scheduled yet.

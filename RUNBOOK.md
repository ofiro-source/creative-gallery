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
  concepts = number of videos, totalFiles = list rows. Rows marked "Don't use" (column B) are not counted, as on the board.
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
`src/<key>-list.json` keeps a summary, filled by `tools/daily.py rows`.

## Images
Prefer a final file from the task's Drive folder (designer's Thumbnail_*.png, else a 1080x1920 → 1080x1350 →
1080x1080 png/jpg/mp4; never briefs, references, feedback screenshots, PSDs, Proxy_ files). Download a small version
with `curl -L -o work/<key>-thumbs/<gid>.img "https://lh3.googleusercontent.com/d/<fileId>=w600"` (rename to .jpg/.png
by content type; an html answer means no preview). Fallback: an image attachment of the Asana task. No image → use a frame
of the video (or of the playable) as the cover (Ofir, 2026-12-22). Only if that fails the card shows a placeholder; list it in the report.

## Daily run (10:37 Israel time, cloud scheduled task "Creative gallery daily update (cloud)")
Runs after both refreshes of the Requests Board (08:58 from Asana, 10:17 from the Builder tab), so both show the same.
The task runs in the cloud environment "Gallery", whose allowed domains include drive.google.com, lh3.googleusercontent.com
and ofiro-source.github.io. Outside macOS the image step needs Pillow: `python3 -m pip install -q pillow`.
Asana, Drive and Sheets are read-only. All commands run in the repo root. `work/` is git-ignored: keep downloads there.
1. `git pull --ff-only`. Read the live board, now titled "Creative Dashboard" (Artifact tool, or claude-artifacts `read_file`, slug `f0d00107-3c59-433e-95a4-20a2bd7c93f4`,
   paths ["index.html"]) and copy the saved file to `work/board.html`.
2. `python3 tools/daily.py start work/board.html`. It aligns the current month (on days 1-5 also the previous one) with
   the board, opens a new month by itself, and prints per month: `READ <key> <range>` and `COMMENTS <key> [gids]`.
   If the board's Asana date is not today, carry on, but say so in the report.
   An older "sheet read" date is normal: the 10:17 sync rewrites it only when the sheet changed. Do not report it.
3. For each READ line: Sheets `get_values` with exactly that range (the answer is saved to a file when it is large;
   otherwise write it to a json file yourself), then `python3 tools/daily.py rows <key> <file>`.
   - `PLAYABLE LINK`: get the cell's hyperlink (`get_spreadsheet`, that cell, fields sheets.data.rowData.values.hyperlink and
     textFormatRuns) = the network folder; the game folder is its parent (Drive `get_file_metadata`, parentId). Add
     {"<game>": "https://drive.google.com/drive/folders/<id>"} to `src/<key>-playables-links.json`.
   - `VENDOR CARD`: find the vendor's delivery folder in Drive (search a file by its Builder File Name, then go up to the
     batch folder) and set `link` for that gid in `src/<key>-manual.json`.
4. For each COMMENTS line with gids: Asana `get_task_stories` (task_ids up to 50, resource_subtype comment_added,
   sort_ascending true, limit 20, opt_fields created_at,text). Save each answer to a file. Then, always, also with no gids:
   `python3 tools/daily.py covers <key> [files…]`. It takes the link from the comments and a preview image (for a video:
   a frame) from the Drive folder.
   - `NO LINK`: look for a Figma link in the comments, else use `https://app.asana.com/0/0/<gid>`; set `link` in
     `src/<key>-tasks.json`.
   - `NO COVER`: put an image at the path it prints. Tasks: a final image attached to the Asana task, or a Figma
     screenshot. Playables (Sett ones are HTML only): download one "Full" .html of the game with the Drive connector into
     its own empty folder, open it in a browser at 360x640, wait 7 s, screenshot (if there is no browser, report it). Never briefs,
     references or internal documents. If nothing works, leave the placeholder and report it.
5. `python3 tools/daily.py finish work/board.html`. It must end with `RESULT ok`. On `RESULT PROBLEM` (MISMATCH, DIFF or
   STOP) push nothing: `git checkout -- . && git clean -fdq data src thumbs`, and report the lines.
6. `RESULT ok | no changes`: stop and report. `changed`: commit to `main` as ofiro-source
   <371875355+ofiro-source@users.noreply.github.com>, message like "Dec 23: Dec 1,290 files (+4 tasks)", push. Never force-push.
7. Verify the live site: after about 60 s `curl -s "https://ofiro-source.github.io/creative-gallery/data/board-totals.js?r=<n>"`
   must show the new totals (retry up to 5 minutes). Never say "updated" before this passed.
8. Report in Hebrew, 2-4 short lines: tasks and playables added, the month's total, cards without image or link, problems.

## Open items
- Sep–Oct, Influencers: RP Generic video link (1Qz7w2rVwfTdti9Kg-EMZMv3jABtIhv1f) is broken and hidden; needs a new link.
- Sep–Oct = the deck's cards plus `data/sepoct-extra.js` (144 tasks the deck left out, added 2026-12-22). Six counted tasks
  have no card: four internal documents, and two whose Drive link is broken (RP - End Frame TikTok, RP_Logo_legal_all_sizes).
- The board counts a deleted task named "Test" (1 file) in November; it has no card here.

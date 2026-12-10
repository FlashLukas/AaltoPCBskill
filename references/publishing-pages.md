# Handout: publishing the guide and commissioning pages as claude.ai artifacts

For a Claude session that is given a board's `assembly/index.html` or `commissioning/index.html` and asked to put it
online for the owner. The pages are built by `scripts/assembly/build_page.py` and
`scripts/commissioning/build_commissioning.py` (pipelines in `hand-assembly.md` and `commissioning.md`). This handout
covers only the publishing step: what a page needs, the tool calls in order, and what to give back to the owner.

## What you start with

- A built page that passed its builder: `build_steps.py` printed "not in any step: none", or `build_commissioning.py`
  exited 0 (not `--draft`). Never publish a draft: it has FILL IN text and guessed values in it.
- The page is one self-contained HTML file (data, script and styles inline; fonts from Google Fonts). Nothing else
  needs to be uploaded.
- The claude-artifacts tools (`guide`, `publish_files`, `get_artifact`, `declare_capabilities`). If the session does
  not have them, stop and tell the owner: the page can still be opened locally from the file.

## Before publishing

1. **Open the page locally first** (built-in browser or headless Chrome) and step through it: the board drawing shows,
   the polarity marks sit on pad 1, the commissioning inputs mark a value outside its limits red. Fix the JSON and
   rebuild, never edit the built HTML.
2. **Read what will be published.** The page carries the project's text (titles, notes, schematic hints copied by the
   drafter). Nothing personal goes in it: no email, home paths, account names, prices or order numbers.
3. Call `guide` with topic `pages` once in the session, before the first publish.

## Publishing

| # | Call | Notes |
|---|---|---|
| 1 | `publish_files` with `files: [{as: "index.html", path: <absolute path of the built page>}]`, `title`, `icon` | New artifact: leave `slug` out. Title as in the page header, e.g. "SmallDet Rev 3g · assembly guide". Icon: `list` (guide) or `clipboard` (commissioning). It starts private to the owner. |
| 2 | commissioning page only: `declare_capabilities` with `{downloads: true}` on the new slug, then `publish_files` again with `slug` and `base_version` from step 1 | Without it, "Export record (CSV)" cannot save the file inside claude.ai. The page falls back to a browser download only when opened from disk. |
| 3 | guide page: put the commissioning page's URL in the last step's `link` in `steps.json`, rebuild, republish the guide (`slug` + `base_version`) | Publish the commissioning page first so the link exists. |
| 4 | Write the slug and URL of each page into the project's `CLAUDE.md` and the release record | Later sessions republish to the same slug instead of making a new artifact. |

Republishing (a fix, board A's measured values written back): `get_artifact` for the live `version` and the `read`
mode, then `publish_files` with `slug`, `base_version` and, if the owner has shared it, `shared_live`. A new board
revision gets a new artifact and a new page `key`, so progress saved in the browser for the old revision is not mixed
in.

## What not to do

- Do not share, make public or change who can see an artifact: the owner does that in claude.ai. The tools cannot,
  and a link the owner has not shared opens only for the owner.
- Do not publish to an artifact you did not create in this project (another board's slug).
- Do not paste the HTML into `publish_version` when the file exists: `publish_files` sends it from disk.

## What to give back to the owner

One line per page: title, URL, version, and "private until you share it". For the commissioning page add whether the
CSV export was tried inside claude.ai (it can only be tested there).

## Prompt for a new session

Paste this, with the paths filled in:

```text
Use the aalto-pcb-skill. Publish the built pages of <board> as claude.ai artifacts, following
references/publishing-pages.md: commissioning page <project>\commissioning\index.html first (downloads capability on),
then link it in the guide's last step, rebuild and publish <project>\assembly\index.html. Check each page locally
before publishing, keep them private, and write the slugs into <project>\CLAUDE.md.
```

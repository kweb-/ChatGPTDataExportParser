# ChatGPT Export Parser

Converts a ChatGPT data export into clean, project-organized Markdown files
suitable for use as reference context in future Claude (or other AI) sessions.

Each conversation becomes a standalone Markdown file with a metadata header
and a cleaned prose-style transcript. A `ProjectMembership.md` index groups
all sessions by project, sorted most-recent-first, with each session entry
linking directly to its session file.

The output is designed to work with the
[Markdown Viewer](https://github.com/simov/markdown-viewer) extension for
Firefox. Opening `ProjectMembership.md` in Firefox gives you a fully rendered,
navigable index — click any session link to jump straight to that conversation.
This makes it practical to browse and retrieve past ChatGPT sessions organized
by the projects they belonged to.

## Extending or Modifying This Tool

The entire behavior of the parser is defined in `AI_SPEC.md` — a plain
English specification document. **You do not need to modify any code** to
change how the tool works. Instead, edit `AI_SPEC.md` to describe the
behavior you want, then hand it to Claude or another AI and ask it to
regenerate the implementation.

The specification is the contribution.

---

## Use Case

ChatGPT's data export contains your full conversation history in two forms:
a `chat.html` file and a set of `conversations-*.json` shards. The `chat.html`
file renders all sessions in a single flat page — searchable and copy-pasteable,
but with no project grouping and unwieldy at scale. The JSON shards carry
the raw session data but are not human-readable in that form.

This toolset processes the JSON shards and produces something neither format
provides on its own:

- Parses all `conversations-*.json` export shards
- Maps conversations to your named projects using `projectIDs.csv`
- Writes one clean `.md` file per conversation, organized into per-project
  subdirectories
- Generates a navigable `ProjectMembership.md` index with clickable links
  to every session file, grouped by project and sorted most-recent-first

The result is a structured, browsable archive that preserves project context,
is practical to navigate session by session, and is immediately usable as
reference material for AI tools like Claude Code.

---

## Requirements

- Python 3.8 or later
- No third-party packages — standard library only
- Firefox with Developer Tools (for the project ID harvesting step)
- [Markdown Viewer](https://github.com/simov/markdown-viewer) Firefox extension (for browsing the output)

---

## Quickstart

```bash
# 1. Place all parser modules in a directory of your choice
# 2. cd into your intended output directory
cd /path/to/output

# 3. Run the parser, pointing it at your ChatGPT export directory
python /path/to/parse.py /path/to/chatgpt-export
```

Output is written to the current working directory:

```
./
├── ProjectMembership.md
├── Unassigned/
│   └── <session>.md
├── Web Development/
│   └── <session>.md
├── Data Science/
│   └── <session>.md
└── ...
```

---

## Prerequisites — Harvesting Your Project IDs

ChatGPT's data export does **not** include project names. Conversations
reference projects by an internal ID only. To map those IDs to human-readable
names you will need to harvest them from the ChatGPT web interface using
the Firefox Developer Console.

`projectIDs.csv` must be placed in the same directory as your
`conversations-*.json` export files before running the parser.

### Step 1 — Open ChatGPT in Firefox

Log in to [chatgpt.com](https://chatgpt.com) and make sure your project list
is visible in the left sidebar.

### Step 2 — Open the Developer Console

Press **F12** to open the Firefox Developer Tools, then click the
**Console** tab.

### Step 3 — Expose all projects in the sidebar (skip if not needed)

If your sidebar shows a **"More"** button below the project list, not all
projects are loaded into the page yet. Paste and run this snippet to open
the overlay and load them all:

```javascript
(() => {
  const norm = s => (s || "").replace(/\s+/g, " ").trim();
  const more = [...document.querySelectorAll('[aria-haspopup="menu"]')]
    .find(el => norm(el.textContent) === "More");
  if (!more) {
    console.log("More control not found");
    return;
  }
  more.focus();
  more.dispatchEvent(new KeyboardEvent("keydown", {
    key: "Enter",
    code: "Enter",
    bubbles: true
  }));
  setTimeout(() => {
    const menuNodes = [
      ...document.querySelectorAll(
        '[data-radix-menu-content], [data-radix-popper-content-wrapper], [role="menu"]'
      )
    ];
    console.log("menu nodes:", menuNodes.length);
    const links = [...document.querySelectorAll('a[href*="/g/g-p-"][href*="/project"]')]
      .map(a => ({
        name: norm(a.textContent),
        href: a.href,
        project_id: (a.href.match(/\/g\/(g-p-[a-f0-9]+)\/project/) || [null, null])[1]
      }));
    console.table(links);
    console.log(JSON.stringify(links, null, 2));
  }, 500);
})();
```

> **If you have a small number of projects** and no "More" button appears,
> your project links are likely already in the DOM. Skip this step and
> proceed directly to Step 4. If Step 4 returns 0, come back and run this
> snippet first. This fallback path is untested.

### Step 4 — Verify the project count

Run this snippet to confirm how many projects are available in the DOM.
The number should match the number of projects you have in ChatGPT.

```javascript
document.querySelectorAll('a[href*="/g/g-p-"][href*="/project"]').length
```

If the count is 0 or lower than expected, return to Step 3.

### Step 5 — Scrape the project data

Run this snippet to collect all project IDs and names into an array:

```javascript
[...document.querySelectorAll('a[href*="/g/g-p-"][href*="/project"]')]
  .map(a => ({
    name: (a.textContent || '').replace(/\s+/g, ' ').trim(),
    href: a.href,
    project_id: (a.href.match(/\/g\/(g-p-[a-f0-9]+)\/project/) || [null, null])[1]
  }))
  .filter(x => x.project_id)
  .filter((x, i, arr) => arr.findIndex(y => y.project_id === x.project_id) === i)
```

You should see an array of objects in the console like the following after you expand the array element (click on the down caret):
You do need to expose the array data so that the project id is visible for the following `copy` step.
```
{ name: "Web Development", project_id: "g-p-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa01", href: "..." }
{ name: "Data Science", project_id: "g-p-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa02", href: "..." }
```

### Step 6 — Copy the output

Right-click the array in the console and select **Copy object** (or
**Copy message**).

### Step 7 — Convert to CSV

Paste the copied JSON into ChatGPT or Claude and ask:

> Convert this JSON array to a CSV file with two columns:
> `base_project_id` and `project_name`. Use the `project_id` field as
> `base_project_id` and the `name` field as `project_name`.

Save the result as `projectIDs.csv` and place it in your ChatGPT export
directory alongside the `conversations-*.json` files.

The expected format is:

```csv
base_project_id,project_name
g-p-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa01,Web Development
g-p-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa02,Data Science
```

> **Note:** If you have multiple projects with the same name (e.g. two
> Health Logging project IDs), list them as separate rows with the same
> `project_name`. The parser will collapse them into a single output
> category automatically.

---

## Module Overview

| Module | Responsibility |
|---|---|
| `parse.py` | CLI entry point — orchestrates the full parse run |
| `loader.py` | Globs and loads all `conversations-*.json` shards |
| `project_mapper.py` | Loads `projectIDs.csv`, resolves `gizmo_id` to project name |
| `transcript.py` | Reconstructs active branch, cleans and formats transcript |
| `session_writer.py` | Builds metadata table + transcript, writes `.md` files |
| `index_writer.py` | Groups sessions by project, writes `ProjectMembership.md` |
| `slugify.py` | Unicode-safe filename slug generation |

The parser modules are generated from `AI_SPEC.md`. If you want different
output behavior, modify the spec and ask an AI to regenerate the relevant
modules — no manual coding required.

---

## Session File Format

Each session file contains a metadata table followed by the cleaned
transcript:

```markdown
| Field   | Value                                |
|---------|--------------------------------------|
| ID      | 11111111-0000-800b-0000-000000000001 |
| Title   | Flask REST API Setup                 |
| Project | Web Development                      |
| Created | 2025-02-19 16:00:00                  |
| Updated | 2025-02-19 17:00:00                  |

---

**User:**
How do I set up a basic Flask REST API...

**Assistant:**
Here is a minimal Flask REST API with a GET endpoint...
```

---

## ProjectMembership.md Format

```markdown
## Web Development

- 2025-02-19 17:00:00 | Flask REST API Setup | 11111111-0000-800b-0000-000000000001 | [Web Development/flask-rest-api-setup.md](Web%20Development/flask-rest-api-setup.md)
- 2025-02-18 18:33:20 | Pandas DataFrame Merge Strategies | 22222222-0000-800b-0000-000000000002 | [Data Science/pandas-dataframe-merge-strategies.md](Data%20Science/pandas-dataframe-merge-strategies.md)

## Unassigned

- 2025-02-16 11:00:00 | Random Unassigned Chat | 44444444-0000-800b-0000-000000000004 | [Unassigned/random-unassigned-chat.md](Unassigned/random-unassigned-chat.md)
```

---

## Known Limitations

- **Project ID harvesting is manual.** The `projectIDs.csv` file must be
  created by hand using the Firefox console steps above. ChatGPT's data
  export does not include project names.
- **The JavaScript snippets may break if ChatGPT changes its page
  structure.** They rely on specific URL patterns and DOM attributes that
  could change without notice.
- **Active branch only.** When a conversation contains regenerated or
  edited responses, only the final accepted branch is included in the
  transcript. Earlier alternative responses are not captured.
- **Text content only.** Image attachments, file uploads, and other
  non-text content types are silently skipped in the transcript.

---

## Tested With

- Python 3.11
- Firefox (current release)
- ChatGPT data export format as of early 2026
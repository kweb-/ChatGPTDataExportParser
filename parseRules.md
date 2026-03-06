# ChatGPT Data Export Parsing Rules

## Overview

This document defines the rules for parsing a ChatGPT data export and transforming it into a cleaner, session-oriented archive.

The primary parser inputs are the exported conversation shard files named using the pattern `conversations-000.json`, `conversations-001.json`, and so on. Together, these files contain the account's exported conversation data. Each top-level conversation object in these files shall be treated as one session and processed according to the rules in this document.

This document defines:

- which exported files are used as parser inputs
- how sessions are identified and extracted
- how project membership is assigned and normalized
- how unmatched conversations are handled
- which output files are generated

The parser shall read all `conversations-*.json` files in the export, parse each conversation into a separate session output file, assign project membership using the authoritative `projectIDs.csv` mapping, and generate a Markdown project-membership index that groups sessions by project.

Unless otherwise stated, the `conversations-*.json` files are the authoritative source for session extraction. Supporting files such as `projectIDs.csv` provide required mapping data used during parsing.

## Project ID Mapping

- `gizmo_id` on each conversation is the authoritative lookup key against `base_project_id` in `projectIDs.csv`
- Medicare: both Medicare project IDs collapse into one output category: Medicare
- Case-insensitive category-name matching may be used only as a fallback when no project ID mapping is available
- `memory_scope` field is ignored

## Session Data Output Files

- Project ID mapping is authoritative when available
- Conversations with no matching project shall use the convention defined in the Data Convention section
- Each conversation becomes one session file
  - Session gets:
    - conversation/session identifier
    - timestamps
    - title
    - cleaned transcript content
    - project
      - normalized label from the authoritative project ID mapping
      - or null / None per Data Convention

### Session Output File Format

Each session is output as a single Markdown file. The file begins with a metadata table followed by a horizontal rule and the cleaned transcript body.

```markdown
| Field   | Value                                        |
|---------|----------------------------------------------|
| ID      | 11111111-0000-800b-0000-000000000001         |
| Title   | Flask REST API Setup                         |
| Project | Web Development                              |
| Created | 2025-02-19 16:00:00                          |
| Updated | 2025-02-19 17:00:00                          |

---

**System:**
You are an expert Python web developer...

**User:**
How do I set up a basic Flask REST API...

**Assistant:**
Here is a minimal Flask REST API with a GET endpoint...
```

### Session Filename

Slugify the conversation title using a `slugify` analog function (lowercase, unicode-normalized, spaces and invalid characters replaced with hyphens). If two conversations produce the same slug, append the first 8 characters of the conversation ID as a suffix: `flask-rest-api-setup-11111111.md`

### Transcript Cleaning

- Include `system` role messages only if they have non-empty content
- Strip `tool` role messages entirely
- Strip empty assistant placeholder nodes
- Normalize whitespace
- Strip HTML tags
- Format as prose-style exchange using bold role labels (`**User:**`, `**Assistant:**`, `**System:**`), each followed by a blank line before the message body

### Branching Conversations

Use the active branch only, reconstructed by walking backwards from `current_node` to the root, then reversing to produce chronological order.

### Timestamps

Sort and display using `update_time`. Format all timestamps as `YYYY-MM-DD HH:MM:SS`.

## Output Directory Structure

The working directory (where the script is run) is the root output directory.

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

- One subdirectory per project, named exactly as the normalized project name from `projectIDs.csv`
- Sessions with no mapped project go into `Unassigned/`
- `ProjectMembership.md` goes in the root output directory

## Data Convention

- Structured session data
  - project = null in JSON
  - project = None in Python
- Markdown membership index
  - use header `## Unassigned` for those same sessions

## Project Membership Index Output File

- The parser shall generate a separate Markdown file named `ProjectMembership.md` that lists session membership by project.
- Format:
  - Use one Markdown header per project category, for example `## Web Development`
  - Under each header, include a bulleted list of that project's sessions
  - Each session entry should include, at minimum:
    - session title
    - session identifier
    - sortable timestamp used by the parser
    - output filename for that session
- Behavior:
  - Sessions under each project must be sorted by `update_time`, most recent first
  - Include a header for sessions with no mapped project, labeled `## Unassigned`
  - Only use normalized project names from the authoritative project ID mapping
  - If a project has no sessions, omit it
  - Session line format:
    - `2025-02-19 17:00:00 | Flask REST API Setup | 11111111-0000-800b-0000-000000000001 | Web Development/flask-rest-api-setup.md`
# OSINT Patreon Workbench

A local Python and Playwright toolkit for saving individual Patreon posts, writing comment drafts and tracking manual submissions in SQLite.

## Requirements

- Python 3.10 or later
- Playwright and Chromium for browser capture (optional for the manual CLI)

## Installation (Windows PowerShell)

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
python patreon_drafts.py browse
```

Sign in normally in the opened browser, navigate to an individual post, and use `capture` in the terminal. Select the relevant browser tab and confirm the post details.

## Browser commands

| Command | Description |
| --- | --- |
| `capture` | Save metadata from one selected Patreon post. |
| `list` | List saved posts and their statuses. |
| `draft ID` | Write and save a comment for a specific post. Enter `.done` to finish or `.cancel` to discard. |
| `show ID` | Display saved post details and the draft. |
| `posted ID` | Mark a draft as manually submitted, after confirmation. |
| `quit` | Close the browser and exit. |

The application does not submit comments. Review and submit them yourself through Patreon. If access is blocked, stop.

## Manual CLI

Playwright is not required for these commands:

```powershell
python patreon_drafts.py add "https://www.patreon.com/posts/example-123456" --title "Example post"
python patreon_drafts.py list
python patreon_drafts.py draft 123456
python patreon_drafts.py show 123456
python patreon_drafts.py posted 123456
```

## Local database

The application creates `patreon_local/drafts.sqlite3` automatically using Python's built-in `sqlite3` module. Each post has a unique numeric ID, which prevents duplicate post records. Re-capturing a post updates available metadata without discarding its draft or status. Identical drafts, ignoring case and whitespace, cannot be saved for multiple posts.

| Field | SQLite type |
| --- | --- |
| `post_id` | TEXT, primary key |
| `url` | TEXT |
| `title` | TEXT |
| `published` | TEXT |
| `draft` | TEXT |
| `status` | TEXT (`saved`, `draft`, `posted`) |
| `updated_at` | TEXT (UTC ISO 8601) |

The separate `patreon_local/browser-profile/` directory holds the Chromium profile, including session data. Neither directory contents nor SQLite databases are intended for version control. A different data directory can be specified before the command:

```powershell
python patreon_drafts.py --data-dir "C:\Private\PatreonWorkbench" list
```

For backup, close the application and copy `drafts.sqlite3` to a private location. Do not share or commit the browser profile, which may contain authentication cookies. If a custom data directory is inside a repository, keep the entire directory out of version control.

## Licence

MIT. This project is not affiliated with Patreon.

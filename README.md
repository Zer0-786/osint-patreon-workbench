# OSINT Patreon Workbench

A local Python and Playwright toolkit for saving individual Patreon posts, writing comment drafts and tracking manual submissions in PostgreSQL.

## Requirements

- Python 3.10 or later
- Docker Desktop with Docker Compose
- Playwright and Chromium for browser capture (optional for the manual CLI)

## Installation (Windows PowerShell)

```powershell
Copy-Item .env.example .env
notepad .env
```

Set a unique password in `POSTGRES_PASSWORD` and save the file. Then run:

```powershell
docker compose up -d --wait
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

Docker Compose runs PostgreSQL 16. The application connects through `psycopg` and creates the `posts` table on first use. Connection settings come from `.env`; the database port is bound to localhost.

Each post has a unique numeric ID, which prevents duplicate post records. Re-capturing a post updates available metadata without discarding its draft or status. Identical drafts, ignoring case and whitespace, cannot be saved for multiple posts.

| Field | PostgreSQL type |
| --- | --- |
| `post_id` | TEXT, primary key |
| `url` | TEXT |
| `title` | TEXT |
| `published` | TEXT |
| `draft` | TEXT |
| `status` | TEXT (`saved`, `draft`, `posted`) |
| `updated_at` | TIMESTAMPTZ |

The named Docker volume `patreon_pgdata` holds the PostgreSQL data independently of the container. Restarting the application or running `docker compose down` followed by `docker compose up -d --wait` retains the records. Running `docker compose down -v` deletes the volume and its data.

The separate `patreon_local/browser-profile/` directory holds the Chromium profile, including session data. A different browser profile directory can be specified before the command:

```powershell
python patreon_drafts.py --data-dir "C:\Private\PatreonWorkbench" list
```

### Backup

With the database running, create a PostgreSQL backup:

```powershell
New-Item -ItemType Directory -Force backups
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/patreon.dump'
docker compose cp db:/tmp/patreon.dump ./backups/patreon.dump
```

Copy the backup to a private location outside Docker. The `.env` file, browser profile and backups are excluded from Git. If a custom browser profile directory is inside a repository, keep the entire directory out of version control.

Existing SQLite databases are not automatically migrated.

## Offline simulation

Run an academic simulation using five synthetic posts:

```powershell
python offline_comment_simulation.py --message "Example test message"
python -m unittest test_offline_comment_simulation
```

The script produces mock comment records in memory and prints the results as JSON. It uses no browser, network connection or database and does not accept real post URLs. The workbench's PostgreSQL data is unchanged.

## Online browser script

`online_comment_simulation.py` operates a real Chromium browser and submits the supplied message through matching comment forms. It is not an API client or a part of `patreon_drafts.py`; use it only on pages and accounts you are authorized to test. Review the page before each run, because it can submit real comments and cannot update the workbench database or Patreon post status.

Install Playwright and Chromium if they are not already available:

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Run it with the target page and message:

```powershell
python online_comment_simulation.py --url "https://example.com/your-test-page" --message "Test comment"
```

Preserve paragraph breaks with a UTF-8 text file:

```powershell
python online_comment_simulation.py --url "https://example.com/your-test-page" --message-file ".\comment.txt"
```

PowerShell can also pass multiline text directly:

```powershell
$message = @"
First paragraph.

Second paragraph.
"@
python online_comment_simulation.py --url "https://example.com/your-test-page" --message $message
```

Useful options:

```text
--message TEXT       Use a message supplied directly.
--message-file FILE  Read the complete UTF-8 message from a text file.
--input-selector CSS  Use a specific comment input selector.
--submit-selector CSS  Use a specific submit button selector.
--max N               Submit at most N comments (0 means all matches).
--wait SECONDS        Wait at least SECONDS between submissions (default: 10).
--headless            Run Chromium without a visible browser window.
```

The default input selector covers textareas, text inputs and contenteditable elements. If the page layout is unfamiliar, provide exact selectors and start with `--max 1`. The script prints a JSON summary containing the URL, input count, submitted count, skipped count and any top-level error.

The default interval is 10 seconds and `--wait` cannot be set below 10 seconds. This reduces submission rate but does not guarantee that the target site will not rate-limit or block the account.

## Licence

MIT. This project is not affiliated with Patreon.

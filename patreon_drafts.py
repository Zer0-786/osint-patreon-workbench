#!/usr/bin/env python3
"""Local Patreon post notebook and individual comment draft editor.

Python 3.10+. Browser capture is optional: pip install playwright
and python -m playwright install chromium. No comments are sent by this script.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

HOME = Path(__file__).resolve().parent / 'patreon_local'
ENV_FILE = Path(__file__).resolve().parent / '.env'
HOSTS = {'patreon.com', 'www.patreon.com'}
POST_PATH = re.compile(r'^/posts/([A-Za-z0-9_-]*?)(\d+)/?$')


def post_identity(url):
    p = urlsplit(url.strip())
    if p.scheme != 'https' or p.hostname not in HOSTS or p.username or p.password or p.port not in (None, 443):
        raise ValueError('Enter an HTTPS Patreon post URL.')
    match = POST_PATH.fullmatch(p.path)
    if not match or (match[1] and not match[1].endswith('-')):
        raise ValueError('Expected a Patreon post URL such as /posts/example-123456.')
    return match[2], 'https://www.patreon.com' + p.path.rstrip('/')


def now():
    return datetime.now(timezone.utc)


def connect():
    load_dotenv(ENV_FILE)
    password = os.getenv('POSTGRES_PASSWORD')
    if not password:
        raise ValueError('Set POSTGRES_PASSWORD in .env before starting the application.')
    db = psycopg.connect(
        host=os.getenv('POSTGRES_HOST', '127.0.0.1'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        dbname=os.getenv('POSTGRES_DB', 'patreon_workbench'),
        user=os.getenv('POSTGRES_USER', 'patreon'),
        password=password,
        connect_timeout=5,
        autocommit=True,
        row_factory=dict_row,
    )
    try:
        db.execute('''CREATE TABLE IF NOT EXISTS posts (
            post_id TEXT PRIMARY KEY, url TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '', published TEXT NOT NULL DEFAULT '',
            draft TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'saved',
            updated_at TIMESTAMPTZ NOT NULL
        )''')
    except Exception:
        db.close()
        raise
    return db


def save_post(db, url, title='', published=''):
    post_id, canonical = post_identity(url)
    with db.transaction():
        db.execute('''INSERT INTO posts(post_id, url, title, published, updated_at)
            VALUES (%s, %s, %s, %s, %s) ON CONFLICT(post_id) DO UPDATE SET
            url=excluded.url,
            title=COALESCE(NULLIF(excluded.title, ''), posts.title),
            published=COALESCE(NULLIF(excluded.published, ''), posts.published),
            updated_at=excluded.updated_at''',
            (post_id, canonical, title.strip(), published.strip(), now()))
    return post_id


def get_post(db, post_id):
    row = db.execute('SELECT * FROM posts WHERE post_id=%s', (post_id,)).fetchone()
    if row is None:
        raise ValueError('No saved post with that ID.')
    return row


def show(db, post_id):
    row = get_post(db, post_id)
    print(f"\n{row['post_id']} | {row['status']} | {row['title'] or '(no title)'}")
    print(row['url'])
    if row['published']:
        print('Published:', row['published'])
    print('\n' + (row['draft'] or '(no draft yet)') + '\n')


def list_posts(db):
    for row in db.execute('SELECT * FROM posts ORDER BY updated_at DESC'):
        print(f"{row['post_id']:>12}  {row['status']:<10}  {row['title'] or row['url']}")


def normalise(text):
    return ' '.join(text.split()).casefold()


def save_draft(db, post_id, message):
    row = get_post(db, post_id)
    if row['status'] == 'posted':
        raise ValueError('This post is already marked as posted.')
    message = message.strip()
    if not message:
        raise ValueError('Draft cannot be empty.')
    for other in db.execute('SELECT post_id, draft FROM posts WHERE post_id<>%s AND draft<>%s', (post_id, '')):
        if normalise(other['draft']) == normalise(message):
            raise ValueError(f"This draft already exists for post {other['post_id']}.")
    with db.transaction():
        db.execute("UPDATE posts SET draft=%s, status='draft', updated_at=%s WHERE post_id=%s", (message, now(), post_id))


def compose(db, post_id):
    show(db, post_id)
    if get_post(db, post_id)['status'] == 'posted':
        raise ValueError('This post is already marked as posted.')
    print('Write your comment about this specific post. Finish with .done or cancel with .cancel.')
    lines = []
    while True:
        line = input('> ')
        if line == '.cancel':
            return
        if line == '.done':
            break
        lines.append(line)
    message = '\n'.join(lines).strip()
    if not message:
        print('No changes made.')
        return
    print('\nDraft preview:\n' + message)
    if input('Save this draft? [y/N] ').strip().lower() == 'y':
        save_draft(db, post_id, message)
        print('Saved locally. Nothing was submitted to Patreon.')


def mark_posted(db, post_id):
    row = get_post(db, post_id)
    if not row['draft']:
        raise ValueError('There is no saved draft for this post.')
    if input('Have you already submitted this comment yourself? [y/N] ').lower().strip() == 'y':
        with db.transaction():
            db.execute("UPDATE posts SET status='posted', updated_at=%s WHERE post_id=%s", (now(), post_id))
        print('Marked as posted in the local database only.')


# Reads metadata only from the one post you have chosen to open in the browser.
# No automatic page traversal, network requests to private APIs, or form submission.
METADATA_JS = '''() => {
    const meta = name => document.querySelector(`meta[property="${name}"]`)?.content || '';
    const main = document.querySelector('main');
    const h1 = main?.querySelector('h1');
    const article = main?.querySelector('article');
    const times = article ? [...article.querySelectorAll('time[datetime]')] : [];
    return {
        url: location.href,
        title: h1?.innerText || meta('og:title') || '',
        published: meta('article:published_time') || (times.length === 1 ? times[0].dateTime : '')
    };
}'''


def capture(db, context):
    tabs = [(i, p) for i, p in enumerate(context.pages, 1) if not p.is_closed()]
    if not tabs:
        raise ValueError('No browser tabs open.')
    for i, page in tabs:
        print(f'{i}: {page.url}')
    choice = input('Choose the individual Patreon post tab (Enter to cancel): ').strip()
    if not choice:
        return
    page = next((p for i, p in tabs if str(i) == choice), None)
    if page is None:
        raise ValueError('Invalid tab number.')
    post_identity(page.url)
    meta = page.evaluate(METADATA_JS)
    post_identity(meta['url'])
    print('Post:', meta['url'])
    print('Title:', meta['title'] or '(unavailable)')
    print('Published:', meta['published'] or '(unavailable)')
    if input('Is this the accessible post you want to save? [y/N] ').strip().lower() != 'y':
        return
    title = input('Correct title (Enter to keep): ').strip() or meta['title']
    date = input('Correct date (Enter to keep): ').strip() or meta['published']
    print('Saved post ID:', save_post(db, meta['url'], title, date))


def browse(db, folder):
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError:
        raise ValueError('Install Playwright first: python -m pip install playwright') from None
    folder.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        context = pw.chromium.launch_persistent_context(
            str(folder / 'browser-profile'), headless=False, accept_downloads=False
        )
        try:
            page = context.pages[0] if context.pages else context.new_page()
            if page.url == 'about:blank':
                page.goto('https://www.patreon.com/', wait_until='domcontentloaded', timeout=30000)
            print('Sign in normally and open a post yourself in Chromium. If access is blocked, stop.')
            print('Commands: capture | list | draft ID | show ID | posted ID | quit')
            while True:
                parts = input('patreon> ').strip().split()
                if not parts:
                    continue
                command = parts[0].lower()
                try:
                    if command in ('quit', 'exit'):
                        break
                    elif command == 'capture' and len(parts) == 1:
                        capture(db, context)
                    elif command == 'list' and len(parts) == 1:
                        list_posts(db)
                    elif command in ('draft', 'show', 'posted') and len(parts) == 2:
                        {'draft': compose, 'show': show, 'posted': mark_posted}[command](db, parts[1])
                    else:
                        print('Commands: capture | list | draft ID | show ID | posted ID | quit')
                except (ValueError, Error) as exc:
                    print('Error:', exc)
        finally:
            context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=HOME, help='Local browser profile directory')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('browse', help='Open browser and capture one selected post at a time')
    sub.add_parser('list', help='List locally saved posts')
    add = sub.add_parser('add', help='Manually save a post URL without browser automation')
    add.add_argument('url')
    add.add_argument('--title', default='')
    add.add_argument('--published', default='')
    for name in ('draft', 'show', 'posted'):
        sub.add_parser(name).add_argument('post_id')
    args = parser.parse_args()
    folder = args.data_dir.resolve()
    try:
        with closing(connect()) as db:
            if args.command == 'browse':
                browse(db, folder)
            elif args.command == 'add':
                print('Saved post ID:', save_post(db, args.url, args.title, args.published))
            elif args.command == 'list':
                list_posts(db)
            else:
                {'draft': compose, 'show': show, 'posted': mark_posted}[args.command](db, args.post_id)
        return 0
    except (KeyboardInterrupt, EOFError):
        print('\nStopped. Previously saved drafts remain in the database.')
        return 130
    except (ValueError, psycopg.Error) as exc:
        print('Error:', exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())

# Syllo: scope

## What it is

A CLI where I journal the tasks I complete, per project, then draft a
LinkedIn post or article from a project's notes.

## Version 1

- Local-first: one program, notes in a local SQLite file. No server, no login.
- Projects, and notes that belong to a project (create, list, edit, delete).
- Draft a post or article from a project's notes with an LLM (Groq).
- The user supplies their own Groq API key through an environment variable.
- Drafts are printed for me to read and copy. Nothing is posted automatically.

## Later

- Login and sync to the cloud (needs a server).
- Reading Git history for context.
- Posting to LinkedIn through its API.
- A UI.

## Code layout

cli.py (commands) > services.py (rules) > storage.py (all SQL, local file)

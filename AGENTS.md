# RPL agent instructions

This repo is **Role-Playing Life (RPL)**: a Python MCP server, game engine, and notifier. It replaced the Wildcard Expo app on 2026-12-31; the old app is preserved at the git tag `wildcard-final`.

Read [README.md](README.md), [docs/ROADMAP.md](docs/ROADMAP.md), and [docs/decisions.md](docs/decisions.md) before writing code.

## Stack

- Python, the official MCP Python SDK (check its current docs before writing server code)
- Supabase Postgres is the source of truth; Notion is a one-way mirror

## Rules

- `rpl/engine/` has no I/O: no network, database, or clock access. Pass time and data in
- The activity log is append-only. Never edit or delete events; corrections are reversal events
- Only the engine awards XP. Every write tool takes an idempotency key
- The server makes no LLM calls
- Bundle only original themes; never add themes based on real games
- Use sample data only in tests, evals, and demos
- Follow the v1 build order in the roadmap; record new decisions in `docs/decisions.md` (newest last, with date and why)

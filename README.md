# Firangi

Firangi is a planned Android assistant. The app name is **Firangi**; its planned offline wake phrase is **“Hey Firangi”**, including pronunciation variants.

## Status: Phase 01 scaffold only

This repository contains the initial directory layout and explicitly marked placeholders. There is **no working backend, Android app, wake-word model, owner panel, authentication, billing, or integrity protection yet**. The placeholder test files contain no tests. Do not deploy this scaffold or use it to handle real accounts, payments, or secrets.

## Layout

- `backend-api/` — planned FastAPI service and MongoDB integration.
- `android-app/` — planned Kotlin/Compose Android app, package `com.firangi.agent`.
- `owner-admin-web/` — planned optional static owner panel.
- `docs/` — documentation placeholders.
- `.github/workflows/` — manual scaffold workflows; they do not build, test, sign, or release anything yet.

MongoDB is the planned database; Brevo SMTP is the planned transactional email provider. No third-party account is configured by this scaffold.

## Local development

Copy `.env.example` to `.env` and fill in values locally only when implementing the relevant service. Never commit credentials. `docker compose up -d` starts a **local MongoDB development instance only**, listening on localhost; the API is not implemented or started. Stop it with `docker compose down`. The development database has no authentication and must not be exposed to the network or used for production.

Next: Phase 02 initializes FastAPI and configuration; later phases add the remaining functionality and tests.

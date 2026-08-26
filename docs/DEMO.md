# CareGate demo guide

Use synthetic accounts only. Password for every demo user: `demo1234`.

Start either:

- Local: Postgres (`docker compose up -d db`), API on port 8001, Vite on 5173
- Full Docker: `docker compose up --build` then open http://localhost:8080

## 1. Patient login

1. Open the app and sign in as `patient@caregate.demo`
2. Confirm the patient dashboard loads (orders, reports, notifications from the API)

## 2. Diagnostic workflow

1. Log out and sign in as `doctor@caregate.demo`
2. Create or open a diagnostic order for the demo patient (Sarah Mitchell)
3. Confirm the order appears in the provider and patient portals

## 3. Lab processing

1. Sign in as `lab@caregate.demo`
2. Open the lab queue / QR workflow
3. Advance the demo test through scheduled → in progress → completed (existing UI)

## 4. Report creation

1. Still as lab, upload a **PDF** report after the test is completed
2. Confirm the patient and provider receive a report-ready notification

## 5. Provider review

1. Sign in as `doctor@caregate.demo`
2. Open the completed order and review the report metadata/summary

## 6. AI summary

1. From the provider (or patient, own record) AI summary action, request a timeline summary
2. Confirm the response is labeled advisory and lists sources
3. Confirm it does not present a diagnosis or prescription

## 7. Prior authorization

1. As provider, open or create a prior authorization for a catalog procedure (existing flow)
2. Attach or review evidence already in the demo data

## 8. AI evidence assistance

1. Run the prior-authorization assistant on that request
2. Confirm it lists evidence found/missing and does **not** set an approval decision

## 9. Insurer review

1. Sign in as `insurer@caregate.demo`
2. Open the authorization queue and the same request

## 10. Authorization decision

1. As insurer, approve or deny using the existing decision controls (human action)
2. Confirm the provider/patient see the updated status

## 11. Notification

1. Sign in as patient or provider
2. Confirm a notification appears for report-ready and/or authorization updates

## 12. Audit log

1. Sign in as `admin@caregate.demo`
2. Open audit logs
3. Confirm diagnostic, authorization, and AI actions were recorded

AI status (any signed-in role): `GET /api/ai/status` should show `active_provider: mock` unless a server-side API key is configured.

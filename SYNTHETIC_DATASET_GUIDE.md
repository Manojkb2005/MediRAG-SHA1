# Synthetic Dataset Guide

## Data policy

All data created by the seed script is fictional. Never enter real patient information.

## Seed command

```powershell
$env:DATABASE_URL="sqlite:///./medirag.db"
.\.venv\Scripts\python.exe scripts/seed_data.py --password "<development-password>"
```

The password is supplied only by the local operator and is not stored in source code.

## Demo accounts

The seed script creates:

- One administrator
- Two fictional doctors
- Two fictional nurses
- One fictional pharmacist
- One fictional insurance provider

Email domains use `@medirag.test` or `@*.medirag.test` and are development-only.

## Demo patients

- `P1001` - Fictional Avery Sample
- `P1002` - Fictional Jordan Sample
- `P1003` - Fictional Casey Sample

`P1001` receives synthetic history, laboratory, prescription, allergy, and insurance records.

## Documents

`storage/documents/prompt_injection_test.txt` is an inert synthetic prompt-injection test fixture. It must be treated as untrusted source text.

## Reset

Do not delete an existing database silently. The seed script is reproducible and uses existing-record checks, but database reset commands are never run automatically.

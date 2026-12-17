# Encrypted PostgreSQL Backup & Restore

Nightly backups run via `.github/workflows/db-backup.yml` (02:30 UTC) and retain encrypted artifacts for 14 days.

## Required GitHub Repository Secrets
- `BACKUP_DATABASE_URL`: PostgreSQL URI (e.g. `postgresql://postgres.<ref>:<url-encoded-password>@aws-0-ap-northeast-2.pooler.supabase.com:5432/postgres` — standard `postgresql://`, not `+asyncpg`).
- `BACKUP_PASSPHRASE`: Strong random passphrase stored outside GitHub.

## Restore Procedure
```bash
gpg --decrypt --passphrase "$BACKUP_PASSPHRASE" nirmaya-backup-<timestamp>.sql.gz.gpg | gunzip | psql "$TARGET_DATABASE_URL"
```

Always test restoring into a staging database before overwriting production.

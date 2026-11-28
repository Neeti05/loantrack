# M1 evidence: backend API

Raw, unedited captures from verifying milestone M1 on 2026-11-28 (WSL2 Ubuntu
22.04, Python 3.10.12 venv, PostgreSQL `postgres:16.16-alpine3.23` in a
throwaway container on `localhost:55432`). Each file shows the exact command
(`$ ...`) followed by its real output.

| File | Demonstrates |
|------|--------------|
| [01-retry-before-db.txt](01-retry-before-db.txt) | Backend started with **no database**: `/healthz` 200, `/readyz` 503, `/loans` 503; exponential backoff 1.1s → 2.3s → 4.9s → 8.8s (capped) |
| [02-retry-recovery.txt](02-retry-recovery.txt) | PostgreSQL started later; backend connects on attempt 7, migrates, opens pool, `/readyz` 200 **without a restart** |
| [03-endpoints-validation.txt](03-endpoints-validation.txt) | Seeded rows and `schema_migrations` read directly with `psql`; all four endpoints; valid POST (201); 8 invalid POSTs (422), no rows inserted; DB CHECK constraint rejecting direct SQL |
| [04-connection-pool.txt](04-connection-pool.txt) | 400 requests at 40 concurrency: PostgreSQL sessions from the backend never exceed `DB_POOL_MAX=5`; all 400 return 200 |
| [05-concurrent-migrations.txt](05-concurrent-migrations.txt) | 3 migration processes started simultaneously on an empty DB: one applies, two wait on the advisory lock and apply nothing; 6 seed rows, not 18. Edited-migration checksum and bad-filename safeguards |
| [06-db-outage-recovery.txt](06-db-outage-recovery.txt) | PostgreSQL stopped after startup: liveness stays 200, readiness 503; recovers when PostgreSQL returns |
| [07-long-outage-recovery.txt](07-long-outage-recovery.txt) | Outage longer than the pool's `reconnect_timeout` (set to 5s for the test): pool gives up a reconnect attempt, yet the same process recovers |
| [08-pytest.txt](08-pytest.txt) | 26 tests passing against PostgreSQL; with no database, 4 integration tests skip and 22 unit tests pass |
| [backend.log](backend.log) | Full backend log for tests 01–06 |
| [backend-long-outage.log](backend-long-outage.log) | Full backend log for test 07 |

## Notes on these captures

- **Test-only settings:** `DB_RETRY_MAX_DELAY=8` (default 30) to keep the
  retry demo short, and `DB_POOL_RECONNECT_TIMEOUT=5` (default 300) in test 07.
  The code paths are identical to the defaults.
- **File 03 was captured twice.** The first capture was truncated by a harness
  bug, which also explains loan id 7. See the note at the top of the file.
- **Files 02 and 06 carry a correction note** about which PID was printed.
  The conclusion (no restart) is supported by the `ps` output in the note.
- **Clock:** timestamps come from the WSL2 system clock. One retry interval in
  file 02 appears ~1.7s shorter than the logged delay, consistent with a
  wall-clock adjustment (waits use a monotonic clock). There is also a
  multi-hour gap before the second half of file 08 (no-database run).
- `served_by: KIIT00001` is the development machine's hostname. In Kubernetes
  it will be the pod name.

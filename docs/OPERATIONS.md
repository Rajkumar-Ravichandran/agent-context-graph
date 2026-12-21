# Operations

## SQLite pragmas

ACG enables **WAL** mode and **30s busy timeout** on every connection to reduce lock flakes under concurrent readers.

## Schema migrations

`acg_meta.schema_version` tracks the DB layout (currently **2**). `acg init` and other commands run migrations automatically, including upgrades from v0.1 databases without `acg_meta`.

## Backup

Preferred: portable bundle (includes revisions in v2):

```bash
acg export-bundle --db ./acg.db --namespace demo --out ./backup/demo-v2/
```

Restore:

```bash
acg import-bundle --db ./restored.db --in ./backup/demo-v2/
```

## Docker

```bash
docker compose up --build
```

Data volume mounts `./data` → `/data/acg.db`. See `docker-compose.yml`.
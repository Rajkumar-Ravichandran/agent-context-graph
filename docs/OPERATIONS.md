# Operations

## SQLite pragmas

ACG enables **WAL** mode and **30s busy timeout** on every connection to reduce lock flakes under concurrent readers.

## Schema migrations

`acg_meta.schema_version` tracks the DB layout (currently **6**). `acg init` and other commands run migrations automatically, including upgrades from v0.1 databases without `acg_meta`. Version 5 added temporal edge validity fields and an edge revision ledger. Version 6 adds local, task-scoped context feedback. Existing relationships remain in place with no historical revisions until a later upsert changes them.

## Backup

Preferred: portable bundle v3 (nodes, edges, events, node revisions, and edge revisions):

```bash
acg export-bundle --db ./acg.db --namespace demo --out ./backup/demo-v3/
```

Restore:

```bash
acg import-bundle --db ./restored.db --in ./backup/demo-v3/   # restores events + node/edge revisions
```

## S3 sync (your bucket)

```bash
acg export-bundle --db ./acg.db --namespace demo --out ./backup/demo-v2/
python scripts/sync_bundle_to_s3.py --bundle-dir ./backup/demo-v2/ --s3-uri s3://YOUR-BUCKET/acg/demo/v2/
```

Requires AWS CLI credentials; ACG does not host storage.

## HTTP OpenAPI

Read-only routes are documented in [`openapi.yaml`](openapi.yaml) (`acg serve`).

Optional bearer auth (all routes except `/health`):

```bash
export ACG_READ_TOKEN=your-token
acg serve --db ./acg.db --namespace demo
# curl -H "Authorization: Bearer your-token" 'http://127.0.0.1:8791/v1/search?q=auth&namespace=demo'
# curl 'http://127.0.0.1:8791/v1/context?namespace=demo&task=payments+auth&hybrid_embedding=true'
```

## Docker

```bash
docker compose up --build
```

Data volume mounts `./data` → `/data/acg.db`. See `docker-compose.yml`.

---
name: database-design
description: Data modelling and database design - entities and relationships, normalisation, keys, constraints, indexes, migrations and seed data. Use when designing a schema, writing migrations, or reviewing data access.
---

# Database design

## Data model document (`project/architecture/data-model.md`)

- Entity list with purpose, owner module and estimated volume.
- ER diagram (Mermaid `erDiagram`).
- For each table: columns, types, nullability, defaults, constraints, indexes.
- Data lifecycle: retention, soft vs hard delete, PII classification.

## Modelling rules

1. **Normalise to 3NF by default.** Denormalise only for a measured read-performance need, and document it.
2. **Primary keys:** surrogate keys (`bigint` identity or UUIDv7). Use natural keys only as `UNIQUE` constraints.
3. **Make the database enforce integrity:** `NOT NULL`, `UNIQUE`, `CHECK`, foreign keys with deliberate `ON DELETE` behaviour.
4. **Types:** `timestamptz` for times (store UTC), `numeric` for money (never float), `text` with a `CHECK` length rather than arbitrary `varchar(n)`, and enums only for stable sets.
5. **Standard columns:** `id`, `created_at`, `updated_at`. Add `deleted_at` only if soft delete is required.
6. **Naming:** `snake_case`, plural table names (`orders`), FKs named `<entity>_id`, indexes named `idx_<table>__<cols>`.
7. **Multi-tenancy:** if the product is multi-tenant, add `tenant_id` to every tenant-owned table and index it, starting from the first migration.

## Indexing

- Index foreign keys and the columns used in frequent `WHERE`, `JOIN` and `ORDER BY` clauses.
- Composite index column order: equality columns first, then range or sort columns.
- Don't index low-cardinality columns on their own. Every index costs write time.
- Confirm with `EXPLAIN (ANALYZE)` on realistic data before and after.

## Migrations

- Use one migration tool per project (e.g. Prisma, Drizzle, Alembic, Flyway). Never edit the schema by hand.
- Migrations are versioned, immutable once merged, and reversible where possible.
- Use expand -> migrate -> contract for breaking changes: add the new column, backfill, switch reads, then drop the old column in a later release.
- Make large backfills batched and resumable.
- Seed data: put dev and test fixtures in a separate seed script. Never put real personal data in them.

## Data access in code

- Use parameterised queries or an ORM. Never build SQL by string concatenation.
- Avoid N+1 queries: eager-load or batch.
- Use transactions for multi-step invariants, and keep them short.
- Paginate every list endpoint (cursor-based for large tables).

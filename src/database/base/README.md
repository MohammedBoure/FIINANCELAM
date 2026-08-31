# Database Base Module (`src/database/base`)

This directory contains low-level database infrastructure components, connection pooling, schema initialization, and migration engines.

## Files

- `config.py`: MySQL/MariaDB credentials and connection configuration settings.
- `connection.py`: Database connection pool manager and query execution helpers.
- `database.py`: Core database abstraction layer.
- `migrations.py`: Schema migration runner tracking and applying versioned DDLs and data migrations.
- `schema_initializer.py`: DDL queries, analytical SQL views, indexes, and initial database bootstrap logic.
- `stock_connector.py`: Integration connectors for laboratory stock and inventory synchronization.

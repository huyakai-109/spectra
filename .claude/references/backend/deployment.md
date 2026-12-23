# Build, configuration, migrations and monitoring

How the reference monolith is built, configured and watched. A change to any of these is its own task in the plan.

## Image
- `Server/Dockerfile`, multi-stage:
  - `sdk` stage restores (project files first), builds and publishes;
  - `aspnet` stage runs as `USER app` on port 8080.
- Native libraries the app needs are installed in the base stage: `libgdiplus`, and `libwkhtmltox.so` for PDF
  (DinkToPdf).
  - A new native dependency goes there.
  - Check it exists for the base image's Linux distribution.
- The SPA is served from `wwwroot` (`UseDefaultFiles`, `UseStaticFiles`, `MapFallbackToFile("index.html")`).

## Configuration
- `appsettings.json` holds the shape. Real values come from environment variables, `Section__Key` (for example
  `ConnectionStrings__MyDatabase`, `Security__Jwt__Secret`).
- Every key the code reads is a constant in `ConfigKeys`.
- A new setting:
  - add it to `ConfigKeys` and to `appsettings.json` with an empty or safe value;
  - give it to every environment as a variable;
  - write it in the plan's deployment notes.
- Never commit a real secret: connection strings, JWT secrets, client secrets, storage keys, license keys.
- Switches:
  - `EnableSwagger` shows Swagger outside Development;
  - `AutoMigration` applies migrations at startup.

## Migrations
- Created in DataAccess:
  `dotnet ef migrations add <Verb>_<What>_Table --project <Prefix>.DataAccess --startup-project <Prefix>.Server`.
- One migration per feature. Never edit a migration that has been merged; add a new one.
- Review before merge: `dotnet ef migrations script <previous> --idempotent ...`. Look for:
  - dropped or renamed columns;
  - `NOT NULL` columns added to tables that already have rows;
  - seed data (`HasData`) changes, including role claims.
- Applied at startup when `AutoMigration=true` (`app.RunMigration()` and `app.RunQuartzMigration()` for the
  scheduler's own database).
  - With several instances, only one should migrate: set the flag on one, or apply the script in the pipeline.
- A column is never renamed or dropped in the same release that stops using it:
  - release 1 adds the new column and writes both;
  - release 2 removes the old one.

## Local stack
`Docker/docker-compose.yml` starts the API with the services it depends on:
- MySQL 8.4;
- Redis (cache);
- MinIO (files);
- Loki, Prometheus and Grafana (logs and metrics).

Local passwords in the compose file are for the laptop only.

## Monitoring
- **Logs:** Serilog, read from the `Serilog` configuration section (console + Loki). Logs are also exported with
  OpenTelemetry (OTLP).
- **Traces:** OpenTelemetry for ASP.NET Core, `HttpClient` and EF Core, exported over OTLP. `ServiceName` names the
  service.
- **Metrics:** Prometheus at `/metrics` (ASP.NET Core, HTTP client, runtime, process).
- **Health:** `/healthz`.
- A new background job or outbound call logs its failures with the exception object and an id to search by. It
  never logs secrets or personal data.

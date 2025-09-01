# Data Model

The schema supports multiple versions per report and version-to-version references.

- `report` (Report)
  - `id` (PK)
  - `doc_number` (unique business identifier, format is organization-specific)

- `reportversion` (ReportVersion)
  - `id` (PK)
  - `report_id` (FK → report.id)
  - `version` (integer)
  - `title`, `authors`, `issued_date`, `summary`, `year`

- `versionreference` (VersionReference)
  - `id` (PK)
  - `source_version_id` (FK → reportversion.id)
  - `target_version_id` (FK → reportversion.id)

Notes
- The pair `(doc_number, version)` uniquely identifies a report version.
- References are directed from source version to target version.
- The frontend displays each version as a node with id `<doc_number>#v<version>`.

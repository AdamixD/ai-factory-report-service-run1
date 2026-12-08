"""Baseline: docs/generated/schema.sql as of this migration (frozen copy, ADR-0039).

Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "-- Generated from docs/data-model.md by scripts/data_model_ddl.py. Do not edit: change the model and regenerate.\n-- Dialect: PostgreSQL 16. Logical names, meanings, data classes and rules are in COMMENT ON.\n-- erwin Data Modeler: Reverse Engineer, model type Logical/Physical, database PostgreSQL, from this script.\n\nCREATE TABLE report (\n    id uuid NOT NULL,\n    consumer_id text NOT NULL,\n    report_type text NOT NULL,\n    report_format text NOT NULL,\n    template_version text NOT NULL,\n    content text NOT NULL,\n    content_size integer NOT NULL,\n    created_at timestamp with time zone NOT NULL,\n    expires_at timestamp with time zone NOT NULL,\n    CONSTRAINT pk_report PRIMARY KEY (id),\n    CONSTRAINT ck_report_consumer_id CHECK (char_length(consumer_id) BETWEEN 1 AND 200),\n    CONSTRAINT ck_report_report_type_enum CHECK (report_type IN ('formula-sheet')),\n    CONSTRAINT ck_report_report_format_enum CHECK (report_format IN ('pdf', 'csv')),\n    CONSTRAINT ck_report_template_version CHECK (template_version ~ '^[0-9]+\\.[0-9]+\\.[0-9]+$'),\n    CONSTRAINT ck_report_content_size CHECK (content_size > 0),\n    CONSTRAINT ck_report_expires_at CHECK (expires_at > created_at)\n);\nCOMMENT ON TABLE report IS 'Report: One generated document of a report type in one format, created for one consumer from the data it sent, kept until its retention period ends.';\nCOMMENT ON COLUMN report.id IS 'ID: Identifier of the report, random and not guessable.';\nCOMMENT ON COLUMN report.consumer_id IS 'Consumer ID: The OIDC `client_id` of the consumer that created the report; owned by the identity provider. Rule: the report is readable only by this consumer (BR-01); `local-dev` until authentication is enforced (BR-08).';\nCOMMENT ON COLUMN report.report_type IS 'Report Type: The report type that fixes the input data and the templates. Rule: a type with a template for the report format (BR-04).';\nCOMMENT ON COLUMN report.report_format IS 'Report Format: The file format of the report.';\nCOMMENT ON COLUMN report.template_version IS 'Template Version: The semantic version of the template that rendered the report; the service team owns the templates (BR-05). Rule: a version of the template of the report''s own type and format, never changed afterwards (BR-02, BR-06).';\nCOMMENT ON COLUMN report.content IS 'Content: The rendered file, encoded as base64; it names the people who approved the formula and decided its deviations. Class: personal. Rule: base64 of the file until core offers a binary type (AdamixD/ai-factory-core#309).';\nCOMMENT ON COLUMN report.content_size IS 'Content Size: The size of the rendered file in bytes, before encoding.';\nCOMMENT ON COLUMN report.created_at IS 'Created At: When the report was rendered and stored.';\nCOMMENT ON COLUMN report.expires_at IS 'Expires At: When the retention period of the report ends. Rule: 30 days after created_at; from then on the report is not served and the daily purge deletes it (BR-03, BR-07).';\n"


def upgrade() -> None:
    op.execute(SCHEMA)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS report CASCADE")

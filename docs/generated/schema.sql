-- Generated from docs/data-model.md by scripts/data_model_ddl.py. Do not edit: change the model and regenerate.
-- Dialect: PostgreSQL 16. Logical names, meanings, data classes and rules are in COMMENT ON.
-- erwin Data Modeler: Reverse Engineer, model type Logical/Physical, database PostgreSQL, from this script.

CREATE TABLE report (
    id uuid NOT NULL,
    consumer_id text NOT NULL,
    report_type text NOT NULL,
    report_format text NOT NULL,
    template_version text NOT NULL,
    content text NOT NULL,
    content_size integer NOT NULL,
    created_at timestamp with time zone NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    CONSTRAINT pk_report PRIMARY KEY (id),
    CONSTRAINT ck_report_consumer_id CHECK (char_length(consumer_id) BETWEEN 1 AND 200),
    CONSTRAINT ck_report_report_type_enum CHECK (report_type IN ('formula-sheet')),
    CONSTRAINT ck_report_report_format_enum CHECK (report_format IN ('pdf', 'csv')),
    CONSTRAINT ck_report_template_version CHECK (template_version ~ '^[0-9]+\.[0-9]+\.[0-9]+$'),
    CONSTRAINT ck_report_content_size CHECK (content_size > 0),
    CONSTRAINT ck_report_expires_at CHECK (expires_at > created_at)
);
COMMENT ON TABLE report IS 'Report: One generated document of a report type in one format, created for one consumer from the data it sent, kept until its retention period ends.';
COMMENT ON COLUMN report.id IS 'ID: Identifier of the report, random and not guessable.';
COMMENT ON COLUMN report.consumer_id IS 'Consumer ID: The OIDC `client_id` of the consumer that created the report; owned by the identity provider. Rule: the report is readable only by this consumer (BR-01); `local-dev` until authentication is enforced (BR-08).';
COMMENT ON COLUMN report.report_type IS 'Report Type: The report type that fixes the input data and the templates. Rule: a type with a template for the report format (BR-04).';
COMMENT ON COLUMN report.report_format IS 'Report Format: The file format of the report.';
COMMENT ON COLUMN report.template_version IS 'Template Version: The semantic version of the template that rendered the report; the service team owns the templates (BR-05). Rule: a version of the template of the report''s own type and format, never changed afterwards (BR-02, BR-06).';
COMMENT ON COLUMN report.content IS 'Content: The rendered file, encoded as base64; it names the people who approved the formula and decided its deviations. Class: personal. Rule: base64 of the file until core offers a binary type (AdamixD/ai-factory-core#309).';
COMMENT ON COLUMN report.content_size IS 'Content Size: The size of the rendered file in bytes, before encoding.';
COMMENT ON COLUMN report.created_at IS 'Created At: When the report was rendered and stored.';
COMMENT ON COLUMN report.expires_at IS 'Expires At: When the retention period of the report ends. Rule: 30 days after created_at; from then on the report is not served and the daily purge deletes it (BR-03, BR-07).';

"""document storage and extraction"""
from alembic import op

revision = "0002_documents"
down_revision = "0001_identity_and_claims"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE documents (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            claim_id UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
            original_filename VARCHAR(255) NOT NULL,
            content_type VARCHAR(128) NOT NULL,
            byte_size INTEGER NOT NULL CHECK (byte_size > 0),
            content_hash VARCHAR(64) NOT NULL,
            storage_reference VARCHAR(512) NOT NULL UNIQUE,
            idempotency_key VARCHAR(255) NOT NULL,
            processing_status VARCHAR(32) NOT NULL DEFAULT 'pending',
            failure_reason TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT documents_status_allowed CHECK (processing_status IN ('pending', 'completed', 'failed')),
            CONSTRAINT uq_documents_claim_hash UNIQUE (claim_id, content_hash),
            CONSTRAINT uq_documents_claim_idempotency UNIQUE (claim_id, idempotency_key)
        )
    """)
    op.execute("CREATE INDEX ix_documents_claim_id ON documents(claim_id)")
    op.execute("CREATE INDEX ix_documents_content_hash ON documents(content_hash)")
    op.execute("CREATE INDEX ix_documents_processing_status ON documents(processing_status)")
    op.execute("""
        CREATE TABLE document_versions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            version_number INTEGER NOT NULL CHECK (version_number > 0),
            extractor_version VARCHAR(64) NOT NULL,
            extracted_text_reference VARCHAR(512) NOT NULL UNIQUE,
            page_count INTEGER NOT NULL CHECK (page_count >= 0),
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT uq_document_versions_number UNIQUE (document_id, version_number)
        )
    """)
    op.execute("CREATE INDEX ix_document_versions_document_id ON document_versions(document_id)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS document_versions")
    op.execute("DROP TABLE IF EXISTS documents")

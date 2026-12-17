"""document chunks and embeddings"""
from alembic import op

revision = "0003_document_chunks"
down_revision = "0002_documents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE document_chunks (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            document_version_id UUID NOT NULL REFERENCES document_versions(id) ON DELETE CASCADE,
            page_number INTEGER NOT NULL CHECK (page_number > 0),
            ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
            text TEXT NOT NULL,
            token_estimate INTEGER NOT NULL CHECK (token_estimate >= 0),
            embedding_model_id VARCHAR(128) NOT NULL,
            embedding vector(384) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT uq_document_chunks_version_ordinal UNIQUE (document_version_id, ordinal)
        )
    """)
    op.execute("CREATE INDEX ix_document_chunks_document_version_id ON document_chunks(document_version_id)")
    op.execute("CREATE INDEX ix_document_chunks_embedding_hnsw ON document_chunks USING hnsw (embedding vector_cosine_ops)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS document_chunks")

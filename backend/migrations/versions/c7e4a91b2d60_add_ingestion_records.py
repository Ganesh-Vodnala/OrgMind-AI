
"""add ingestion records

Revision ID: c7e4a91b2d60
Revises: 269f5fd89e16
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c7e4a91b2d60"
down_revision: Union[str, Sequence[str], None] = "269f5fd89e16"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ingestion_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("contributor_id", sa.Integer(), nullable=True),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.Column("source_metadata", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("sync_status", sa.String(20), nullable=False),
        sa.Column("knowledge_source_id", sa.Integer(), nullable=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("last_attempt_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),

        sa.ForeignKeyConstraint(
            ["knowledge_source_id"],
            ["knowledge_sources.id"],
            name="fk_ingestion_records_knowledge_source",
        ),

        sa.CheckConstraint(
            "status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
            name="ck_ingestion_records_status",
        ),

        sa.CheckConstraint(
            "sync_status IN "
            "('NOT_STARTED', 'PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
            name="ck_ingestion_records_sync_status",
        ),

        sa.CheckConstraint(
            "attempt_count >= 0",
            name="ck_ingestion_records_attempt_count",
        ),

        sa.CheckConstraint(
            "max_attempts > 0",
            name="ck_ingestion_records_max_attempts",
        ),
    )

    op.create_index(
        "ix_ingestion_records_id",
        "ingestion_records",
        ["id"],
    )

    op.create_index(
        "ix_ingestion_records_knowledge_source_id",
        "ingestion_records",
        ["knowledge_source_id"],
    )

    op.create_index(
        "ix_ingestion_records_status_created_at",
        "ingestion_records",
        ["status", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_ingestion_records_status_created_at",
        table_name="ingestion_records",
    )

    op.drop_index(
        "ix_ingestion_records_knowledge_source_id",
        table_name="ingestion_records",
    )

    op.drop_index(
        "ix_ingestion_records_id",
        table_name="ingestion_records",
    )

    op.drop_table("ingestion_records")

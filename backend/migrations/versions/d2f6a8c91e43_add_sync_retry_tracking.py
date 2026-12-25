
from alembic import op
import sqlalchemy as sa


revision = "d2f6a8c91e43"
down_revision = "c7e4a91b2d60"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "ingestion_records",
        sa.Column(
            "sync_attempt_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )

    op.add_column(
        "ingestion_records",
        sa.Column(
            "max_sync_attempts",
            sa.Integer(),
            nullable=False,
            server_default="5",
        ),
    )

    op.add_column(
        "ingestion_records",
        sa.Column(
            "sync_last_error",
            sa.Text(),
            nullable=True,
        ),
    )

    op.add_column(
        "ingestion_records",
        sa.Column(
            "sync_last_attempt_at",
            sa.DateTime(),
            nullable=True,
        ),
    )

    op.create_check_constraint(
        "ck_ingestion_records_sync_attempt_count",
        "ingestion_records",
        "sync_attempt_count >= 0",
    )

    op.create_check_constraint(
        "ck_ingestion_records_max_sync_attempts",
        "ingestion_records",
        "max_sync_attempts > 0",
    )

    op.alter_column(
        "ingestion_records",
        "sync_attempt_count",
        server_default=None,
    )

    op.alter_column(
        "ingestion_records",
        "max_sync_attempts",
        server_default=None,
    )


def downgrade():
    op.drop_constraint(
        "ck_ingestion_records_max_sync_attempts",
        "ingestion_records",
        type_="check",
    )

    op.drop_constraint(
        "ck_ingestion_records_sync_attempt_count",
        "ingestion_records",
        type_="check",
    )

    op.drop_column(
        "ingestion_records",
        "sync_last_attempt_at",
    )

    op.drop_column(
        "ingestion_records",
        "sync_last_error",
    )

    op.drop_column(
        "ingestion_records",
        "max_sync_attempts",
    )

    op.drop_column(
        "ingestion_records",
        "sync_attempt_count",
    )

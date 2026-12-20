
"""add composite entity identity constraints

Revision ID: 269f5fd89e16
Revises: 9fd6edbbf9c1
"""

from typing import Sequence, Union

from alembic import op


revision: str = "269f5fd89e16"
down_revision: Union[str, Sequence[str], None] = "9fd6edbbf9c1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_entities_canonical_name_entity_type",
        "entities",
        ["canonical_name", "entity_type"],
    )

    op.create_unique_constraint(
        "uq_entity_aliases_entity_canonical_alias",
        "entity_aliases",
        ["entity_id", "canonical_alias"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_entity_aliases_entity_canonical_alias",
        "entity_aliases",
        type_="unique",
    )

    op.drop_constraint(
        "uq_entities_canonical_name_entity_type",
        "entities",
        type_="unique",
    )

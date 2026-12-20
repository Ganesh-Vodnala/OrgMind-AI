
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.entity import Entity
from app.models.entity_alias import EntityAlias
from app.services.entity_normalization_service import (
    EntityNormalizationService,
)


class EntityAliasRepository:

    @staticmethod
    def find_by_canonical_alias(
        db: Session,
        canonical_alias: str,
        entity_type: str,
    ) -> EntityAlias | None:

        statement = (
            select(EntityAlias)
            .join(Entity, Entity.id == EntityAlias.entity_id)
            .where(
                EntityAlias.canonical_alias == canonical_alias,
                Entity.entity_type == entity_type,
            )
        )

        return db.execute(statement).scalars().first()

    @staticmethod
    def create(
        db: Session,
        entity_id: int,
        alias: str,
    ) -> EntityAlias:

        canonical_alias = EntityNormalizationService.normalize(alias)

        if not canonical_alias:
            raise ValueError("Alias cannot be empty.")

        statement = (
            insert(EntityAlias)
            .values(
                entity_id=entity_id,
                alias=alias.strip(),
                canonical_alias=canonical_alias,
            )
            .on_conflict_do_nothing(
                constraint="uq_entity_aliases_entity_canonical_alias"
            )
            .returning(EntityAlias.id)
        )

        alias_id = db.execute(statement).scalar_one_or_none()

        if alias_id is None:
            existing_alias = db.execute(
                select(EntityAlias).where(
                    EntityAlias.entity_id == entity_id,
                    EntityAlias.canonical_alias == canonical_alias,
                )
            ).scalar_one_or_none()

            if existing_alias is None:
                raise RuntimeError(
                    "Alias creation conflicted, but the existing "
                    "alias could not be retrieved."
                )

            return existing_alias

        entity_alias = db.get(EntityAlias, alias_id)

        if entity_alias is None:
            raise RuntimeError("Created alias could not be retrieved.")

        return entity_alias

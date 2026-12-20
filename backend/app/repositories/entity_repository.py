
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.entity import Entity
from app.services.entity_normalization_service import (
    EntityNormalizationService,
)


class EntityRepository:

    @staticmethod
    def canonicalize(name: str) -> str:
        return EntityNormalizationService.normalize(name)

    @staticmethod
    def find_by_canonical_name(
        db: Session,
        canonical_name: str,
        entity_type: str,
    ) -> Entity | None:
        statement = select(Entity).where(
            Entity.canonical_name == canonical_name,
            Entity.entity_type == entity_type,
        )

        return db.execute(statement).scalar_one_or_none()

    @staticmethod
    def find_by_entity_type(
        db: Session,
        entity_type: str,
    ) -> list[Entity]:
        statement = select(Entity).where(
            Entity.entity_type == entity_type
        )

        return list(db.execute(statement).scalars().all())

    @staticmethod
    def create(
        db: Session,
        name: str,
        entity_type: str,
    ) -> Entity:
        canonical_name = EntityRepository.canonicalize(name)

        if not canonical_name:
            raise ValueError("Entity name cannot be empty.")

        if not entity_type:
            raise ValueError("Entity type cannot be empty.")

        statement = (
            insert(Entity)
            .values(
                name=name.strip(),
                entity_type=entity_type,
                canonical_name=canonical_name,
            )
            .on_conflict_do_nothing(
                constraint="uq_entities_canonical_name_entity_type"
            )
            .returning(Entity.id)
        )

        entity_id = db.execute(statement).scalar_one_or_none()

        if entity_id is None:
            entity = EntityRepository.find_by_canonical_name(
                db,
                canonical_name,
                entity_type,
            )

            if entity is None:
                raise RuntimeError(
                    "Entity creation conflicted, but the existing "
                    "entity could not be retrieved."
                )

            return entity

        entity = db.get(Entity, entity_id)

        if entity is None:
            raise RuntimeError(
                "Created entity could not be retrieved."
            )

        return entity

    @staticmethod
    def get_or_create(
        db: Session,
        name: str,
        entity_type: str,
    ) -> Entity:
        canonical_name = EntityRepository.canonicalize(name)

        if not canonical_name:
            raise ValueError("Entity name cannot be empty.")

        existing_entity = EntityRepository.find_by_canonical_name(
            db,
            canonical_name,
            entity_type,
        )

        if existing_entity is not None:
            return existing_entity

        return EntityRepository.create(
            db,
            name,
            entity_type,
        )

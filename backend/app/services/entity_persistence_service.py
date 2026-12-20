
from sqlalchemy.orm import Session

from app.models.entity import Entity
from app.models.entity_mention import EntityMention
from app.models.text_chunk import TextChunk

from app.repositories.entity_repository import EntityRepository

from app.services.entity_resolution_service import (
    EntityResolutionService,
)
from app.services.entity_type_normalization_service import (
    EntityTypeNormalizationService,
)


class EntityPersistenceService:

    @staticmethod
    def persist_entities(
        db: Session,
        processing_chunks,
        db_chunks: list[TextChunk],
    ) -> list[Entity]:

        persisted_entities = []

        db_chunk_map = {
            chunk.chunk_index: chunk
            for chunk in db_chunks
        }

        for processing_chunk in processing_chunks:

            db_chunk = db_chunk_map.get(
                processing_chunk.chunk_index
            )

            if db_chunk is None:
                continue

            for extracted_entity in processing_chunk.entities:

                normalized_type = (
                    EntityTypeNormalizationService.normalize(
                        extracted_entity.entity_type
                    )
                )

                resolution_result = EntityResolutionService.resolve(
                    db=db,
                    name=extracted_entity.text,
                    entity_type=normalized_type,
                )

                entity = resolution_result.entity

                if entity is None:
                    entity = EntityRepository.get_or_create(
                        db=db,
                        name=extracted_entity.text,
                        entity_type=normalized_type,
                    )

                mention = EntityMention(
                    entity_id=entity.id,
                    text_chunk_id=db_chunk.id,
                    text=extracted_entity.text,
                    start_offset=extracted_entity.start_offset,
                    end_offset=extracted_entity.end_offset,
                    confidence=extracted_entity.confidence,
                )

                db.add(mention)
                persisted_entities.append(entity)

        db.flush()

        return persisted_entities

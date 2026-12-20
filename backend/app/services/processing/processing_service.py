from app.engines.processing.cleaners.implementations.basic_text_cleaner import (
    BasicTextCleaner
)

from app.engines.processing.chunkers.implementations.fixed_size_chunker import (
    FixedSizeChunker
)

from app.engines.processing.entity_extractors.implementations.basic_entity_extractor import (
    BasicEntityExtractor
)

from app.engines.processing.relationship_extractors.implementations.basic_relationship_extractor import (
    BasicRelationshipExtractor
)

from app.engines.processing.metadata_generators.implementations.basic_metadata_generator import (
    BasicMetadataGenerator
)

from app.engines.processing.classifiers.implementations.basic_knowledge_classifier import (
    BasicKnowledgeClassifier
)

from app.engines.processing.embedders.implementations.local_embedding_generator import (
    LocalEmbeddingGenerator
)

from app.engines.processing.models.processed_document import (
    ProcessedDocument
)
from app.engines.processing.entity_extractors.implementations.ai_entity_extractor import (
    AIEntityExtractor
)

from app.engines.processing.entity_extractors.entity_merge_service import (
    EntityMergeService
)

from app.engines.intelligence.providers.local_llm_provider import (
    LocalLLMProvider
)

from app.engines.processing.relationship_extractors.implementations.ai_relationship_extractor import (
    AIRelationshipExtractor
)

from app.engines.processing.relationship_extractors.relationship_merge_service import (
    RelationshipMergeService
)

from app.engines.processing.relationship_extractors.relationship_provenance_service import (
    RelationshipProvenanceService
)

from app.engines.processing.fact_extractors.implementations.ai_fact_extractor import (
    AIFactExtractor
)

from app.engines.processing.fact_extractors.fact_validation_service import (
    FactValidationService
)

from app.engines.processing.fact_extractors.fact_provenance_service import (
    FactProvenanceService
)

class ProcessingService:

    def __init__(self):

        self.cleaner = BasicTextCleaner()

        self.chunker = FixedSizeChunker()

        self.entity_extractor = BasicEntityExtractor()

        self.llm_provider = LocalLLMProvider()

        self.ai_entity_extractor = AIEntityExtractor(
        self.llm_provider
        )

        self.relationship_extractor = BasicRelationshipExtractor()

        self.ai_relationship_extractor = AIRelationshipExtractor(
            self.llm_provider
        )
        self.ai_fact_extractor = AIFactExtractor(
            self.llm_provider
        )
        self.metadata_generator = BasicMetadataGenerator()

        self.knowledge_classifier = BasicKnowledgeClassifier()

        self.embedding_generator = LocalEmbeddingGenerator()

    def process(self, text: str) -> ProcessedDocument:

        # Step 1: Clean the text
        cleaned_text = self.cleaner.clean(text)

        # Step 2: Split text into chunks
        chunks = self.chunker.chunk(cleaned_text)

        # Step 3: Extract entities
        basic_entities = self.entity_extractor.extract(
            cleaned_text
        )
        ai_entities = self.ai_entity_extractor.extract(
            cleaned_text
        )

        entities = EntityMergeService.merge(
            basic_entities + ai_entities
        )
        
        # Step 4: Attach entities to their chunks
        for chunk in chunks:

            for entity in entities:

                if (
                    entity.start_offset >= chunk.start_offset
                    and entity.end_offset <= chunk.end_offset
                ):
                    chunk.entities.append(entity)

        # Step 5: Extract relationships
        basic_relationships = self.relationship_extractor.extract(
            cleaned_text,
            entities
        )

        ai_relationships = self.ai_relationship_extractor.extract(
            cleaned_text,
            entities
        )

        relationships = RelationshipMergeService.merge(
            basic_relationships + ai_relationships
        )

        relationships = RelationshipProvenanceService.assign_chunk_indices(
            relationships,
            chunks
        )
        # Step 6: Extract facts
        extracted_facts = self.ai_fact_extractor.extract(
            cleaned_text
        )

        # Step 7: Validate facts
        fact_validation_result = FactValidationService.validate(
            extracted_facts,
            cleaned_text
        )

        # Step 8: Assign fact provenance
        facts = FactProvenanceService.assign_chunk_indices(
            fact_validation_result.valid_facts,
            chunks
        )
        # Step 9: Generate metadata
        metadata = self.metadata_generator.generate(
            cleaned_text,
            entities,
            relationships
        )

        # Step 10: Classify knowledge
        classification = self.knowledge_classifier.classify(
            cleaned_text
        )

        # Step 11: Generate embeddings
        chunk_texts = [
            chunk.content
            for chunk in chunks
        ]

        embeddings = self.embedding_generator.generate(
            chunk_texts
        )

        # Step 12: Attach embeddings to chunks
        for chunk, embedding in zip(
            chunks,
            embeddings
        ):
            chunk.embedding = embedding

        # Step 13: Return complete processed document
        return ProcessedDocument(
            cleaned_text=cleaned_text,
            chunks=chunks,
            facts=facts,
            relationships=relationships,
            metadata=metadata,
            classification=classification
        )

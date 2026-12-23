
import re
from typing import List

from app.engines.processing.models.entity import Entity
from app.engines.processing.models.relationship import Relationship

from app.engines.processing.relationship_extractors.base.base_relationship_extractor import (
    BaseRelationshipExtractor
)


class BasicRelationshipExtractor(BaseRelationshipExtractor):

    RELATIONSHIP_PATTERNS = {
        "USES": r"\buses\b",
        "USED_BY": r"\bused by\b",
        "DEPENDS_ON": r"\bdepends on\b",
        "DESIGNED": r"\bdesigned\b",
        "CREATED": r"\bcreated\b",
        "OWNS": r"\bowns\b",
        "MAINTAINS": r"\bmaintains\b",
    }

    CLAUSE_BOUNDARIES = re.compile(
        r"\s+(?:and|but|while|whereas|then)\s+|;",
        re.IGNORECASE
    )

    def extract(
        self,
        text: str,
        entities: List[Entity]
    ) -> List[Relationship]:

        relationships = []

        if not text or not text.strip() or not entities:
            return relationships

        for sentence_match in re.finditer(
            r"[^.!?]+[.!?]?",
            text
        ):

            raw_sentence = sentence_match.group()

            leading_whitespace = len(raw_sentence) - len(
                raw_sentence.lstrip()
            )

            sentence = raw_sentence.strip()

            if not sentence:
                continue

            sentence_start = (
                sentence_match.start() + leading_whitespace
            )

            clause_start = 0

            boundaries = list(
                self.CLAUSE_BOUNDARIES.finditer(sentence)
            )

            clause_ranges = []

            for boundary in boundaries:
                clause_ranges.append(
                    (clause_start, boundary.start())
                )
                clause_start = boundary.end()

            clause_ranges.append(
                (clause_start, len(sentence))
            )

            for start, end in clause_ranges:

                raw_clause = sentence[start:end]

                clause_leading = len(raw_clause) - len(
                    raw_clause.lstrip()
                )

                clause = raw_clause.strip()

                if not clause:
                    continue

                absolute_start = (
                    sentence_start + start + clause_leading
                )

                absolute_end = absolute_start + len(clause)

                clause_entities = [
                    entity
                    for entity in entities
                    if (
                        entity.start_offset >= absolute_start
                        and entity.end_offset <= absolute_end
                    )
                ]

                if len(clause_entities) < 2:
                    continue

                clause_entities.sort(
                    key=lambda entity: entity.start_offset
                )

                for relationship_type, pattern in (
                    self.RELATIONSHIP_PATTERNS.items()
                ):

                    match = re.search(
                        pattern,
                        clause,
                        re.IGNORECASE
                    )

                    if not match:
                        continue

                    absolute_verb_start = (
                        absolute_start + match.start()
                    )

                    absolute_verb_end = (
                        absolute_start + match.end()
                    )

                    before = [
                        entity
                        for entity in clause_entities
                        if entity.end_offset <= absolute_verb_start
                    ]

                    after = [
                        entity
                        for entity in clause_entities
                        if entity.start_offset >= absolute_verb_end
                    ]

                    if not before or not after:
                        continue

                    source_entity = before[-1]
                    target_entity = after[0]

                    if relationship_type == "USED_BY":
                        source_entity, target_entity = (
                            target_entity,
                            source_entity
                        )

                    relationships.append(
                        Relationship(
                            source_entity=source_entity,
                            target_entity=target_entity,
                            relationship_type=relationship_type,
                            evidence=clause
                        )
                    )

                    break

        return relationships

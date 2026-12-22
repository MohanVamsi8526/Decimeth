
import re

from pydantic import BaseModel
from core.llm_provider import LLMProvider


class ParsedDecision(BaseModel):

    intent: str
    category: str
    entities: list[str]
    constraints: list[str]
    search_terms: list[str]


class DecisionParser:

    def __init__(self):

        self.provider = LLMProvider()

    def parse(self, decision: str) -> ParsedDecision:

        if not decision.strip():
            raise ValueError("Decision cannot be empty")

        prompt = f"""
You are a software engineering decision parser.

Analyze the engineering decision below.

Extract:

1. Intent
2. Engineering category
3. Technical entities
4. Explicit constraints
5. Repository search terms

Search terms must help retrieve relevant
source files, functions, classes and modules.

Do not invent constraints.

Engineering decision:
{decision}
"""

        print(
            "[DecisionParser] Parsing with NVIDIA...",
            flush=True
        )

        try:

            parsed = self.provider.generate(
                prompt,
                ParsedDecision
            )

            print(
                "[DecisionParser] Parsing successful",
                flush=True
            )

            return parsed

        except Exception as error:

            print(
                f"[DecisionParser] NVIDIA error: {error}",
                flush=True
            )

            print(
                "[DecisionParser] Using deterministic fallback",
                flush=True
            )

            return self.fallback_parse(decision)

    def fallback_parse(self, decision):

        text = decision.lower()

        categories = {
            "Performance Optimization": [
                "cache", "caching", "redis",
                "performance", "latency", "optimization"
            ],
            "Security": [
                "authentication", "authorization",
                "jwt", "oauth", "security", "encryption"
            ],
            "Database": [
                "database", "mongodb", "postgresql",
                "mysql", "schema", "migration", "query"
            ],
            "Architecture": [
                "microservice", "refactor", "architecture",
                "monolith", "service"
            ],
            "Real-Time Communication": [
                "socket", "websocket", "yjs",
                "synchronization", "collaboration"
            ],
            "Testing": [
                "test", "testing", "coverage", "pytest"
            ],
            "Deployment": [
                "docker", "deployment", "kubernetes",
                "ci/cd", "pipeline"
            ]
        }

        category = "General Engineering Change"
        entities = []

        for name, keywords in categories.items():

            matched = [
                keyword for keyword in keywords
                if keyword in text
            ]

            if matched:

                if not entities:
                    category = name

                entities.extend(matched)

        stop_words = {
            "the", "and", "for", "with", "from",
            "into", "that", "this", "using", "should",
            "implement", "add", "replace", "change",
            "need", "improve", "existing", "to",
            "a", "an", "of", "in", "is", "be"
        }

        words = re.findall(
            r"[a-zA-Z][a-zA-Z0-9_-]*",
            text
        )

        search_terms = [
            word for word in words
            if word not in stop_words
            and len(word) > 2
        ]

        search_terms = list(dict.fromkeys(
            entities + search_terms
        ))

        return ParsedDecision(
            intent=decision,
            category=category,
            entities=list(dict.fromkeys(entities)),
            constraints=[],
            search_terms=search_terms[:20]
        )

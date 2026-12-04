import json
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
)
from sentence_transformers import SentenceTransformer

from app.config import (
    VECTOR_DIR,
    RUNBOOK_DIR,
    EMBEDDING_MODEL,
    COLLECTION_NAME,
)
from app.models import Runbook, RetrievedRunbook


class KnowledgeBase:

    def __init__(self):
        self.model = SentenceTransformer(EMBEDDING_MODEL)

        self.client = QdrantClient(
            path=str(VECTOR_DIR)
        )

        self.dimension = self.model.get_embedding_dimension()

        self.initialize_collection()

    def initialize_collection(self):
        if not self.client.collection_exists(
            COLLECTION_NAME
        ):
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=self.dimension,
                    distance=Distance.COSINE,
                ),
            )

    @staticmethod
    def runbook_to_text(runbook: Runbook) -> str:
        return " ".join([
            runbook.title,
            runbook.service,
            *runbook.symptoms,
            *runbook.possible_causes,
            *runbook.remediation_steps,
        ])

    def index_runbooks(self) -> int:
        path = RUNBOOK_DIR / "runbooks.json"

        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        runbooks = [
            Runbook.model_validate(item)
            for item in data
        ]

        texts = [
            self.runbook_to_text(runbook)
            for runbook in runbooks
        ]

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
        )

        points = []

        for runbook, embedding in zip(
            runbooks, embeddings
        ):
            point_id = str(
                uuid5(NAMESPACE_URL, runbook.runbook_id)
            )

            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding.tolist(),
                    payload=runbook.model_dump(mode="json"),
                )
            )

        self.client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True,
        )

        return len(points)

    def search(
        self,
        query: str,
        top_k: int = 3,
    ) -> list[RetrievedRunbook]:

        vector = self.model.encode(
            query,
            normalize_embeddings=True,
        ).tolist()

        results = self.client.query_points(
            collection_name=COLLECTION_NAME,
            query=vector,
            limit=top_k,
            with_payload=True,
        ).points

        return [
            RetrievedRunbook(
                runbook=Runbook.model_validate(
                    result.payload
                ),
                relevance_score=round(result.score, 4),
            )
            for result in results
        ]

    def close(self):
        self.client.close()
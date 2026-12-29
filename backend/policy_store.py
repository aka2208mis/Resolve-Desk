from pathlib import Path

import chromadb
from chromadb.api.types import Documents, Embeddings


class HashEmbedding:
    def __call__(self, input: Documents) -> Embeddings:
        vectors = []
        for text in input:
            vector = [0.0] * 128
            for token in text.lower().replace(":", " ").replace("-", " ").split():
                key = sum((index + 1) * ord(char) for index, char in enumerate(token)) % 128
                vector[key] += 1.0
            norm = sum(value * value for value in vector) ** 0.5
            vectors.append([value / norm if norm else 0.0 for value in vector])
        return vectors

    def name(self):
        return "deterministic-local-policy-hash"


class PolicyStore:
    def __init__(self):
        root = Path(__file__).resolve().parent.parent
        persist_dir = root / "chroma"
        self.client = chromadb.PersistentClient(path=str(persist_dir))
        self.collection = self.client.get_or_create_collection(
            "shop_policies",
            embedding_function=HashEmbedding(),
        )
        policy_dir = root / "data" / "policies"
        for policy_file in policy_dir.glob("*.txt"):
            text = policy_file.read_text(encoding="utf-8")
            name_line = next((line for line in text.splitlines() if line.startswith("Name:")), "")
            name = name_line.replace("Name:", "").strip()
            existing = self.collection.get(ids=[policy_file.stem])
            if not existing["ids"]:
                self.collection.add(
                    ids=[policy_file.stem],
                    documents=[text],
                    metadatas=[{"name": name, "file": policy_file.name}],
                )

    def search(self, question, limit=2):
        result = self.collection.query(query_texts=[question], n_results=limit)
        matches = []
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        for document, metadata in zip(documents, metadatas):
            matches.append({"name": metadata.get("name", "Shop policy"), "text": document})
        return matches

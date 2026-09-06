"""
chroma_cloud_memory.py - Chroma Cloud Integration for Cosmo AI
Supports Dense + Sparse Hybrid Search with Reciprocal Rank Fusion (RRF),
16 KiB document chunking, GroupBy deduplication, and collection sharding.
"""

import os
import uuid
import datetime
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

import chromadb
from chromadb import Schema, SparseVectorIndexConfig, K, Knn, Rrf, Search
from chromadb.api import GroupBy, MinK
from chromadb.utils.embedding_functions import (
    ChromaCloudQwenEmbeddingFunction,
    ChromaCloudSpladeEmbeddingFunction
)
from chromadb.utils.embedding_functions.chroma_cloud_qwen_embedding_function import (
    ChromaCloudQwenEmbeddingModel
)

load_dotenv()

CHROMA_HOST = os.getenv("CHROMA_HOST", "api.trychroma.com")
CHROMA_API_KEY = os.getenv("CHROMA_API_KEY", "ck-BTL5ysAKazYMv1XdEoY1TCCxV5RgWVHutYtnQDjq8sEs")
CHROMA_TENANT = os.getenv("CHROMA_TENANT", "3608cf70-c4e9-416b-bd67-6e38a4fff985")
CHROMA_DATABASE = os.getenv("CHROMA_DATABASE", "cosmo")

MAX_CHUNK_BYTES = 12000  # Chroma limits each record to 16 KiB; 12KB provides safe headroom


class CosmoMemory:
    """
    Manages sharded long-term memory in Chroma Cloud:
    - cosmo_user_preferences: identity, favorites, preferred apps, habits
    - cosmo_notes_reminders: user notes, tasks, reminders
    - cosmo_execution_history: cached multi-step plans for fast agent reuse
    """

    def __init__(self):
        self.api_key = CHROMA_API_KEY
        self.tenant = CHROMA_TENANT
        self.database = CHROMA_DATABASE

        self.client = chromadb.CloudClient(
            api_key=self.api_key,
            tenant=self.tenant,
            database=self.database
        )

        # Initialize Embedding Functions
        try:
            self.sparse_ef = ChromaCloudSpladeEmbeddingFunction(api_key_env_var="CHROMA_API_KEY")
            self.dense_ef = ChromaCloudQwenEmbeddingFunction(
                model=ChromaCloudQwenEmbeddingModel.QWEN3_EMBEDDING_0p6B,
                task="nl_to_code",
                api_key_env_var="CHROMA_API_KEY"
            )
        except Exception as e:
            print(f"[Chroma Cloud] Warning initializing embedding functions: {e}")
            self.sparse_ef = None
            self.dense_ef = None

        # Build schema for hybrid search
        self.schema = None
        if self.sparse_ef:
            try:
                self.schema = Schema()
                self.schema.create_index(
                    config=SparseVectorIndexConfig(
                        source_key=K.DOCUMENT,
                        embedding_function=self.sparse_ef
                    ),
                    key="sparse_embedding"
                )
            except Exception as e:
                print(f"[Chroma Cloud] Notice configuring Schema: {e}")
                self.schema = None

        # Initialize collections
        self.pref_col = self._get_or_create("cosmo_user_preferences")
        self.notes_col = self._get_or_create("cosmo_notes_reminders")
        self.plans_col = self._get_or_create("cosmo_execution_history")

    def _get_or_create(self, col_name: str):
        """Creates or gets collection with dense+sparse schema, falling back cleanly if needed."""
        try:
            if self.schema:
                return self.client.get_or_create_collection(
                    name=col_name,
                    schema=self.schema
                )
            elif self.dense_ef:
                return self.client.get_or_create_collection(
                    name=col_name,
                    embedding_function=self.dense_ef
                )
            else:
                return self.client.get_or_create_collection(name=col_name)
        except Exception as e:
            # Fallback to standard collection without custom schema
            return self.client.get_or_create_collection(name=col_name)

    @staticmethod
    def chunk_document(text: str, max_bytes: int = MAX_CHUNK_BYTES) -> List[str]:
        """
        Line-based chunking adhering to Chroma's 16 KiB limit per document.
        """
        if len(text.encode("utf-8")) <= max_bytes:
            return [text]

        chunks = []
        current_chunk = []
        current_bytes = 0

        for line in text.splitlines(keepends=True):
            line_bytes = len(line.encode("utf-8"))
            if current_bytes + line_bytes > max_bytes and current_chunk:
                chunks.append("".join(current_chunk).strip())
                current_chunk = [line]
                current_bytes = line_bytes
            else:
                current_chunk.append(line)
                current_bytes += line_bytes

        if current_chunk:
            chunks.append("".join(current_chunk).strip())

        return chunks

    def add_document(
        self,
        collection,
        doc_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Chunks and upserts document into Chroma Cloud with doc_id and chunk_index metadata.
        """
        chunks = self.chunk_document(text)
        metadata = metadata or {}

        ids = []
        documents = []
        metadatas = []

        for idx, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk_{idx}" if len(chunks) > 1 else doc_id
            chunk_meta = dict(metadata)
            chunk_meta["doc_id"] = doc_id
            chunk_meta["chunk_index"] = idx
            chunk_meta["total_chunks"] = len(chunks)
            chunk_meta["created_at"] = datetime.datetime.now().isoformat()

            ids.append(chunk_id)
            documents.append(chunk)
            metadatas.append(chunk_meta)

        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )

    def hybrid_search(
        self,
        collection,
        query: str,
        limit: int = 3,
        use_group_by: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Executes hybrid search using Reciprocal Rank Fusion (RRF) combining dense
        and sparse rankings, with GroupBy deduplication across chunks.
        Falls back to standard query if Search API is unsupported on collection.
        """
        try:
            # 1. Attempt Search API with RRF
            rrf_ranks = [
                Knn(query=query, return_rank=True)
            ]
            if self.sparse_ef:
                rrf_ranks.append(Knn(query=query, key="sparse_embedding", return_rank=True))

            search_obj = Search().rank(Rrf(rrf_ranks)).limit(limit)

            if use_group_by:
                try:
                    search_obj = search_obj.group_by(
                        GroupBy(
                            keys=K("doc_id"),
                            aggregate=MinK(keys=K.SCORE, k=1)
                        )
                    )
                except Exception:
                    pass

            search_obj = search_obj.select(K.DOCUMENT, K.SCORE, "doc_id", "category")
            res = collection.search(search_obj)
            
            output = []
            if hasattr(res, "rows") and res.rows:
                for row in res.rows:
                    output.append({
                        "document": getattr(row, "document", ""),
                        "doc_id": getattr(row, "doc_id", ""),
                        "category": getattr(row, "category", ""),
                        "score": getattr(row, "score", None)
                    })
                return output
        except Exception as e:
            # Fallback to standard collection.query
            pass

        try:
            results = collection.query(
                query_texts=[query],
                n_results=limit
            )
            output = []
            if results and results.get("documents") and results["documents"][0]:
                for i in range(len(results["documents"][0])):
                    doc = results["documents"][0][i]
                    meta = results["metadatas"][0][i] if results.get("metadatas") else {}
                    output.append({
                        "document": doc,
                        "doc_id": meta.get("doc_id", ""),
                        "category": meta.get("category", ""),
                        "metadata": meta
                    })
            return output
        except Exception as err:
            print(f"[Chroma Cloud] Query error: {err}")
            return []

    # High-level assistant helpers
    def save_preference(self, key: str, text: str, category: str = "preference"):
        doc_id = f"pref_{key.lower().replace(' ', '_')}"
        self.add_document(
            self.pref_col,
            doc_id=doc_id,
            text=f"{key}: {text}",
            metadata={"category": category, "key": key}
        )

    def save_note(self, note_text: str, category: str = "note"):
        doc_id = f"note_{uuid.uuid4().hex[:8]}"
        self.add_document(
            self.notes_col,
            doc_id=doc_id,
            text=note_text,
            metadata={"category": category}
        )

    def save_plan(self, goal: str, plan_json: str):
        doc_id = f"plan_{uuid.uuid4().hex[:8]}"
        self.add_document(
            self.plans_col,
            doc_id=doc_id,
            text=f"Goal: {goal}\nPlan: {plan_json}",
            metadata={"category": "automation_plan", "goal": goal}
        )

    def search_preferences(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        return self.hybrid_search(self.pref_col, query, limit=limit)

    def search_notes(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        return self.hybrid_search(self.notes_col, query, limit=limit)

    def search_plans(self, query: str, limit: int = 2) -> List[Dict[str, Any]]:
        return self.hybrid_search(self.plans_col, query, limit=limit)

    def get_memory_context(self, query: str) -> str:
        """
        Retrieves relevant preferences and notes as a condensed string for LLM prompt augmentation.
        """
        prefs = self.search_preferences(query, limit=3)
        notes = self.search_notes(query, limit=2)

        context_parts = []
        if prefs:
            context_parts.append("User Preferences:")
            for p in prefs:
                context_parts.append(f"- {p['document']}")

        if notes:
            context_parts.append("Relevant Notes & Reminders:")
            for n in notes:
                context_parts.append(f"- {n['document']}")

        return "\n".join(context_parts) if context_parts else ""


# Singleton instance
memory = CosmoMemory()

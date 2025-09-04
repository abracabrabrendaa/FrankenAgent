#!/usr/bin/env python3
"""
RAG Tool - Retrieval-Augmented Generation for document search and Q&A
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from core.tools.core.tool_registry import BaseTool, ToolMetadata, tool
from core.tools.core.memory_index import MemoryIndex
from core.tools.logging.core.manager import get_logger
from core.tools.logging.decorators import log_tool_use
from core.tools.logging.debug import debug

import aiofiles

@tool(ToolMetadata(
    name="rag_tool",
    description="Retrieval-Augmented Generation tool for document search and Q&A",
    category="rag",
    version="1.0.0",
    author="MVP System",
    tags=["rag", "search", "qa", "documents"],
    config_schema={
        "max_results": {"type": "int", "default": 5, "description": "Maximum results to return"},
        "similarity_threshold": {"type": "float", "default": 0.7, "description": "Minimum similarity score"},
        "index_path": {"type": "str", "default": "data/rag_index", "description": "Path to store RAG index"}
    }
))
class RAGTool(BaseTool):
    """RAG tool for document retrieval and Q&A (async, pure business logic)"""
    
    @property
    def name(self) -> str:
        return "rag_tool"
    
    @property
    def description(self) -> str:
        return "Retrieval-Augmented Generation tool for document search and Q&A"
    
    @property
    def category(self) -> str:
        return "rag"
    
    def __init__(self):
        self.index_path = Path("data/rag_index")
        self.index_path.mkdir(parents=True, exist_ok=True)
        self.memory_index = MemoryIndex()
        self.max_results = 5
        self.similarity_threshold = 0.7
    
    @log_tool_use("rag_tool")
    async def load_existing_index(self):
        """Load existing RAG index from disk (async)"""
        index_file = self.index_path / "rag_index.json"
        if index_file.exists():
            try:
                async with aiofiles.open(index_file, 'r') as f:
                    data = json.loads(await f.read())
                    for item in data.get("items", []):
                        self.memory_index.add_item(
                            item["category"],
                            item["data"],
                            item["id"],
                            item["timestamp"]
                        )
                get_logger().emit("agent_run",
                              agent_name="rag_tool",
                              task="load_index",
                              success=True,
                              model="rag_index")
            except Exception as e:
                get_logger().emit("error",
                              error_type="RAGIndexLoadError",
                              error_message=str(e),
                              operation="load_index")
                debug.log("Failed to load index", category="rag_tool", error=str(e))
    
    @log_tool_use("rag_tool")
    async def save_index(self):
        """Save RAG index to disk (async)"""
        try:
            index_file = self.index_path / "rag_index.json"
            stats = self.memory_index.get_stats()
            data = {
                "items": list(self.memory_index.items.values()),
                "stats": stats
            }
            async with aiofiles.open(index_file, 'w') as f:
                await f.write(json.dumps(data, indent=2))
        except Exception as e:
            get_logger().emit("error",
                          error_type="RAGIndexSaveError",
                          error_message=str(e),
                          operation="save_index")
            debug.log("Failed to save index", category="rag_tool", error=str(e))
    
    @log_tool_use("rag_tool")
    async def add_document(self, content: str, metadata: Dict[str, Any], doc_id: str) -> bool:
        """Add a document to the RAG index (async)"""
        try:
            self.memory_index.add_item(
                "document",
                {
                    "content": content,
                    "metadata": metadata,
                    "doc_id": doc_id
                },
                doc_id
            )
            await self.save_index()
            get_logger().emit("agent_run",
                          agent_name="rag_tool",
                          task="add_document",
                          success=True,
                          model="rag_index")
            return True
        except Exception as e:
            get_logger().emit("error",
                          error_type="RAGDocumentAddError",
                          error_message=str(e),
                          operation="add_document",
                          context={"doc_id": doc_id})
            debug.log("Failed to add document", category="rag_tool", error=str(e), doc_id=doc_id)
            return False
    
    @log_tool_use("rag_tool")
    async def search_documents(self, query: str, max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        """Search documents using the RAG index (async)"""
        try:
            max_results = max_results or self.max_results
            results = self.memory_index.search(query, limit=max_results)
            document_results = []
            for result in results:
                if result["category"] == "document":
                    document_results.append({
                        "doc_id": result["data"]["doc_id"],
                        "content": result["data"]["content"],
                        "metadata": result["data"]["metadata"],
                        "timestamp": result["timestamp"]
                    })
            get_logger().emit("agent_run",
                          agent_name="rag_tool",
                          task="search_documents",
                          success=True,
                          model="rag_index")
            return document_results
        except Exception as e:
            get_logger().emit("error",
                          error_type="RAGSearchError",
                          error_message=str(e),
                          operation="search_documents")
            debug.log("Failed to search documents", category="rag_tool", error=str(e))
            return []
    
    @log_tool_use("rag_tool")
    async def qa_with_context(self, question: str, context_docs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate Q&A response using retrieved context (async)"""
        try:
            context_text = "\n\n".join([
                f"Document {doc['doc_id']}:\n{doc['content']}"
                for doc in context_docs
            ])
            response = {
                "question": question,
                "answer": f"Based on {len(context_docs)} documents, here's what I found...",
                "context_docs": [doc["doc_id"] for doc in context_docs],
                "context_text": context_text[:500] + "..." if len(context_text) > 500 else context_text
            }
            get_logger().emit("agent_run",
                          agent_name="rag_tool",
                          task="qa_with_context",
                          success=True,
                          model="rag_index")
            return response
        except Exception as e:
            get_logger().emit("error",
                          error_type="RAGQAError",
                          error_message=str(e),
                          operation="qa_with_context")
            debug.log("Failed to generate QA", category="rag_tool", error=str(e))
            raise
    
    @log_tool_use("rag_tool")
    async def search_and_qa(self, question: str, max_results: Optional[int] = None) -> Dict[str, Any]:
        """Search for relevant documents and generate Q&A response (async)"""
        docs = await self.search_documents(question, max_results)
        return await self.qa_with_context(question, docs)
    
    def get_config_schema(self) -> Dict[str, Any]:
        return {
            "max_results": {"type": "int", "default": 5, "description": "Maximum results to return"},
            "similarity_threshold": {"type": "float", "default": 0.7, "description": "Minimum similarity score"},
            "index_path": {"type": "str", "default": "data/rag_index", "description": "Path to store RAG index"}
        }
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        try:
            if "max_results" in config:
                max_results = config["max_results"]
                if not isinstance(max_results, int) or max_results <= 0:
                    return False
            
            if "similarity_threshold" in config:
                threshold = config["similarity_threshold"]
                if not isinstance(threshold, (int, float)) or threshold < 0 or threshold > 1:
                    return False
            
            return True
        except Exception:
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get RAG index statistics"""
        return self.memory_index.get_stats() 
# memory/enhanced_memory.py
from pathlib import Path
import json
from datetime import datetime, timedelta
import faiss
import numpy as np
from typing import List, Dict, Any, Optional
from core.tools.core.llm_router import LLMRouter
from core.tools.logging.core.manager import get_logger


class MemoryNote:
    def __init__(self, content: str, category: str, session_id: str):
        self.content = content
        self.category = category
        self.session_id = session_id
        self.timestamp = datetime.utcnow().isoformat()
        self.keywords = self._extract_keywords(content)
        self.importance = self._calculate_importance()
        self.evolution_count = 0
        self.links = []
    
    def _extract_keywords(self, content: str) -> List[str]:
        """Extract keywords using YAKE with fallback to simple extraction"""
        try:
            import yake
            kw_extractor = yake.KeywordExtractor(
                lan="en", 
                n=1,  # unigrams
                dedupLim=0.9,
                top=8
            )
            keywords = kw_extractor.extract_keywords(content)
            return [kw for kw, score in keywords]
        except Exception:
            # Fallback to simple extraction
            words = content.split()
            # Filter out common stop words and short words
            stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'}
            filtered_words = [word.lower() for word in words if len(word) > 2 and word.lower() not in stop_words]
            return filtered_words[:8]
    
    def _calculate_importance(self) -> float:
        """Calculate importance score based on content characteristics"""
        try:
            # Simple heuristic: longer content with more keywords = higher importance
            content_length = len(self.content)
            keyword_count = len(self.keywords)
            
            # Base importance on content length (0.1 to 0.9)
            length_score = min(0.9, max(0.1, content_length / 1000))
            
            # Boost importance based on keyword density
            keyword_score = min(0.3, keyword_count / 20)
            
            # Combine scores
            importance = length_score + keyword_score
            
            # Cap at 1.0
            return min(1.0, importance)
        except Exception:
            return 0.5  # Default fallback
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "category": self.category,
            "session_id": self.session_id,
            "timestamp": self.timestamp,
            "keywords": self.keywords,
            "importance": self.importance,
            "evolution_count": self.evolution_count,
            "links": self.links
        }

class EnhancedMemory:
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.dir = Path(f"data/{agent_id}")
        self.dir.mkdir(parents=True, exist_ok=True)
        self.raw = self.dir / "messages.jsonl"
        self.index = self.dir / "index.faiss"
        self.sessions_dir = self.dir / "sessions"
        self.sessions_dir.mkdir(exist_ok=True)
        # Add learning file for compatibility with SimpleMemoryWithLearning
        self.learning_file = self.dir / "learning.jsonl"
        self.workflow_file = self.dir / "workflows.jsonl"
        self.llm_router = LLMRouter()
        
        # Learning stats for compatibility
        self.learning_stats = {
            "total_interactions": 0,
            "successful_patterns": 0,
            "failed_patterns": 0
        }
    
    # ---------- write -------------
    def store_message(self, role: str, text: str, session_id: Optional[str] = None):
        """Store conversation message with role and optional session tracking"""
        rec = {
            "ts": datetime.utcnow().isoformat(),
            "role": role,
            "text": text,
            "session_id": session_id
        }
        
        with open(self.raw, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    
    def store_data(self, category: str, data: Dict[str, Any], feedback: Optional[str] = None) -> str:
        """Store structured data with category, timestamp, and optional feedback"""
        item = {
            "id": f"{category}_{datetime.now().isoformat()}",
            "category": category,
            "data": data,
            "timestamp": datetime.now().isoformat(),
            "feedback": feedback or "",
            "improvement_score": 0.0,  # Track if this version was better
            "agent_id": self.agent_id  # Add agent context
        }
        
        with open(self.raw, "a", encoding="utf-8") as f:
            f.write(json.dumps(item) + "\n")
        
        get_logger().emit("debug", message=f"Stored {category} item: {item['id']} for agent {self.agent_id}")
        return item["id"]
    
    def store_memory_note(self, note: MemoryNote):
        """Store structured memory note"""
        with open(self.raw, "a", encoding="utf-8") as f:
            f.write(json.dumps(note.to_dict()) + "\n")
    
    def store_learning(self, agent_name: str, iteration: int, feedback: str, improvement: bool, context: Optional[Dict[str, Any]] = None):
        """Store learning data for agent improvement"""
        learning_item = {
            "agent_name": agent_name,
            "agent_id": self.agent_id,  # Add agent context
            "iteration": iteration,
            "feedback": feedback,
            "improvement": improvement,
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        }
        
        with open(self.learning_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(learning_item) + "\n")
        
        get_logger().emit("debug", message=f"Stored learning for {agent_name} (agent {self.agent_id}): {'✅' if improvement else '❌'} iteration {iteration}")
    
    def store_workflow(self, workflow_data: Dict[str, Any]) -> str:
        """Store workflow configuration"""
        workflow_item = {
            "id": f"workflow_{datetime.now().isoformat()}",
            "data": workflow_data,
            "timestamp": datetime.now().isoformat(),
            "status": "created",
            "agent_id": self.agent_id  # Add agent context
        }
        
        with open(self.workflow_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(workflow_item) + "\n")
        
        get_logger().emit("debug", message=f"Stored workflow: {workflow_item['id']} for agent {self.agent_id}")
        return workflow_item["id"]
    
    # ---------- read --------------
    def fetch_last(self, n: int = 15) -> List[Dict[str, Any]]:
        """Fetch last n messages with error handling"""
        if not self.raw.exists():
            return []
        
        try:
            with open(self.raw, "r", encoding="utf-8") as f:
                lines = f.readlines()
                return [json.loads(line.strip()) for line in lines[-n:] if line.strip()]
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def fetch_session(self, session_id: str) -> List[Dict[str, Any]]:
        """Fetch all messages for a specific session"""
        if not self.raw.exists():
            return []
        
        try:
            with open(self.raw, "r", encoding="utf-8") as f:
                lines = f.readlines()
                return [json.loads(line.strip()) for line in lines 
                       if line.strip() and json.loads(line.strip()).get("session_id") == session_id]
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    # ---------- learning memory methods ----------
    def search_data(self, category: Optional[str] = None, query: Optional[str] = None) -> List[Dict]:
        """Simple text search within category for learning data"""
        results = []
        
        if not self.raw.exists():
            return results
            
        with open(self.raw, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    item = json.loads(line.strip())
                    if category and item.get("category") != category:
                        continue
                    if query and query.lower() not in json.dumps(item).lower():
                        continue
                    results.append(item)
                except json.JSONDecodeError:
                    get_logger().emit("debug", message=f"Invalid JSON in memory file: {line[:50]}...")
                    continue
        
        return results
    
    def get_agent_learning_history(self, agent_name: str) -> List[Dict]:
        """Get learning history for an agent"""
        history = []
        if self.learning_file.exists():
            with open(self.learning_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        item = json.loads(line.strip())
                        if item["agent_name"] == agent_name:
                            history.append(item)
                    except json.JSONDecodeError:
                        continue
        return sorted(history, key=lambda x: x["timestamp"])
    
    def get_best_practices(self, agent_type: Optional[str] = None) -> List[str]:
        """Extract best practices from successful iterations"""
        practices = []
        if self.learning_file.exists():
            with open(self.learning_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        item = json.loads(line.strip())
                        if item.get("improvement", False):
                            if agent_type is None or (agent_type and agent_type in item["agent_name"].lower()):
                                practices.append(item["feedback"])
                    except json.JSONDecodeError:
                        continue
        
        # Return top 5 most recent practices
        return practices[-5:] if practices else []
    
    def get_agent_capabilities(self, agent_name: str) -> Dict[str, Any]:
        """Get agent capabilities and metadata"""
        agents = self.search_data("agent", agent_name)
        if not agents:
            return {}
        
        agent_data = agents[0]["data"]
        learning_history = self.get_agent_learning_history(agent_name)
        
        # Calculate improvement trend
        recent_improvements = sum(1 for item in learning_history[-5:] if item.get("improvement", False))
        improvement_rate = recent_improvements / min(5, len(learning_history)) if learning_history else 0.0
        
        return {
            "name": agent_name,
            "description": agent_data.get("description", ""),
            "tools": agent_data.get("tools", []),
            "input_schema": agent_data.get("input_schema", {}),
            "output_schema": agent_data.get("output_schema", {}),
            "learning_history_count": len(learning_history),
            "improvement_rate": improvement_rate,
            "best_practices": self.get_best_practices(agent_name)
        }
    
    def get_workflow_templates(self) -> List[Dict[str, Any]]:
        """Get available workflow templates"""
        templates = []
        if self.workflow_file.exists():
            with open(self.workflow_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        item = json.loads(line.strip())
                        templates.append(item)
                    except json.JSONDecodeError:
                        continue
        return templates
    
    # ---------- session management -----
    def get_or_create_session(self, session_id: str) -> dict:
        """Get existing session or create new one"""
        session_file = self.sessions_dir / f"{session_id}.json"
        if session_file.exists():
            with open(session_file, "r") as f:
                return json.load(f)
        else:
            session_state = {
                "session_id": session_id,
                "created": datetime.utcnow().isoformat(),
                "last_updated": datetime.utcnow().isoformat(),
                "message_count": 0,
                "state": {}
            }
            with open(session_file, "w") as f:
                json.dump(session_state, f, indent=2)
            return session_state
    
    def store_conversation_state(self, session_id: str, state: dict):
        """Store current conversation state"""
        session_file = self.sessions_dir / f"{session_id}.json"
        session_data = self.get_or_create_session(session_id)
        session_data["state"] = state
        session_data["last_updated"] = datetime.utcnow().isoformat()
        session_data["message_count"] += 1
        
        with open(session_file, "w") as f:
            json.dump(session_data, f, indent=2)
    
    # ---------- summarise ---------
    def summarise_session(self, session_id: str, end_marker="--session-end--"):
        """Summarize a specific session"""
        msgs = self.fetch_session(session_id)
        if not msgs:
            return ""
        
        "\n".join(m["text"] for m in msgs)
        # TODO: Implement llm_summarise helper
        summary = f"Session summary: {len(msgs)} messages"  # Placeholder
        self.store_message("system", f"{end_marker} {summary}", session_id)
        return summary
    
    # ---------- vector search -----
    def rebuild_index(self):
        """Rebuild FAISS index from all messages"""
        if not self.raw.exists():
            return
        
        try:
            with open(self.raw, "r", encoding="utf-8") as f:
                lines = f.readlines()
                texts = [json.loads(line.strip())["text"] for line in lines if line.strip()]
            
            if not texts:
                return
            
            embs = []
            for t in texts:
                embedding_result = self.llm_router.embed(self.agent_id, t)
                embs.append(embedding_result["embedding"])
            if not embs:
                return
            embs = np.stack(embs).astype("float32")
            # Defensive: ensure embs is a non-empty 2D numpy array
            if not isinstance(embs, np.ndarray) or embs.ndim != 2 or embs.shape[0] == 0:
                return
            idx = faiss.IndexFlatIP(embs.shape[1])
            idx.add(embs)  # type: ignore
            faiss.write_index(idx, str(self.index))
        except Exception as e:
            get_logger().emit("debug", message=f"Error rebuilding index: {e}")
    
    def search_similar(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Search for similar messages using vector embeddings"""
        if not self.index.exists():
            return []
        
        try:
            idx = faiss.read_index(str(self.index))
            embedding_result = self.llm_router.embed(self.agent_id, query)
            qv = np.array([embedding_result["embedding"]], dtype="float32")
            D, I = idx.search(qv, k)
            
            results = []
            with open(self.raw, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for i in I[0]:
                    if 0 <= i < len(lines):
                        results.append(json.loads(lines[i].strip()))
            
            return results
        except Exception as e:
            get_logger().emit("debug", message=f"Error searching index: {e}")
            return []
    
    def adaptive_k(self, query: str) -> int:
        """Dynamic K based on query complexity"""
        return min(15, max(5, len(query.split()) // 3))
    
    # ---------- learning methods from SimpleMemoryWithLearning ----------
    def learn_from_interaction(self, interaction_data: Dict[str, Any], success: bool):
        """Learn from an interaction"""
        self.learning_stats['total_interactions'] += 1
        
        if success:
            self.learning_stats['successful_patterns'] += 1
            # Store successful patterns
            self.store_data('successful_patterns', interaction_data)
        else:
            self.learning_stats['failed_patterns'] += 1
            # Store failed patterns for analysis
            self.store_data('failed_patterns', interaction_data)
    
    def get_learning_stats(self) -> Dict[str, Any]:
        """Get learning statistics"""
        return {
            **self.learning_stats,
            'success_rate': (self.learning_stats['successful_patterns'] / 
                           max(self.learning_stats['total_interactions'], 1)) * 100
        }
    
    def find_similar_patterns(self, current_data: Dict[str, Any], memory_type: str = 'successful_patterns') -> List[Dict[str, Any]]:
        """Find similar patterns in memory"""
        # Simple similarity based on key overlap
        current_keys = set(current_data.keys())
        similar_items = []
        
        items = self.search_data(memory_type)
        for item in items:
            item_keys = set(item.get('data', {}).keys())
            overlap = len(current_keys & item_keys)
            if overlap > 0:
                similarity = overlap / len(current_keys | item_keys)
                if similarity > 0.3:  # 30% similarity threshold
                    similar_items.append({
                        **item,
                        'similarity': similarity
                    })
        
        return sorted(similar_items, key=lambda x: x['similarity'], reverse=True)
    
    def cleanup_old_memory(self, days: int = 30):
        """Remove old memory entries"""
        datetime.now() - timedelta(days=days)
        
        # This would need to be implemented with proper file handling
        # For now, just log the intention
        get_logger().emit("debug", message=f"Cleanup requested for entries older than {days} days")
    
    # ---------- backward compatibility methods ----------
    def store(self, category_or_role: str, data_or_text: str | Dict[str, Any], feedback_or_session_id: Optional[str] = None) -> Optional[str]:
        """
        Backward compatibility method that routes to appropriate store method:
        - If data is dict: store_data(category, data, feedback)
        - If data is str: store_message(role, text, session_id)
        """
        if isinstance(data_or_text, dict):
            return self.store_data(category_or_role, data_or_text, feedback_or_session_id)
        else:
            self.store_message(category_or_role, data_or_text, feedback_or_session_id)
            return None
    
    def retrieve(self, memory_type: str, query: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Backward compatibility method for SimpleMemoryWithLearning.retrieve"""
        items = self.search_data(memory_type, query)
        return items[-limit:] if items else []
    
    def search(self, query_or_category: str, k_or_query: int | str = 5) -> List[Dict[str, Any]]:
        """
        Backward compatibility method that routes to appropriate search method:
        - If k is int: search_similar(query, k) - vector search
        - If k is str: search_data(category, query) - text search
        """
        if isinstance(k_or_query, int):
            return self.search_similar(query_or_category, k_or_query)
        else:
            return self.search_data(query_or_category, k_or_query)

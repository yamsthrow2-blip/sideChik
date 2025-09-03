"""
Advanced memory management service with ChromaDB and semantic search
"""

import os
import json
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import logging

# Vector database and embeddings
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    print("Warning: chromadb not available. Install with: pip install chromadb")

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("Warning: sentence-transformers not available. Install with: pip install sentence-transformers")

from models.database import get_db_manager
import sqlite3
import hashlib
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MemoryService:
    def __init__(self, data_dir: str = "data/memory"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB
        self.chroma_client = None
        self.collections: Dict[str, Any] = {}
        
        # Initialize sentence transformer
        self.encoder = None
        
        # Memory configuration
        self.max_context_memories = 10
        self.max_total_memories_per_agent = 10000
        self.memory_cleanup_threshold = 0.3  # Importance threshold for cleanup
        
        # Memory importance weights
        self.importance_weights = {
            'recency': 0.3,
            'frequency': 0.2,
            'emotional_weight': 0.3,
            'user_engagement': 0.2
        }
        
        # Initialize components
        asyncio.create_task(self._initialize_components())
    
    async def _initialize_components(self):
        """Initialize ChromaDB and sentence transformer"""
        try:
            if CHROMADB_AVAILABLE:
                # Initialize ChromaDB with persistent storage
                chroma_path = self.data_dir / "chromadb"
                chroma_path.mkdir(exist_ok=True)
                
                self.chroma_client = chromadb.PersistentClient(
                    path=str(chroma_path),
                    settings=Settings(
                        anonymized_telemetry=False,
                        allow_reset=True
                    )
                )
                logger.info("ChromaDB initialized successfully")
            
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                # Load the embedding model specified in prerequisites
                self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
                logger.info("Sentence transformer loaded: all-MiniLM-L6-v2")
            
        except Exception as e:
            logger.error(f"Failed to initialize memory components: {e}")
    
    async def get_or_create_collection(self, agent_id: str):
        """Get or create ChromaDB collection for an agent"""
        if not self.chroma_client:
            raise RuntimeError("ChromaDB not available")
        
        collection_name = f"agent_{agent_id}"
        
        if collection_name not in self.collections:
            try:
                # Try to get existing collection
                collection = self.chroma_client.get_collection(collection_name)
            except Exception:
                # Create new collection if it doesn't exist
                collection = self.chroma_client.create_collection(
                    name=collection_name,
                    metadata={"agent_id": agent_id, "created_at": datetime.now().isoformat()}
                )
            
            self.collections[collection_name] = collection
        
        return self.collections[collection_name]
    
    async def store_conversation(self, 
                               agent_id: str,
                               user_input: str,
                               ai_response: str,
                               conversation_id: Optional[str] = None,
                               context: Optional[Dict] = None) -> str:
        """Store conversation with semantic embeddings and importance scoring"""
        
        try:
            # Generate unique memory ID
            memory_id = hashlib.md5(
                f"{agent_id}_{user_input}_{ai_response}_{datetime.now().isoformat()}".encode()
            ).hexdigest()
            
            # Calculate importance and emotional weight
            importance = await self._calculate_importance(user_input, ai_response, context)
            emotional_weight = await self._calculate_emotional_weight(user_input, ai_response, context)
            
            # Create conversation text for embedding
            conversation_text = f"User: {user_input}\nAI: {ai_response}"
            
            # Generate embedding
            embedding = None
            if self.encoder:
                embedding = self.encoder.encode([conversation_text])[0].tolist()
            
            # Store in ChromaDB if available
            if self.chroma_client and embedding:
                collection = await self.get_or_create_collection(agent_id)
                
                metadata = {
                    "conversation_id": conversation_id or "unknown",
                    "timestamp": datetime.now().isoformat(),
                    "importance": importance,
                    "emotional_weight": emotional_weight,
                    "user_input_length": len(user_input),
                    "ai_response_length": len(ai_response),
                    "context": json.dumps(context) if context else "{}",
                    "topics": json.dumps(await self._extract_topics(conversation_text)),
                    "sentiment": await self._analyze_sentiment(conversation_text),
                    "references": 0,
                    "last_accessed": datetime.now().isoformat()
                }
                
                collection.add(
                    embeddings=[embedding],
                    documents=[conversation_text],
                    metadatas=[metadata],
                    ids=[memory_id]
                )
            
            # Store in SQLite database
            db = get_db_manager()
            conn = db.get_connection()
            
            try:
                # Store in memory_embeddings table
                conn.execute("""
                    INSERT INTO memory_embeddings (
                        id, agent_id, content, embedding, importance, emotional_weight,
                        timestamp, tags, references, last_accessed, context
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    memory_id,
                    agent_id,
                    db.encrypt_data(conversation_text),  # Encrypt sensitive content
                    embedding[0:100] if embedding else None,  # Store partial embedding for SQLite
                    importance,
                    emotional_weight,
                    datetime.now().isoformat(),
                    json.dumps(await self._extract_topics(conversation_text)),
                    0,  # Initial reference count
                    datetime.now().isoformat(),
                    json.dumps(context) if context else "{}"
                ))
                
                conn.commit()
                
            finally:
                conn.close()
            
            # Trigger cleanup if needed
            await self._cleanup_old_memories(agent_id)
            
            logger.info(f"Stored memory {memory_id} for agent {agent_id}")
            return memory_id
            
        except Exception as e:
            logger.error(f"Failed to store conversation: {e}")
            return ""
    
    async def get_relevant_context(self, 
                                 agent_id: str, 
                                 current_input: str,
                                 max_results: int = 5,
                                 similarity_threshold: float = 0.3) -> List[str]:
        """Retrieve relevant conversation context using semantic search"""
        
        try:
            if not self.encoder or not self.chroma_client:
                # Fallback to keyword-based search
                return await self._keyword_based_search(agent_id, current_input, max_results)
            
            # Generate embedding for current input
            query_embedding = self.encoder.encode([current_input])[0].tolist()
            
            # Search in ChromaDB
            collection = await self.get_or_create_collection(agent_id)
            
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=max_results * 2,  # Get more results to filter
                include=["documents", "metadatas", "distances"]
            )
            
            relevant_memories = []
            
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0], 
                    results['metadatas'][0], 
                    results['distances'][0]
                )):
                    # Calculate similarity (ChromaDB returns distance, we want similarity)
                    similarity = 1.0 - distance
                    
                    if similarity >= similarity_threshold:
                        # Weight by importance and recency
                        importance = metadata.get('importance', 0.5)
                        timestamp = datetime.fromisoformat(metadata.get('timestamp', datetime.now().isoformat()))
                        recency_weight = self._calculate_recency_weight(timestamp)
                        
                        # Combined relevance score
                        relevance_score = (similarity * 0.6) + (importance * 0.3) + (recency_weight * 0.1)
                        
                        relevant_memories.append({
                            'content': doc,
                            'relevance_score': relevance_score,
                            'metadata': metadata
                        })
                        
                        # Update access count
                        await self._update_memory_access(metadata.get('id', ''), agent_id)
            
            # Sort by relevance and return top results
            relevant_memories.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            return [memory['content'] for memory in relevant_memories[:max_results]]
            
        except Exception as e:
            logger.error(f"Failed to retrieve relevant context: {e}")
            return []
    
    async def _keyword_based_search(self, agent_id: str, query: str, max_results: int) -> List[str]:
        """Fallback keyword-based search when vector search is unavailable"""
        
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Extract keywords from query
            keywords = query.lower().split()
            
            # Build SQL query for keyword search
            search_conditions = []
            params = [agent_id]
            
            for keyword in keywords[:5]:  # Limit to 5 keywords
                search_conditions.append("LOWER(content) LIKE ?")
                params.append(f"%{keyword}%")
            
            if search_conditions:
                where_clause = f"agent_id = ? AND ({' OR '.join(search_conditions)})"
            else:
                where_clause = "agent_id = ?"
            
            cursor = conn.execute(f"""
                SELECT content, importance, timestamp 
                FROM memory_embeddings 
                WHERE {where_clause}
                ORDER BY importance DESC, timestamp DESC
                LIMIT ?
            """, params + [max_results])
            
            results = []
            for row in cursor.fetchall():
                try:
                    # Decrypt content
                    decrypted_content = db.decrypt_data(row['content'])
                    results.append(decrypted_content)
                except Exception as e:
                    logger.error(f"Failed to decrypt memory content: {e}")
            
            conn.close()
            return results
            
        except Exception as e:
            logger.error(f"Keyword search failed: {e}")
            return []
    
    async def _calculate_importance(self, 
                                  user_input: str, 
                                  ai_response: str, 
                                  context: Optional[Dict] = None) -> float:
        """Calculate conversation importance score (0-1)"""
        
        importance = 0.5  # Base importance
        
        # Length factor (longer conversations often more important)
        total_length = len(user_input) + len(ai_response)
        if total_length > 200:
            importance += 0.1
        elif total_length > 500:
            importance += 0.2
        
        # Keyword importance
        important_keywords = [
            'love', 'relationship', 'important', 'remember', 'special', 'first time',
            'never', 'always', 'promise', 'secret', 'feel', 'emotion', 'care',
            'future', 'past', 'family', 'dream', 'goal', 'fear', 'worry',
            'happy', 'sad', 'angry', 'excited', 'nervous', 'proud'
        ]
        
        text = (user_input + " " + ai_response).lower()
        keyword_count = sum(1 for keyword in important_keywords if keyword in text)
        importance += min(0.3, keyword_count * 0.05)
        
        # Context-based importance
        if context:
            if context.get('nsfw_mode', False):
                importance += 0.1  # Intimate conversations are important
            
            if context.get('first_conversation', False):
                importance += 0.3  # First conversations are very important
            
            if context.get('milestone', False):
                importance += 0.4  # Milestone conversations are crucial
        
        # Question/answer patterns (often important)
        if '?' in user_input:
            importance += 0.05
        
        return min(1.0, importance)
    
    async def _calculate_emotional_weight(self, 
                                        user_input: str, 
                                        ai_response: str, 
                                        context: Optional[Dict] = None) -> float:
        """Calculate emotional weight of conversation (-1 to 1)"""
        
        # Positive emotion keywords
        positive_keywords = [
            'happy', 'joy', 'love', 'excited', 'wonderful', 'amazing', 'great',
            'fantastic', 'perfect', 'beautiful', 'sweet', 'caring', 'kind',
            'grateful', 'thankful', 'proud', 'confident', 'hopeful'
        ]
        
        # Negative emotion keywords
        negative_keywords = [
            'sad', 'angry', 'upset', 'worried', 'scared', 'nervous', 'anxious',
            'disappointed', 'frustrated', 'lonely', 'hurt', 'pain', 'terrible',
            'awful', 'hate', 'disgusted', 'ashamed', 'guilty', 'regret'
        ]
        
        text = (user_input + " " + ai_response).lower()
        
        positive_count = sum(1 for keyword in positive_keywords if keyword in text)
        negative_count = sum(1 for keyword in negative_keywords if keyword in text)
        
        # Calculate emotional weight
        if positive_count > negative_count:
            return min(1.0, (positive_count - negative_count) * 0.2)
        elif negative_count > positive_count:
            return max(-1.0, -(negative_count - positive_count) * 0.2)
        else:
            return 0.0
    
    async def _extract_topics(self, text: str) -> List[str]:
        """Extract conversation topics from text"""
        
        topic_keywords = {
            'work': ['job', 'work', 'career', 'office', 'boss', 'colleague', 'business', 'professional'],
            'family': ['family', 'parents', 'mother', 'father', 'siblings', 'relatives', 'children'],
            'hobbies': ['hobby', 'interest', 'passion', 'enjoy', 'love doing', 'activity', 'fun'],
            'emotions': ['feel', 'emotion', 'happy', 'sad', 'angry', 'excited', 'nervous', 'mood'],
            'relationship': ['us', 'together', 'relationship', 'love', 'care', 'couple', 'romance'],
            'future': ['future', 'plan', 'goal', 'dream', 'hope', 'want to', 'will', 'tomorrow'],
            'past': ['remember', 'used to', 'before', 'past', 'history', 'childhood', 'yesterday'],
            'health': ['health', 'doctor', 'medicine', 'sick', 'tired', 'energy', 'exercise'],
            'entertainment': ['movie', 'music', 'book', 'game', 'show', 'art', 'culture'],
            'travel': ['travel', 'trip', 'vacation', 'visit', 'country', 'city', 'place'],
            'food': ['food', 'eat', 'cook', 'restaurant', 'meal', 'hungry', 'taste'],
            'technology': ['computer', 'phone', 'internet', 'app', 'software', 'digital'],
            'intimate': ['kiss', 'touch', 'close', 'intimate', 'physical', 'romantic', 'sensual']
        }
        
        text_lower = text.lower()
        found_topics = []
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                found_topics.append(topic)
        
        return found_topics
    
    async def _analyze_sentiment(self, text: str) -> float:
        """Analyze sentiment of conversation (-1 to 1)"""
        # Simple sentiment analysis
        # In production, this would use a proper sentiment analysis model
        
        positive_words = [
            'good', 'great', 'excellent', 'wonderful', 'amazing', 'fantastic',
            'love', 'like', 'enjoy', 'happy', 'pleased', 'satisfied', 'perfect'
        ]
        
        negative_words = [
            'bad', 'terrible', 'awful', 'horrible', 'hate', 'dislike',
            'sad', 'angry', 'upset', 'disappointed', 'frustrated', 'annoyed'
        ]
        
        text_lower = text.lower()
        words = text_lower.split()
        
        positive_count = sum(1 for word in words if word in positive_words)
        negative_count = sum(1 for word in words if word in negative_words)
        
        total_words = len(words)
        if total_words == 0:
            return 0.0
        
        sentiment = (positive_count - negative_count) / total_words
        return max(-1.0, min(1.0, sentiment * 5))  # Scale and clamp
    
    def _calculate_recency_weight(self, timestamp: datetime) -> float:
        """Calculate recency weight (more recent = higher weight)"""
        now = datetime.now()
        time_diff = now - timestamp
        
        # Weight decreases exponentially with time
        days_old = time_diff.total_seconds() / (24 * 3600)
        
        if days_old < 1:
            return 1.0
        elif days_old < 7:
            return 0.8
        elif days_old < 30:
            return 0.6
        elif days_old < 90:
            return 0.4
        else:
            return 0.2
    
    async def _update_memory_access(self, memory_id: str, agent_id: str):
        """Update memory access count and timestamp"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            conn.execute("""
                UPDATE memory_embeddings 
                SET references = references + 1, last_accessed = ?
                WHERE id = ? AND agent_id = ?
            """, (datetime.now().isoformat(), memory_id, agent_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to update memory access: {e}")
    
    async def _cleanup_old_memories(self, agent_id: str):
        """Clean up old, low-importance memories to maintain performance"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Count total memories for this agent
            cursor = conn.execute(
                "SELECT COUNT(*) FROM memory_embeddings WHERE agent_id = ?",
                (agent_id,)
            )
            total_memories = cursor.fetchone()[0]
            
            if total_memories > self.max_total_memories_per_agent:
                # Delete oldest, least important memories
                memories_to_delete = total_memories - self.max_total_memories_per_agent
                
                cursor = conn.execute("""
                    SELECT id FROM memory_embeddings 
                    WHERE agent_id = ? AND importance < ?
                    ORDER BY importance ASC, timestamp ASC
                    LIMIT ?
                """, (agent_id, self.memory_cleanup_threshold, memories_to_delete))
                
                memory_ids_to_delete = [row[0] for row in cursor.fetchall()]
                
                if memory_ids_to_delete:
                    # Delete from SQLite
                    placeholders = ','.join(['?' for _ in memory_ids_to_delete])
                    conn.execute(
                        f"DELETE FROM memory_embeddings WHERE id IN ({placeholders})",
                        memory_ids_to_delete
                    )
                    
                    # Delete from ChromaDB
                    if self.chroma_client:
                        collection = await self.get_or_create_collection(agent_id)
                        try:
                            collection.delete(ids=memory_ids_to_delete)
                        except Exception as e:
                            logger.error(f"Failed to delete from ChromaDB: {e}")
                    
                    conn.commit()
                    logger.info(f"Cleaned up {len(memory_ids_to_delete)} old memories for agent {agent_id}")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"Memory cleanup failed: {e}")
    
    async def search_memories(self, 
                            agent_id: str, 
                            query: str,
                            max_results: int = 10,
                            filter_by: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Search memories with optional filtering"""
        try:
            memories = []
            
            if self.encoder and self.chroma_client:
                # Vector search
                query_embedding = self.encoder.encode([query])[0].tolist()
                collection = await self.get_or_create_collection(agent_id)
                
                results = collection.query(
                    query_embeddings=[query_embedding],
                    n_results=max_results,
                    include=["documents", "metadatas", "distances"]
                )
                
                if results['documents'] and results['documents'][0]:
                    for doc, metadata, distance in zip(
                        results['documents'][0], 
                        results['metadatas'][0], 
                        results['distances'][0]
                    ):
                        similarity = 1.0 - distance
                        
                        memory_data = {
                            'content': doc,
                            'similarity': similarity,
                            'importance': metadata.get('importance', 0.5),
                            'emotional_weight': metadata.get('emotional_weight', 0.0),
                            'timestamp': metadata.get('timestamp'),
                            'topics': json.loads(metadata.get('topics', '[]')),
                            'references': metadata.get('references', 0)
                        }
                        
                        # Apply filters if provided
                        if filter_by:
                            if 'min_importance' in filter_by:
                                if memory_data['importance'] < filter_by['min_importance']:
                                    continue
                            
                            if 'topics' in filter_by:
                                if not any(topic in memory_data['topics'] for topic in filter_by['topics']):
                                    continue
                            
                            if 'date_range' in filter_by:
                                memory_date = datetime.fromisoformat(memory_data['timestamp'])
                                start_date = filter_by['date_range'].get('start')
                                end_date = filter_by['date_range'].get('end')
                                
                                if start_date and memory_date < start_date:
                                    continue
                                if end_date and memory_date > end_date:
                                    continue
                        
                        memories.append(memory_data)
            
            return memories
            
        except Exception as e:
            logger.error(f"Memory search failed: {e}")
            return []
    
    async def get_memory_statistics(self, agent_id: str) -> Dict[str, Any]:
        """Get memory statistics for an agent"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Basic statistics
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total_memories,
                    AVG(importance) as avg_importance,
                    AVG(emotional_weight) as avg_emotional_weight,
                    SUM(references) as total_references,
                    MIN(timestamp) as oldest_memory,
                    MAX(timestamp) as newest_memory
                FROM memory_embeddings 
                WHERE agent_id = ?
            """, (agent_id,))
            
            stats = dict(cursor.fetchone())
            
            # Topic distribution
            cursor = conn.execute("""
                SELECT tags FROM memory_embeddings WHERE agent_id = ?
            """, (agent_id,))
            
            all_topics = []
            for row in cursor.fetchall():
                try:
                    topics = json.loads(row['tags'])
                    all_topics.extend(topics)
                except:
                    pass
            
            # Count topic frequency
            topic_counts = {}
            for topic in all_topics:
                topic_counts[topic] = topic_counts.get(topic, 0) + 1
            
            stats['topic_distribution'] = topic_counts
            stats['most_common_topics'] = sorted(
                topic_counts.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            conn.close()
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get memory statistics: {e}")
            return {}
    
    async def export_memories(self, agent_id: str, format: str = 'json') -> Optional[str]:
        """Export agent memories for backup or analysis"""
        try:
            memories = await self.search_memories(agent_id, "", max_results=1000)
            
            if format == 'json':
                return json.dumps(memories, indent=2, default=str)
            elif format == 'csv':
                # Convert to CSV format
                import csv
                import io
                
                output = io.StringIO()
                if memories:
                    writer = csv.DictWriter(output, fieldnames=memories[0].keys())
                    writer.writeheader()
                    writer.writerows(memories)
                
                return output.getvalue()
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to export memories: {e}")
            return None

# Global memory service instance
memory_service = MemoryService()

def get_memory_service() -> MemoryService:
    """Get the global memory service instance"""
    return memory_service

# Global memory service instance
memory_service = MemoryService()

def get_memory_service() -> MemoryService:
    """Get the global memory service instance"""
    return memory_service
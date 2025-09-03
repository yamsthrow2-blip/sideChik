"""
Memory management API endpoints
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from services.memory_service import get_memory_service

router = APIRouter()

# Request/Response Models
class MemorySearchRequest(BaseModel):
    query: str
    max_results: int = Field(default=10, ge=1, le=100)
    filter_by: Optional[Dict[str, Any]] = None

class MemorySearchResponse(BaseModel):
    query: str
    results: List[Dict[str, Any]]
    total_results: int
    search_time: float

class MemoryStatsResponse(BaseModel):
    agent_id: str
    total_memories: int
    avg_importance: float
    avg_emotional_weight: float
    total_references: int
    oldest_memory: Optional[str]
    newest_memory: Optional[str]
    topic_distribution: Dict[str, int]
    most_common_topics: List[List]

class MemoryExportRequest(BaseModel):
    format: str = Field(default="json", regex="^(json|csv)$")
    date_range: Optional[Dict[str, str]] = None
    min_importance: Optional[float] = Field(default=None, ge=0.0, le=1.0)

@router.get("/{agent_id}/search", response_model=MemorySearchResponse)
async def search_memories(
    agent_id: str,
    query: str = Query(..., description="Search query"),
    max_results: int = Query(default=10, ge=1, le=100),
    min_importance: Optional[float] = Query(default=None, ge=0.0, le=1.0),
    topics: Optional[str] = Query(default=None, description="Comma-separated topics"),
    start_date: Optional[str] = Query(default=None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(default=None, description="End date (ISO format)")
):
    """Search agent memories with optional filtering"""
    try:
        import time
        start_time = time.time()
        
        memory_service = get_memory_service()
        
        # Build filter dictionary
        filter_by = {}
        
        if min_importance is not None:
            filter_by['min_importance'] = min_importance
        
        if topics:
            filter_by['topics'] = [topic.strip() for topic in topics.split(',')]
        
        if start_date or end_date:
            date_range = {}
            if start_date:
                date_range['start'] = datetime.fromisoformat(start_date)
            if end_date:
                date_range['end'] = datetime.fromisoformat(end_date)
            filter_by['date_range'] = date_range
        
        # Perform search
        results = await memory_service.search_memories(
            agent_id=agent_id,
            query=query,
            max_results=max_results,
            filter_by=filter_by if filter_by else None
        )
        
        search_time = time.time() - start_time
        
        return MemorySearchResponse(
            query=query,
            results=results,
            total_results=len(results),
            search_time=search_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Memory search failed: {str(e)}")

@router.get("/{agent_id}/stats", response_model=MemoryStatsResponse)
async def get_memory_statistics(agent_id: str):
    """Get comprehensive memory statistics for an agent"""
    try:
        memory_service = get_memory_service()
        
        stats = await memory_service.get_memory_statistics(agent_id)
        
        if not stats:
            raise HTTPException(status_code=404, detail="No memory statistics found for agent")
        
        return MemoryStatsResponse(
            agent_id=agent_id,
            total_memories=stats.get('total_memories', 0),
            avg_importance=stats.get('avg_importance', 0.0),
            avg_emotional_weight=stats.get('avg_emotional_weight', 0.0),
            total_references=stats.get('total_references', 0),
            oldest_memory=stats.get('oldest_memory'),
            newest_memory=stats.get('newest_memory'),
            topic_distribution=stats.get('topic_distribution', {}),
            most_common_topics=stats.get('most_common_topics', [])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get memory statistics: {str(e)}")

@router.post("/{agent_id}/export")
async def export_memories(agent_id: str, request: MemoryExportRequest):
    """Export agent memories for backup or analysis"""
    try:
        memory_service = get_memory_service()
        
        exported_data = await memory_service.export_memories(
            agent_id=agent_id,
            format=request.format
        )
        
        if exported_data is None:
            raise HTTPException(status_code=500, detail="Failed to export memories")
        
        # Return appropriate content type
        if request.format == 'json':
            return {
                "agent_id": agent_id,
                "format": request.format,
                "exported_at": datetime.now().isoformat(),
                "data": exported_data
            }
        elif request.format == 'csv':
            from fastapi.responses import Response
            return Response(
                content=exported_data,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename=agent_{agent_id}_memories.csv"}
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export memories: {str(e)}")

@router.delete("/{agent_id}/cleanup")
async def cleanup_memories(
    agent_id: str,
    min_importance: float = Query(default=0.3, ge=0.0, le=1.0),
    older_than_days: int = Query(default=90, ge=1, le=365)
):
    """Clean up old, low-importance memories"""
    try:
        memory_service = get_memory_service()
        
        # This would implement selective cleanup
        # For now, trigger the standard cleanup
        await memory_service._cleanup_old_memories(agent_id)
        
        return {
            "message": "Memory cleanup completed",
            "agent_id": agent_id,
            "cleanup_criteria": {
                "min_importance": min_importance,
                "older_than_days": older_than_days
            },
            "cleaned_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Memory cleanup failed: {str(e)}")

@router.get("/{agent_id}/topics")
async def get_conversation_topics(agent_id: str, limit: int = Query(default=20, ge=1, le=100)):
    """Get most common conversation topics for an agent"""
    try:
        memory_service = get_memory_service()
        
        stats = await memory_service.get_memory_statistics(agent_id)
        
        if not stats:
            return {"agent_id": agent_id, "topics": []}
        
        most_common_topics = stats.get('most_common_topics', [])[:limit]
        
        return {
            "agent_id": agent_id,
            "topics": [
                {"topic": topic, "count": count, "percentage": round((count / stats.get('total_memories', 1)) * 100, 2)}
                for topic, count in most_common_topics
            ],
            "total_memories": stats.get('total_memories', 0)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get conversation topics: {str(e)}")

@router.get("/{agent_id}/timeline")
async def get_memory_timeline(
    agent_id: str,
    days: int = Query(default=30, ge=1, le=365),
    granularity: str = Query(default="day", regex="^(hour|day|week|month)$")
):
    """Get memory timeline showing conversation frequency and emotional trends"""
    try:
        memory_service = get_memory_service()
        
        # This would implement timeline analysis
        # For now, return a basic structure
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Get memories in date range
        memories = await memory_service.search_memories(
            agent_id=agent_id,
            query="",
            max_results=1000,
            filter_by={
                'date_range': {
                    'start': start_date,
                    'end': end_date
                }
            }
        )
        
        # Group by time period
        timeline_data = []
        
        if granularity == "day":
            # Group by day
            daily_data = {}
            for memory in memories:
                memory_date = datetime.fromisoformat(memory['timestamp']).date()
                date_str = memory_date.isoformat()
                
                if date_str not in daily_data:
                    daily_data[date_str] = {
                        'date': date_str,
                        'conversation_count': 0,
                        'avg_importance': 0,
                        'avg_emotional_weight': 0,
                        'total_importance': 0,
                        'total_emotional_weight': 0
                    }
                
                daily_data[date_str]['conversation_count'] += 1
                daily_data[date_str]['total_importance'] += memory['importance']
                daily_data[date_str]['total_emotional_weight'] += memory['emotional_weight']
            
            # Calculate averages
            for date_str, data in daily_data.items():
                if data['conversation_count'] > 0:
                    data['avg_importance'] = data['total_importance'] / data['conversation_count']
                    data['avg_emotional_weight'] = data['total_emotional_weight'] / data['conversation_count']
                
                del data['total_importance']
                del data['total_emotional_weight']
            
            timeline_data = list(daily_data.values())
            timeline_data.sort(key=lambda x: x['date'])
        
        return {
            "agent_id": agent_id,
            "timeline": timeline_data,
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": days,
                "granularity": granularity
            },
            "summary": {
                "total_memories": len(memories),
                "avg_daily_conversations": len(memories) / days if days > 0 else 0
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get memory timeline: {str(e)}")

@router.get("/{agent_id}/context/{conversation_id}")
async def get_conversation_context(agent_id: str, conversation_id: str, max_memories: int = Query(default=5, ge=1, le=20)):
    """Get relevant context for a specific conversation"""
    try:
        memory_service = get_memory_service()
        
        # This would get context for a specific conversation
        # For now, return recent relevant memories
        
        recent_memories = await memory_service.search_memories(
            agent_id=agent_id,
            query="",
            max_results=max_memories,
            filter_by={
                'date_range': {
                    'start': datetime.now() - timedelta(days=7),
                    'end': datetime.now()
                }
            }
        )
        
        return {
            "agent_id": agent_id,
            "conversation_id": conversation_id,
            "context_memories": recent_memories,
            "context_summary": {
                "memory_count": len(recent_memories),
                "avg_importance": sum(m['importance'] for m in recent_memories) / len(recent_memories) if recent_memories else 0,
                "dominant_topics": list(set([topic for m in recent_memories for topic in m.get('topics', [])]))[:5]
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get conversation context: {str(e)}")

@router.post("/{agent_id}/analyze")
async def analyze_relationship_development(agent_id: str, analysis_period_days: int = Query(default=30, ge=7, le=365)):
    """Analyze relationship development and memory patterns"""
    try:
        memory_service = get_memory_service()
        
        # Get memories for analysis period
        end_date = datetime.now()
        start_date = end_date - timedelta(days=analysis_period_days)
        
        memories = await memory_service.search_memories(
            agent_id=agent_id,
            query="",
            max_results=1000,
            filter_by={
                'date_range': {
                    'start': start_date,
                    'end': end_date
                }
            }
        )
        
        if not memories:
            return {
                "agent_id": agent_id,
                "analysis": "No memories found for analysis period",
                "period_days": analysis_period_days
            }
        
        # Analyze trends
        total_memories = len(memories)
        avg_importance = sum(m['importance'] for m in memories) / total_memories
        avg_emotional_weight = sum(m['emotional_weight'] for m in memories) / total_memories
        
        # Topic analysis
        all_topics = [topic for m in memories for topic in m.get('topics', [])]
        topic_counts = {}
        for topic in all_topics:
            topic_counts[topic] = topic_counts.get(topic, 0) + 1
        
        # Emotional trend analysis
        positive_memories = [m for m in memories if m['emotional_weight'] > 0.1]
        negative_memories = [m for m in memories if m['emotional_weight'] < -0.1]
        
        # Engagement analysis
        high_importance_memories = [m for m in memories if m['importance'] > 0.7]
        
        analysis = {
            "agent_id": agent_id,
            "analysis_period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": analysis_period_days
            },
            "memory_statistics": {
                "total_memories": total_memories,
                "avg_importance": round(avg_importance, 3),
                "avg_emotional_weight": round(avg_emotional_weight, 3),
                "daily_average": round(total_memories / analysis_period_days, 2)
            },
            "emotional_analysis": {
                "positive_memories": len(positive_memories),
                "negative_memories": len(negative_memories),
                "neutral_memories": total_memories - len(positive_memories) - len(negative_memories),
                "emotional_balance": round(avg_emotional_weight, 3),
                "positivity_ratio": round(len(positive_memories) / total_memories * 100, 1) if total_memories > 0 else 0
            },
            "engagement_analysis": {
                "high_importance_memories": len(high_importance_memories),
                "engagement_score": round(len(high_importance_memories) / total_memories * 100, 1) if total_memories > 0 else 0,
                "avg_memory_references": round(sum(m.get('references', 0) for m in memories) / total_memories, 2) if total_memories > 0 else 0
            },
            "topic_analysis": {
                "unique_topics": len(topic_counts),
                "most_discussed": sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)[:10],
                "topic_diversity": round(len(topic_counts) / total_memories * 100, 1) if total_memories > 0 else 0
            },
            "relationship_insights": [
                f"You have {total_memories} shared memories over the past {analysis_period_days} days",
                f"Your conversations have an average importance score of {avg_importance:.2f}",
                f"The emotional tone is {'positive' if avg_emotional_weight > 0.1 else 'negative' if avg_emotional_weight < -0.1 else 'neutral'}",
                f"You discuss {len(topic_counts)} different topics regularly",
                f"Your most common conversation topic is '{max(topic_counts.items(), key=lambda x: x[1])[0]}'" if topic_counts else "No dominant topics identified"
            ]
        }
        
        return analysis
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to analyze relationship development: {str(e)}")

@router.get("/health")
async def memory_health_check():
    """Check memory system health and status"""
    try:
        memory_service = get_memory_service()
        
        # Check ChromaDB connection
        chromadb_status = "available" if memory_service.chroma_client else "unavailable"
        
        # Check sentence transformer
        encoder_status = "loaded" if memory_service.encoder else "not loaded"
        
        # Check database connection
        try:
            from models.database import get_db_manager
            db = get_db_manager()
            conn = db.get_connection()
            cursor = conn.execute("SELECT COUNT(*) FROM memory_embeddings")
            total_memories = cursor.fetchone()[0]
            conn.close()
            database_status = "connected"
        except Exception as e:
            total_memories = 0
            database_status = f"error: {str(e)}"
        
        return {
            "status": "healthy" if chromadb_status == "available" and encoder_status == "loaded" else "degraded",
            "components": {
                "chromadb": chromadb_status,
                "sentence_transformer": encoder_status,
                "database": database_status
            },
            "statistics": {
                "total_memories": total_memories,
                "active_collections": len(memory_service.collections)
            },
            "configuration": {
                "max_context_memories": memory_service.max_context_memories,
                "max_total_memories_per_agent": memory_service.max_total_memories_per_agent,
                "cleanup_threshold": memory_service.memory_cleanup_threshold
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
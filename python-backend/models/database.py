"""
Database models and initialization for AI Girlfriend Assistant
"""

import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from cryptography.fernet import Fernet
import hashlib

class DatabaseManager:
    def __init__(self, db_path: str = "data/database/assistant.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize encryption key
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        
        self.init_database()
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for sensitive data"""
        key_path = self.db_path.parent / "encryption.key"
        
        if key_path.exists():
            with open(key_path, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_path, 'wb') as f:
                f.write(key)
            return key
    
    def encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        return self.cipher.decrypt(encrypted_data.encode()).decode()
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection with proper configuration"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        conn.execute("PRAGMA foreign_keys = ON")  # Enable foreign key constraints
        return conn
    
    def init_database(self):
        """Initialize database with all required tables"""
        conn = self.get_connection()
        
        try:
            # Agents table - Core agent profiles
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    personality TEXT NOT NULL,  -- JSON encrypted
                    appearance TEXT NOT NULL,   -- JSON encrypted
                    voice TEXT NOT NULL,        -- JSON
                    relationship TEXT NOT NULL, -- JSON encrypted
                    created_at TEXT NOT NULL,
                    last_active TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT 1,
                    version INTEGER DEFAULT 1
                )
            """)
            
            # Conversations table - Chat sessions
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    title TEXT,
                    started_at TEXT NOT NULL,
                    last_message_at TEXT NOT NULL,
                    context TEXT,               -- JSON
                    summary TEXT,
                    tags TEXT,                  -- JSON array
                    archived BOOLEAN DEFAULT 0,
                    message_count INTEGER DEFAULT 0,
                    FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE
                )
            """)
            
            # Messages table - Individual messages
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    type TEXT NOT NULL,         -- text, voice, image, system
                    sender TEXT NOT NULL,       -- user, agent, system
                    content TEXT NOT NULL,      -- Encrypted for sensitive content
                    metadata TEXT,              -- JSON
                    timestamp TEXT NOT NULL,
                    edited BOOLEAN DEFAULT 0,
                    edit_history TEXT,          -- JSON array
                    importance REAL DEFAULT 0.5,
                    emotional_weight REAL DEFAULT 0.0,
                    nsfw BOOLEAN DEFAULT 0,
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE,
                    FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE
                )
            """)
            
            # Memory embeddings table - For semantic search
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_embeddings (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    content TEXT NOT NULL,      -- Encrypted
                    embedding BLOB NOT NULL,    -- Vector embedding
                    importance REAL DEFAULT 0.5,
                    emotional_weight REAL DEFAULT 0.0,
                    timestamp TEXT NOT NULL,
                    tags TEXT,                  -- JSON array
                    reference_count INTEGER DEFAULT 0,
                    last_accessed TEXT,
                    context TEXT,               -- JSON
                    FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE
                )
            """)
            
            # Relationship events table - Track relationship development
            conn.execute("""
                CREATE TABLE IF NOT EXISTS relationship_events (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    type TEXT NOT NULL,         -- positive, negative, neutral, milestone
                    description TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    importance REAL DEFAULT 0.5,
                    emotional_impact REAL DEFAULT 0.0,
                    tags TEXT,                  -- JSON array
                    metadata TEXT,              -- JSON
                    FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE
                )
            """)
            
            # Milestones table - Relationship milestones
            conn.execute("""
                CREATE TABLE IF NOT EXISTS milestones (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    achieved_at TEXT NOT NULL,
                    category TEXT NOT NULL,     -- trust, intimacy, communication, shared-experience
                    significance REAL DEFAULT 0.5,
                    metadata TEXT,              -- JSON
                    FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE
                )
            """)
            
            # Generated content table - Images, audio, etc.
            conn.execute("""
                CREATE TABLE IF NOT EXISTS generated_content (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    type TEXT NOT NULL,         -- image, audio, video
                    file_path TEXT NOT NULL,
                    prompt TEXT,                -- Generation prompt
                    settings TEXT,              -- JSON generation settings
                    created_at TEXT NOT NULL,
                    file_size INTEGER,
                    metadata TEXT,              -- JSON
                    nsfw BOOLEAN DEFAULT 0,
                    favorite BOOLEAN DEFAULT 0,
                    tags TEXT,                  -- JSON array
                    FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE
                )
            """)
            
            # Models table - AI model management
            conn.execute("""
                CREATE TABLE IF NOT EXISTS models (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,         -- language, image, lora, voice_stt, voice_tts
                    format TEXT NOT NULL,       -- gguf, safetensors, bin, etc.
                    path TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    description TEXT,
                    version TEXT,
                    author TEXT,
                    license TEXT,
                    tags TEXT,                  -- JSON array
                    is_active BOOLEAN DEFAULT 0,
                    is_default BOOLEAN DEFAULT 0,
                    download_url TEXT,
                    installed_at TEXT NOT NULL,
                    last_used TEXT,
                    usage_count INTEGER DEFAULT 0,
                    performance TEXT,           -- JSON performance metrics
                    compatibility TEXT,         -- JSON compatibility info
                    metadata TEXT               -- JSON additional metadata
                )
            """)
            
            # Model operations table - Track downloads, installations, etc.
            conn.execute("""
                CREATE TABLE IF NOT EXISTS model_operations (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,         -- download, install, uninstall, update
                    model_id TEXT,
                    status TEXT NOT NULL,       -- pending, running, completed, failed
                    progress REAL DEFAULT 0.0,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    error TEXT,
                    logs TEXT,                  -- JSON array
                    metadata TEXT               -- JSON
                )
            """)
            
            # User preferences table - Global user settings
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_preferences (
                    id TEXT PRIMARY KEY DEFAULT 'default',
                    communication_style TEXT,   -- JSON array
                    favorite_topics TEXT,       -- JSON array
                    avoided_topics TEXT,        -- JSON array
                    boundaries TEXT,            -- JSON array
                    triggers TEXT,              -- JSON array
                    nsfw_preferences TEXT,      -- JSON
                    privacy_settings TEXT,      -- JSON
                    ui_settings TEXT,           -- JSON
                    model_preferences TEXT,     -- JSON
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            
            # System logs table - Application logs and events
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level TEXT NOT NULL,        -- DEBUG, INFO, WARNING, ERROR, CRITICAL
                    category TEXT NOT NULL,     -- api, model, database, ui, etc.
                    message TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    agent_id TEXT,
                    user_id TEXT,
                    metadata TEXT,              -- JSON
                    stack_trace TEXT
                )
            """)
            
            # Error logs table - Detailed error tracking and recovery
            conn.execute("""
                CREATE TABLE IF NOT EXISTS error_logs (
                    error_id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,     -- model_loading, model_inference, database, etc.
                    severity TEXT NOT NULL,     -- low, medium, high, critical
                    error_type TEXT NOT NULL,   -- Exception class name
                    error_message TEXT NOT NULL,
                    traceback TEXT,
                    context TEXT,               -- JSON with error context
                    recovery_attempted BOOLEAN DEFAULT 0,
                    recovery_successful BOOLEAN DEFAULT 0,
                    recovery_strategy TEXT,
                    timestamp TEXT NOT NULL
                )
            """)
            
            # Image generation queue table - Persistent queue storage
            conn.execute("""
                CREATE TABLE IF NOT EXISTS image_generation_queue (
                    request_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    status TEXT NOT NULL,       -- queued, processing, completed, failed, cancelled
                    priority INTEGER NOT NULL DEFAULT 2,
                    prompt TEXT NOT NULL,
                    negative_prompt TEXT,
                    settings TEXT NOT NULL,     -- JSON generation settings
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT,
                    progress REAL DEFAULT 0.0,
                    error_message TEXT,
                    result TEXT,                -- JSON result data
                    retry_count INTEGER DEFAULT 0,
                    max_retries INTEGER DEFAULT 2,
                    timeout_seconds INTEGER DEFAULT 300,
                    worker_id TEXT,
                    FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE
                )
            """)
            
            # Create indexes for better performance
            self._create_indexes(conn)
            
            # Insert default user preferences if not exists
            self._insert_default_preferences(conn)
            
            conn.commit()
            print("Database initialized successfully")
            
        except Exception as e:
            conn.rollback()
            print(f"Database initialization failed: {e}")
            raise
        finally:
            conn.close()
    
    def _create_indexes(self, conn: sqlite3.Connection):
        """Create database indexes for better performance"""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_agents_active ON agents (is_active)",
            "CREATE INDEX IF NOT EXISTS idx_conversations_agent ON conversations (agent_id)",
            "CREATE INDEX IF NOT EXISTS idx_conversations_active ON conversations (archived)",
            "CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages (conversation_id)",
            "CREATE INDEX IF NOT EXISTS idx_messages_agent ON messages (agent_id)",
            "CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages (timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_messages_type ON messages (type)",
            "CREATE INDEX IF NOT EXISTS idx_messages_nsfw ON messages (nsfw)",
            "CREATE INDEX IF NOT EXISTS idx_memory_agent ON memory_embeddings (agent_id)",
            "CREATE INDEX IF NOT EXISTS idx_memory_importance ON memory_embeddings (importance)",
            "CREATE INDEX IF NOT EXISTS idx_memory_timestamp ON memory_embeddings (timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_relationship_events_agent ON relationship_events (agent_id)",
            "CREATE INDEX IF NOT EXISTS idx_relationship_events_type ON relationship_events (type)",
            "CREATE INDEX IF NOT EXISTS idx_milestones_agent ON milestones (agent_id)",
            "CREATE INDEX IF NOT EXISTS idx_generated_content_agent ON generated_content (agent_id)",
            "CREATE INDEX IF NOT EXISTS idx_generated_content_type ON generated_content (type)",
            "CREATE INDEX IF NOT EXISTS idx_models_type ON models (type)",
            "CREATE INDEX IF NOT EXISTS idx_models_active ON models (is_active)",
            "CREATE INDEX IF NOT EXISTS idx_system_logs_level ON system_logs (level)",
            "CREATE INDEX IF NOT EXISTS idx_system_logs_category ON system_logs (category)",
            "CREATE INDEX IF NOT EXISTS idx_system_logs_timestamp ON system_logs (timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_error_logs_category ON error_logs (category)",
            "CREATE INDEX IF NOT EXISTS idx_error_logs_severity ON error_logs (severity)",
            "CREATE INDEX IF NOT EXISTS idx_error_logs_timestamp ON error_logs (timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_error_logs_recovery ON error_logs (recovery_successful)",
            "CREATE INDEX IF NOT EXISTS idx_image_queue_agent ON image_generation_queue (agent_id)",
            "CREATE INDEX IF NOT EXISTS idx_image_queue_status ON image_generation_queue (status)",
            "CREATE INDEX IF NOT EXISTS idx_image_queue_priority ON image_generation_queue (priority)",
            "CREATE INDEX IF NOT EXISTS idx_image_queue_created ON image_generation_queue (created_at)"
        ]
        
        for index_sql in indexes:
            conn.execute(index_sql)
    
    def _insert_default_preferences(self, conn: sqlite3.Connection):
        """Insert default user preferences"""
        default_prefs = {
            'id': 'default',
            'communication_style': json.dumps(['friendly', 'casual']),
            'favorite_topics': json.dumps([]),
            'avoided_topics': json.dumps([]),
            'boundaries': json.dumps([]),
            'triggers': json.dumps([]),
            'nsfw_preferences': json.dumps({
                'enabled': False,
                'content_types': [],
                'limits': [],
                'safe_words': ['stop', 'pause', 'break']
            }),
            'privacy_settings': json.dumps({
                'encrypt_conversations': True,
                'auto_delete_old_messages': False,
                'backup_enabled': True
            }),
            'ui_settings': json.dumps({
                'theme': 'dark',
                'avatar_visible': True,
                'notifications_enabled': True
            }),
            'model_preferences': json.dumps({
                'auto_download_updates': False,
                'prefer_quality_over_speed': True,
                'gpu_acceleration': True
            }),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        # Check if default preferences exist
        cursor = conn.execute("SELECT id FROM user_preferences WHERE id = 'default'")
        if not cursor.fetchone():
            placeholders = ', '.join(['?' for _ in default_prefs])
            columns = ', '.join(default_prefs.keys())
            conn.execute(
                f"INSERT INTO user_preferences ({columns}) VALUES ({placeholders})",
                list(default_prefs.values())
            )

# Data Access Objects (DAOs)
class AgentDAO:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def create_agent(self, agent_data: Dict[str, Any]) -> str:
        """Create a new agent"""
        conn = self.db.get_connection()
        
        try:
            # Encrypt sensitive data
            personality_encrypted = self.db.encrypt_data(json.dumps(agent_data['personality']))
            appearance_encrypted = self.db.encrypt_data(json.dumps(agent_data['appearance']))
            relationship_encrypted = self.db.encrypt_data(json.dumps(agent_data['relationship']))
            
            conn.execute("""
                INSERT INTO agents (id, name, personality, appearance, voice, relationship, created_at, last_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                agent_data['id'],
                agent_data['name'],
                personality_encrypted,
                appearance_encrypted,
                json.dumps(agent_data['voice']),
                relationship_encrypted,
                agent_data['created_at'],
                agent_data['last_active']
            ))
            
            conn.commit()
            return agent_data['id']
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get agent by ID"""
        conn = self.db.get_connection()
        
        try:
            cursor = conn.execute("SELECT * FROM agents WHERE id = ? AND is_active = 1", (agent_id,))
            row = cursor.fetchone()
            
            if row:
                agent = dict(row)
                # Decrypt sensitive data
                agent['personality'] = json.loads(self.db.decrypt_data(agent['personality']))
                agent['appearance'] = json.loads(self.db.decrypt_data(agent['appearance']))
                agent['relationship'] = json.loads(self.db.decrypt_data(agent['relationship']))
                agent['voice'] = json.loads(agent['voice'])
                return agent
            
            return None
            
        finally:
            conn.close()
    
    def list_agents(self) -> List[Dict[str, Any]]:
        """List all active agents"""
        conn = self.db.get_connection()
        
        try:
            cursor = conn.execute("""
                SELECT id, name, created_at, last_active 
                FROM agents 
                WHERE is_active = 1 
                ORDER BY last_active DESC
            """)
            
            return [dict(row) for row in cursor.fetchall()]
            
        finally:
            conn.close()
    
    def update_agent(self, agent_id: str, updates: Dict[str, Any]) -> bool:
        """Update agent data"""
        conn = self.db.get_connection()
        
        try:
            # Prepare update fields
            set_clauses = []
            values = []
            
            for field, value in updates.items():
                if field in ['personality', 'appearance', 'relationship']:
                    # Encrypt sensitive fields
                    set_clauses.append(f"{field} = ?")
                    values.append(self.db.encrypt_data(json.dumps(value)))
                elif field == 'voice':
                    set_clauses.append(f"{field} = ?")
                    values.append(json.dumps(value))
                else:
                    set_clauses.append(f"{field} = ?")
                    values.append(value)
            
            if set_clauses:
                values.append(agent_id)
                sql = f"UPDATE agents SET {', '.join(set_clauses)} WHERE id = ?"
                conn.execute(sql, values)
                conn.commit()
                return True
            
            return False
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def delete_agent(self, agent_id: str) -> bool:
        """Soft delete agent (mark as inactive)"""
        conn = self.db.get_connection()
        
        try:
            conn.execute("UPDATE agents SET is_active = 0 WHERE id = ?", (agent_id,))
            conn.commit()
            return True
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

class ConversationDAO:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def create_conversation(self, conversation_data: Dict[str, Any]) -> str:
        """Create a new conversation"""
        conn = self.db.get_connection()
        
        try:
            conn.execute("""
                INSERT INTO conversations (id, agent_id, title, started_at, last_message_at, context, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                conversation_data['id'],
                conversation_data['agent_id'],
                conversation_data.get('title'),
                conversation_data['started_at'],
                conversation_data['last_message_at'],
                json.dumps(conversation_data.get('context', {})),
                json.dumps(conversation_data.get('tags', []))
            ))
            
            conn.commit()
            return conversation_data['id']
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def add_message(self, message_data: Dict[str, Any]) -> str:
        """Add a message to conversation"""
        conn = self.db.get_connection()
        
        try:
            # Encrypt sensitive content
            content = message_data['content']
            if message_data.get('nsfw', False) or 'intimate' in message_data.get('metadata', {}):
                content = self.db.encrypt_data(content)
            
            conn.execute("""
                INSERT INTO messages (
                    id, conversation_id, agent_id, type, sender, content, 
                    metadata, timestamp, importance, emotional_weight, nsfw
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                message_data['id'],
                message_data['conversation_id'],
                message_data['agent_id'],
                message_data['type'],
                message_data['sender'],
                content,
                json.dumps(message_data.get('metadata', {})),
                message_data['timestamp'],
                message_data.get('importance', 0.5),
                message_data.get('emotional_weight', 0.0),
                message_data.get('nsfw', False)
            ))
            
            # Update conversation last_message_at and message_count
            conn.execute("""
                UPDATE conversations 
                SET last_message_at = ?, message_count = message_count + 1
                WHERE id = ?
            """, (message_data['timestamp'], message_data['conversation_id']))
            
            conn.commit()
            return message_data['id']
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

# Initialize database instance
db_manager = DatabaseManager()
agent_dao = AgentDAO(db_manager)
conversation_dao = ConversationDAO(db_manager)

def init_database():
    """Initialize database - called from main.py"""
    db_manager.init_database()

def get_db_manager() -> DatabaseManager:
    """Get database manager instance"""
    return db_manager
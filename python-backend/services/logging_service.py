"""
Comprehensive logging service for the AI Girlfriend Assistant
"""

import logging
import logging.handlers
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from enum import Enum

class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class LogCategory(Enum):
    API = "api"
    MODEL = "model"
    DATABASE = "database"
    UI = "ui"
    VOICE = "voice"
    IMAGE = "image"
    MEMORY = "memory"
    SYSTEM = "system"
    SECURITY = "security"

class LoggingService:
    def __init__(self):
        self.logs_dir = Path("data/logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup different loggers for different components
        self.loggers = {}
        self._setup_loggers()
    
    def _setup_loggers(self):
        """Setup loggers for different categories"""
        
        # Main application logger
        self._setup_logger(
            "main",
            self.logs_dir / "main.log",
            level=logging.INFO,
            format_string="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        
        # Error logger (for errors and critical issues)
        self._setup_logger(
            "error",
            self.logs_dir / "error.log",
            level=logging.ERROR,
            format_string="%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
        )
        
        # API logger (for API requests and responses)
        self._setup_logger(
            "api",
            self.logs_dir / "api.log",
            level=logging.INFO,
            format_string="%(asctime)s - %(levelname)s - %(message)s"
        )
        
        # Model logger (for AI model operations)
        self._setup_logger(
            "model",
            self.logs_dir / "model.log",
            level=logging.INFO,
            format_string="%(asctime)s - %(levelname)s - %(message)s"
        )
        
        # Performance logger (for performance metrics)
        self._setup_logger(
            "performance",
            self.logs_dir / "performance.log",
            level=logging.INFO,
            format_string="%(asctime)s - %(message)s"
        )
        
        # Security logger (for security events)
        self._setup_logger(
            "security",
            self.logs_dir / "security.log",
            level=logging.WARNING,
            format_string="%(asctime)s - %(levelname)s - %(message)s"
        )
    
    def _setup_logger(
        self,
        name: str,
        log_file: Path,
        level: int = logging.INFO,
        format_string: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        max_bytes: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5
    ):
        """Setup a rotating file logger"""
        
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        # Remove existing handlers to avoid duplicates
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
        
        # Create rotating file handler
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        
        # Create console handler for development
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)  # Only warnings and above to console
        
        # Create formatters
        file_formatter = logging.Formatter(format_string)
        console_formatter = logging.Formatter("%(levelname)s - %(message)s")
        
        file_handler.setFormatter(file_formatter)
        console_handler.setFormatter(console_formatter)
        
        # Add handlers to logger
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        # Store logger reference
        self.loggers[name] = logger
    
    def get_logger(self, category: LogCategory) -> logging.Logger:
        """Get logger for specific category"""
        category_mapping = {
            LogCategory.API: "api",
            LogCategory.MODEL: "model",
            LogCategory.DATABASE: "main",
            LogCategory.UI: "main",
            LogCategory.VOICE: "model",
            LogCategory.IMAGE: "model",
            LogCategory.MEMORY: "model",
            LogCategory.SYSTEM: "main",
            LogCategory.SECURITY: "security"
        }
        
        logger_name = category_mapping.get(category, "main")
        return self.loggers.get(logger_name, self.loggers["main"])
    
    def log_api_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        response_time: float,
        client_ip: str = "unknown",
        user_agent: str = "unknown",
        error: Optional[str] = None
    ):
        """Log API request details"""
        
        log_data = {
            "type": "api_request",
            "method": method,
            "endpoint": endpoint,
            "status_code": status_code,
            "response_time_ms": round(response_time * 1000, 2),
            "client_ip": client_ip,
            "user_agent": user_agent,
            "timestamp": datetime.now().isoformat()
        }
        
        if error:
            log_data["error"] = error
        
        logger = self.get_logger(LogCategory.API)
        
        if status_code >= 500:
            logger.error(json.dumps(log_data))
        elif status_code >= 400:
            logger.warning(json.dumps(log_data))
        else:
            logger.info(json.dumps(log_data))
    
    def log_model_operation(
        self,
        operation: str,
        model_name: str,
        duration: float,
        success: bool,
        details: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None
    ):
        """Log model operation details"""
        
        log_data = {
            "type": "model_operation",
            "operation": operation,
            "model_name": model_name,
            "duration_ms": round(duration * 1000, 2),
            "success": success,
            "timestamp": datetime.now().isoformat()
        }
        
        if details:
            log_data["details"] = details
        
        if error:
            log_data["error"] = error
        
        logger = self.get_logger(LogCategory.MODEL)
        
        if not success:
            logger.error(json.dumps(log_data))
        else:
            logger.info(json.dumps(log_data))
    
    def log_performance_metric(
        self,
        metric_name: str,
        value: float,
        unit: str = "ms",
        context: Optional[Dict[str, Any]] = None
    ):
        """Log performance metrics"""
        
        log_data = {
            "type": "performance_metric",
            "metric": metric_name,
            "value": value,
            "unit": unit,
            "timestamp": datetime.now().isoformat()
        }
        
        if context:
            log_data["context"] = context
        
        logger = self.get_logger(LogCategory.SYSTEM)
        logger.info(json.dumps(log_data))
    
    def log_security_event(
        self,
        event_type: str,
        severity: str,
        description: str,
        client_ip: str = "unknown",
        user_agent: str = "unknown",
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """Log security events"""
        
        log_data = {
            "type": "security_event",
            "event_type": event_type,
            "severity": severity,
            "description": description,
            "client_ip": client_ip,
            "user_agent": user_agent,
            "timestamp": datetime.now().isoformat()
        }
        
        if additional_data:
            log_data["additional_data"] = additional_data
        
        logger = self.get_logger(LogCategory.SECURITY)
        
        if severity.upper() in ["HIGH", "CRITICAL"]:
            logger.critical(json.dumps(log_data))
        elif severity.upper() == "MEDIUM":
            logger.error(json.dumps(log_data))
        else:
            logger.warning(json.dumps(log_data))
    
    def log_database_operation(
        self,
        operation: str,
        table: str,
        duration: float,
        success: bool,
        rows_affected: int = 0,
        error: Optional[str] = None
    ):
        """Log database operations"""
        
        log_data = {
            "type": "database_operation",
            "operation": operation,
            "table": table,
            "duration_ms": round(duration * 1000, 2),
            "success": success,
            "rows_affected": rows_affected,
            "timestamp": datetime.now().isoformat()
        }
        
        if error:
            log_data["error"] = error
        
        logger = self.get_logger(LogCategory.DATABASE)
        
        if not success:
            logger.error(json.dumps(log_data))
        else:
            logger.info(json.dumps(log_data))
    
    def get_log_statistics(self) -> Dict[str, Any]:
        """Get logging statistics"""
        
        stats = {
            "log_files": {},
            "total_size_bytes": 0,
            "timestamp": datetime.now().isoformat()
        }
        
        for log_file in self.logs_dir.glob("*.log"):
            if log_file.exists():
                size = log_file.stat().st_size
                stats["log_files"][log_file.name] = {
                    "size_bytes": size,
                    "size_mb": round(size / (1024 * 1024), 2),
                    "modified": datetime.fromtimestamp(log_file.stat().st_mtime).isoformat()
                }
                stats["total_size_bytes"] += size
        
        stats["total_size_mb"] = round(stats["total_size_bytes"] / (1024 * 1024), 2)
        
        return stats
    
    def cleanup_old_logs(self, days_to_keep: int = 30):
        """Clean up old log files"""
        
        import time
        cutoff_time = time.time() - (days_to_keep * 24 * 60 * 60)
        
        cleaned_files = []
        
        for log_file in self.logs_dir.glob("*.log.*"):  # Rotated log files
            if log_file.stat().st_mtime < cutoff_time:
                try:
                    log_file.unlink()
                    cleaned_files.append(str(log_file))
                except Exception as e:
                    self.get_logger(LogCategory.SYSTEM).error(f"Failed to delete old log file {log_file}: {e}")
        
        if cleaned_files:
            self.get_logger(LogCategory.SYSTEM).info(f"Cleaned up {len(cleaned_files)} old log files")
        
        return cleaned_files
    
    def export_logs(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        categories: Optional[list] = None,
        output_file: Optional[str] = None
    ) -> str:
        """Export logs for analysis"""
        
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"data/exports/logs_export_{timestamp}.json"
        
        # Create exports directory
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        
        exported_logs = []
        
        # Read and filter logs
        for log_file in self.logs_dir.glob("*.log"):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            # Try to parse as JSON, fallback to plain text
                            try:
                                log_entry = json.loads(line.split(' - ', 3)[-1])
                                log_entry["source_file"] = log_file.name
                                exported_logs.append(log_entry)
                            except (json.JSONDecodeError, IndexError):
                                # Plain text log entry
                                exported_logs.append({
                                    "message": line,
                                    "source_file": log_file.name,
                                    "type": "plain_text"
                                })
            except Exception as e:
                self.get_logger(LogCategory.SYSTEM).error(f"Failed to read log file {log_file}: {e}")
        
        # Apply filters
        if start_date or end_date or categories:
            filtered_logs = []
            for log_entry in exported_logs:
                # Date filtering
                if start_date or end_date:
                    try:
                        log_time = datetime.fromisoformat(log_entry.get("timestamp", ""))
                        if start_date and log_time < start_date:
                            continue
                        if end_date and log_time > end_date:
                            continue
                    except (ValueError, TypeError):
                        continue
                
                # Category filtering
                if categories:
                    log_type = log_entry.get("type", "")
                    if not any(cat in log_type for cat in categories):
                        continue
                
                filtered_logs.append(log_entry)
            
            exported_logs = filtered_logs
        
        # Write export file
        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "total_entries": len(exported_logs),
            "filters": {
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None,
                "categories": categories
            },
            "logs": exported_logs
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        self.get_logger(LogCategory.SYSTEM).info(f"Exported {len(exported_logs)} log entries to {output_file}")
        
        return output_file

# Global logging service instance
logging_service = LoggingService()
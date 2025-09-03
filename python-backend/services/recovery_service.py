"""
System recovery and data backup service
"""

import json
import shutil
import sqlite3
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

from .logging_service import logging_service, LogCategory
from ..models.database import db_manager

class RecoveryService:
    def __init__(self):
        self.logger = logging_service.get_logger(LogCategory.SYSTEM)
        self.backup_dir = Path("data/backups")
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Recovery configuration
        self.max_backups = 10
        self.backup_interval_hours = 6
        self.corruption_check_interval = 24  # hours
        
        # Initialize recovery state
        self.recovery_state = {
            "last_backup": None,
            "last_corruption_check": None,
            "recovery_attempts": 0,
            "system_health": "healthy"
        }
        
        self._load_recovery_state()
    
    def _load_recovery_state(self):
        """Load recovery state from file"""
        state_file = Path("data/recovery_state.json")
        if state_file.exists():
            try:
                with open(state_file) as f:
                    self.recovery_state.update(json.load(f))
            except Exception as e:
                self.logger.error(f"Failed to load recovery state: {e}")
    
    def _save_recovery_state(self):
        """Save recovery state to file"""
        state_file = Path("data/recovery_state.json")
        try:
            with open(state_file, 'w') as f:
                json.dump(self.recovery_state, f, indent=2, default=str)
        except Exception as e:
            self.logger.error(f"Failed to save recovery state: {e}")
    
    async def create_backup(self, backup_type: str = "automatic") -> Dict[str, Any]:
        """Create a comprehensive system backup"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"backup_{backup_type}_{timestamp}"
        backup_path = self.backup_dir / backup_name
        backup_path.mkdir(exist_ok=True)
        
        backup_info = {
            "name": backup_name,
            "type": backup_type,
            "timestamp": datetime.now().isoformat(),
            "status": "in_progress",
            "components": {},
            "size_bytes": 0,
            "errors": []
        }
        
        try:
            # Backup database
            db_backup_result = await self._backup_database(backup_path)
            backup_info["components"]["database"] = db_backup_result
            
            # Backup models
            models_backup_result = await self._backup_models(backup_path)
            backup_info["components"]["models"] = models_backup_result
            
            # Backup generated content
            content_backup_result = await self._backup_generated_content(backup_path)
            backup_info["components"]["generated_content"] = content_backup_result
            
            # Backup configuration
            config_backup_result = await self._backup_configuration(backup_path)
            backup_info["components"]["configuration"] = config_backup_result
            
            # Backup logs (recent only)
            logs_backup_result = await self._backup_logs(backup_path)
            backup_info["components"]["logs"] = logs_backup_result
            
            # Calculate total backup size
            backup_info["size_bytes"] = sum(
                component.get("size_bytes", 0) 
                for component in backup_info["components"].values()
            )
            
            # Create backup manifest
            manifest_path = backup_path / "manifest.json"
            with open(manifest_path, 'w') as f:
                json.dump(backup_info, f, indent=2)
            
            backup_info["status"] = "completed"
            
            # Update recovery state
            self.recovery_state["last_backup"] = datetime.now().isoformat()
            self._save_recovery_state()
            
            # Cleanup old backups
            await self._cleanup_old_backups()
            
            self.logger.info(f"Backup created successfully: {backup_name}")
            
        except Exception as e:
            backup_info["status"] = "failed"
            backup_info["errors"].append(str(e))
            self.logger.error(f"Backup creation failed: {e}")
        
        return backup_info
    
    async def _backup_database(self, backup_path: Path) -> Dict[str, Any]:
        """Backup the SQLite database"""
        
        result = {
            "status": "completed",
            "size_bytes": 0,
            "files": [],
            "errors": []
        }
        
        try:
            # Get database path
            db_path = Path(db_manager.db_path)
            
            if db_path.exists():
                # Create database backup
                db_backup_path = backup_path / "database.db"
                shutil.copy2(db_path, db_backup_path)
                
                result["files"].append("database.db")
                result["size_bytes"] = db_backup_path.stat().st_size
                
                # Create database dump as well
                dump_path = backup_path / "database_dump.sql"
                await self._create_database_dump(db_path, dump_path)
                result["files"].append("database_dump.sql")
                result["size_bytes"] += dump_path.stat().st_size
                
            else:
                result["errors"].append("Database file not found")
                
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def _create_database_dump(self, db_path: Path, dump_path: Path):
        """Create a SQL dump of the database"""
        
        try:
            with sqlite3.connect(db_path) as conn:
                with open(dump_path, 'w') as f:
                    for line in conn.iterdump():
                        f.write(f"{line}\n")
        except Exception as e:
            self.logger.error(f"Failed to create database dump: {e}")
    
    async def _backup_models(self, backup_path: Path) -> Dict[str, Any]:
        """Backup AI models (metadata only, not the large files)"""
        
        result = {
            "status": "completed",
            "size_bytes": 0,
            "files": [],
            "errors": []
        }
        
        try:
            models_dir = Path("data/models")
            if models_dir.exists():
                # Create models backup directory
                models_backup_dir = backup_path / "models"
                models_backup_dir.mkdir(exist_ok=True)
                
                # Backup model metadata and small files
                for model_file in models_dir.rglob("*"):
                    if model_file.is_file():
                        # Only backup small files (configs, metadata, etc.)
                        if model_file.stat().st_size < 10 * 1024 * 1024:  # 10MB limit
                            relative_path = model_file.relative_to(models_dir)
                            backup_file_path = models_backup_dir / relative_path
                            backup_file_path.parent.mkdir(parents=True, exist_ok=True)
                            
                            shutil.copy2(model_file, backup_file_path)
                            result["files"].append(str(relative_path))
                            result["size_bytes"] += backup_file_path.stat().st_size
                
                # Create model inventory
                inventory = await self._create_model_inventory()
                inventory_path = models_backup_dir / "model_inventory.json"
                with open(inventory_path, 'w') as f:
                    json.dump(inventory, f, indent=2)
                
                result["files"].append("model_inventory.json")
                result["size_bytes"] += inventory_path.stat().st_size
                
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def _create_model_inventory(self) -> Dict[str, Any]:
        """Create an inventory of all models"""
        
        inventory = {
            "timestamp": datetime.now().isoformat(),
            "models": []
        }
        
        try:
            models_dir = Path("data/models")
            if models_dir.exists():
                for model_file in models_dir.rglob("*"):
                    if model_file.is_file() and model_file.suffix in ['.gguf', '.bin', '.safetensors', '.pt', '.pth']:
                        model_info = {
                            "name": model_file.name,
                            "path": str(model_file.relative_to(models_dir)),
                            "size_bytes": model_file.stat().st_size,
                            "modified": datetime.fromtimestamp(model_file.stat().st_mtime).isoformat(),
                            "type": model_file.suffix
                        }
                        inventory["models"].append(model_info)
        
        except Exception as e:
            self.logger.error(f"Failed to create model inventory: {e}")
        
        return inventory
    
    async def _backup_generated_content(self, backup_path: Path) -> Dict[str, Any]:
        """Backup generated images and audio"""
        
        result = {
            "status": "completed",
            "size_bytes": 0,
            "files": [],
            "errors": []
        }
        
        try:
            content_dirs = ["data/images", "data/voice", "data/cache"]
            
            for content_dir_path in content_dirs:
                content_dir = Path(content_dir_path)
                if content_dir.exists():
                    backup_content_dir = backup_path / content_dir.name
                    
                    # Only backup recent content (last 30 days)
                    cutoff_date = datetime.now() - timedelta(days=30)
                    
                    for content_file in content_dir.rglob("*"):
                        if content_file.is_file():
                            file_modified = datetime.fromtimestamp(content_file.stat().st_mtime)
                            
                            if file_modified > cutoff_date:
                                relative_path = content_file.relative_to(content_dir)
                                backup_file_path = backup_content_dir / relative_path
                                backup_file_path.parent.mkdir(parents=True, exist_ok=True)
                                
                                shutil.copy2(content_file, backup_file_path)
                                result["files"].append(f"{content_dir.name}/{relative_path}")
                                result["size_bytes"] += backup_file_path.stat().st_size
                
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def _backup_configuration(self, backup_path: Path) -> Dict[str, Any]:
        """Backup configuration files"""
        
        result = {
            "status": "completed",
            "size_bytes": 0,
            "files": [],
            "errors": []
        }
        
        try:
            config_files = [
                "data/recovery_state.json",
                "data/settings.json",
                ".env"
            ]
            
            config_backup_dir = backup_path / "config"
            config_backup_dir.mkdir(exist_ok=True)
            
            for config_file_path in config_files:
                config_file = Path(config_file_path)
                if config_file.exists():
                    backup_file_path = config_backup_dir / config_file.name
                    shutil.copy2(config_file, backup_file_path)
                    
                    result["files"].append(config_file.name)
                    result["size_bytes"] += backup_file_path.stat().st_size
                
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def _backup_logs(self, backup_path: Path) -> Dict[str, Any]:
        """Backup recent log files"""
        
        result = {
            "status": "completed",
            "size_bytes": 0,
            "files": [],
            "errors": []
        }
        
        try:
            logs_dir = Path("data/logs")
            if logs_dir.exists():
                logs_backup_dir = backup_path / "logs"
                logs_backup_dir.mkdir(exist_ok=True)
                
                # Only backup recent logs (last 7 days)
                cutoff_date = datetime.now() - timedelta(days=7)
                
                for log_file in logs_dir.glob("*.log"):
                    if log_file.is_file():
                        file_modified = datetime.fromtimestamp(log_file.stat().st_mtime)
                        
                        if file_modified > cutoff_date:
                            backup_file_path = logs_backup_dir / log_file.name
                            shutil.copy2(log_file, backup_file_path)
                            
                            result["files"].append(log_file.name)
                            result["size_bytes"] += backup_file_path.stat().st_size
                
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def _cleanup_old_backups(self):
        """Remove old backups to save space"""
        
        try:
            backups = []
            for backup_dir in self.backup_dir.iterdir():
                if backup_dir.is_dir() and backup_dir.name.startswith("backup_"):
                    manifest_path = backup_dir / "manifest.json"
                    if manifest_path.exists():
                        try:
                            with open(manifest_path) as f:
                                manifest = json.load(f)
                            backups.append((backup_dir, manifest["timestamp"]))
                        except Exception:
                            # If manifest is corrupted, use directory modification time
                            backups.append((backup_dir, datetime.fromtimestamp(backup_dir.stat().st_mtime).isoformat()))
            
            # Sort by timestamp (newest first)
            backups.sort(key=lambda x: x[1], reverse=True)
            
            # Remove old backups
            for backup_dir, _ in backups[self.max_backups:]:
                try:
                    shutil.rmtree(backup_dir)
                    self.logger.info(f"Removed old backup: {backup_dir.name}")
                except Exception as e:
                    self.logger.error(f"Failed to remove old backup {backup_dir.name}: {e}")
                    
        except Exception as e:
            self.logger.error(f"Failed to cleanup old backups: {e}")
    
    async def restore_from_backup(self, backup_name: str) -> Dict[str, Any]:
        """Restore system from backup"""
        
        backup_path = self.backup_dir / backup_name
        if not backup_path.exists():
            return {
                "status": "failed",
                "error": f"Backup {backup_name} not found"
            }
        
        manifest_path = backup_path / "manifest.json"
        if not manifest_path.exists():
            return {
                "status": "failed",
                "error": f"Backup manifest not found for {backup_name}"
            }
        
        restore_info = {
            "backup_name": backup_name,
            "timestamp": datetime.now().isoformat(),
            "status": "in_progress",
            "components": {},
            "errors": []
        }
        
        try:
            # Load backup manifest
            with open(manifest_path) as f:
                manifest = json.load(f)
            
            # Restore database
            if "database" in manifest["components"]:
                db_restore_result = await self._restore_database(backup_path)
                restore_info["components"]["database"] = db_restore_result
            
            # Restore configuration
            if "configuration" in manifest["components"]:
                config_restore_result = await self._restore_configuration(backup_path)
                restore_info["components"]["configuration"] = config_restore_result
            
            # Restore generated content
            if "generated_content" in manifest["components"]:
                content_restore_result = await self._restore_generated_content(backup_path)
                restore_info["components"]["generated_content"] = content_restore_result
            
            restore_info["status"] = "completed"
            
            # Update recovery state
            self.recovery_state["recovery_attempts"] += 1
            self._save_recovery_state()
            
            self.logger.info(f"System restored from backup: {backup_name}")
            
        except Exception as e:
            restore_info["status"] = "failed"
            restore_info["errors"].append(str(e))
            self.logger.error(f"Restore failed: {e}")
        
        return restore_info
    
    async def _restore_database(self, backup_path: Path) -> Dict[str, Any]:
        """Restore database from backup"""
        
        result = {
            "status": "completed",
            "errors": []
        }
        
        try:
            db_backup_path = backup_path / "database.db"
            if db_backup_path.exists():
                # Create backup of current database
                current_db_path = Path(db_manager.db_path)
                if current_db_path.exists():
                    backup_current_path = current_db_path.with_suffix(".backup")
                    shutil.copy2(current_db_path, backup_current_path)
                
                # Restore database
                shutil.copy2(db_backup_path, current_db_path)
                
                # Verify database integrity
                if not await self._verify_database_integrity():
                    # Restore failed, revert to backup
                    if backup_current_path.exists():
                        shutil.copy2(backup_current_path, current_db_path)
                    result["status"] = "failed"
                    result["errors"].append("Database integrity check failed after restore")
                
            else:
                result["status"] = "failed"
                result["errors"].append("Database backup file not found")
                
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def _restore_configuration(self, backup_path: Path) -> Dict[str, Any]:
        """Restore configuration files from backup"""
        
        result = {
            "status": "completed",
            "errors": []
        }
        
        try:
            config_backup_dir = backup_path / "config"
            if config_backup_dir.exists():
                for config_file in config_backup_dir.iterdir():
                    if config_file.is_file():
                        target_path = Path("data") / config_file.name
                        target_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(config_file, target_path)
                        
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def _restore_generated_content(self, backup_path: Path) -> Dict[str, Any]:
        """Restore generated content from backup"""
        
        result = {
            "status": "completed",
            "errors": []
        }
        
        try:
            content_dirs = ["images", "voice", "cache"]
            
            for content_dir_name in content_dirs:
                content_backup_dir = backup_path / content_dir_name
                if content_backup_dir.exists():
                    target_dir = Path("data") / content_dir_name
                    target_dir.mkdir(parents=True, exist_ok=True)
                    
                    # Copy all files from backup
                    for backup_file in content_backup_dir.rglob("*"):
                        if backup_file.is_file():
                            relative_path = backup_file.relative_to(content_backup_dir)
                            target_file = target_dir / relative_path
                            target_file.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(backup_file, target_file)
                            
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
        
        return result
    
    async def check_system_health(self) -> Dict[str, Any]:
        """Perform comprehensive system health check"""
        
        health_report = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "healthy",
            "checks": {},
            "issues": [],
            "recommendations": []
        }
        
        # Check database integrity
        db_check = await self._check_database_health()
        health_report["checks"]["database"] = db_check
        if db_check["status"] != "healthy":
            health_report["overall_status"] = "degraded"
            health_report["issues"].extend(db_check.get("issues", []))
        
        # Check disk space
        disk_check = await self._check_disk_space()
        health_report["checks"]["disk_space"] = disk_check
        if disk_check["status"] != "healthy":
            health_report["overall_status"] = "degraded"
            health_report["issues"].extend(disk_check.get("issues", []))
        
        # Check model files
        models_check = await self._check_model_files()
        health_report["checks"]["models"] = models_check
        if models_check["status"] != "healthy":
            health_report["overall_status"] = "degraded"
            health_report["issues"].extend(models_check.get("issues", []))
        
        # Check log files
        logs_check = await self._check_log_files()
        health_report["checks"]["logs"] = logs_check
        if logs_check["status"] != "healthy":
            health_report["overall_status"] = "degraded"
            health_report["issues"].extend(logs_check.get("issues", []))
        
        # Update recovery state
        self.recovery_state["system_health"] = health_report["overall_status"]
        self.recovery_state["last_corruption_check"] = datetime.now().isoformat()
        self._save_recovery_state()
        
        return health_report
    
    async def _check_database_health(self) -> Dict[str, Any]:
        """Check database integrity and health"""
        
        check_result = {
            "status": "healthy",
            "issues": [],
            "details": {}
        }
        
        try:
            # Check if database file exists
            db_path = Path(db_manager.db_path)
            if not db_path.exists():
                check_result["status"] = "critical"
                check_result["issues"].append("Database file not found")
                return check_result
            
            # Check database integrity
            if not await self._verify_database_integrity():
                check_result["status"] = "critical"
                check_result["issues"].append("Database integrity check failed")
            
            # Check database size
            db_size = db_path.stat().st_size
            check_result["details"]["size_bytes"] = db_size
            check_result["details"]["size_mb"] = round(db_size / (1024 * 1024), 2)
            
            # Check table counts
            try:
                stats = db_manager.get_database_stats()
                check_result["details"]["stats"] = stats
            except Exception as e:
                check_result["status"] = "degraded"
                check_result["issues"].append(f"Failed to get database stats: {e}")
            
        except Exception as e:
            check_result["status"] = "critical"
            check_result["issues"].append(f"Database health check failed: {e}")
        
        return check_result
    
    async def _verify_database_integrity(self) -> bool:
        """Verify database integrity"""
        
        try:
            with sqlite3.connect(db_manager.db_path) as conn:
                cursor = conn.execute("PRAGMA integrity_check")
                result = cursor.fetchone()
                return result[0] == "ok"
        except Exception:
            return False
    
    async def _check_disk_space(self) -> Dict[str, Any]:
        """Check available disk space"""
        
        check_result = {
            "status": "healthy",
            "issues": [],
            "details": {}
        }
        
        try:
            import shutil
            
            # Check data directory space
            data_dir = Path("data")
            total, used, free = shutil.disk_usage(data_dir)
            
            check_result["details"] = {
                "total_bytes": total,
                "used_bytes": used,
                "free_bytes": free,
                "total_gb": round(total / (1024**3), 2),
                "used_gb": round(used / (1024**3), 2),
                "free_gb": round(free / (1024**3), 2),
                "usage_percent": round((used / total) * 100, 2)
            }
            
            # Check if disk space is low
            if free < 1024**3:  # Less than 1GB free
                check_result["status"] = "critical"
                check_result["issues"].append("Critically low disk space (< 1GB free)")
            elif free < 5 * 1024**3:  # Less than 5GB free
                check_result["status"] = "degraded"
                check_result["issues"].append("Low disk space (< 5GB free)")
            
        except Exception as e:
            check_result["status"] = "unknown"
            check_result["issues"].append(f"Failed to check disk space: {e}")
        
        return check_result
    
    async def _check_model_files(self) -> Dict[str, Any]:
        """Check model files integrity"""
        
        check_result = {
            "status": "healthy",
            "issues": [],
            "details": {
                "total_models": 0,
                "corrupted_models": 0,
                "missing_models": 0
            }
        }
        
        try:
            models_dir = Path("data/models")
            if models_dir.exists():
                model_files = list(models_dir.rglob("*"))
                model_files = [f for f in model_files if f.is_file() and f.suffix in ['.gguf', '.bin', '.safetensors', '.pt', '.pth']]
                
                check_result["details"]["total_models"] = len(model_files)
                
                # Basic file integrity check (file exists and has size > 0)
                for model_file in model_files:
                    try:
                        if model_file.stat().st_size == 0:
                            check_result["details"]["corrupted_models"] += 1
                            check_result["issues"].append(f"Empty model file: {model_file.name}")
                    except Exception:
                        check_result["details"]["missing_models"] += 1
                        check_result["issues"].append(f"Inaccessible model file: {model_file.name}")
                
                if check_result["details"]["corrupted_models"] > 0 or check_result["details"]["missing_models"] > 0:
                    check_result["status"] = "degraded"
            
        except Exception as e:
            check_result["status"] = "unknown"
            check_result["issues"].append(f"Failed to check model files: {e}")
        
        return check_result
    
    async def _check_log_files(self) -> Dict[str, Any]:
        """Check log files health"""
        
        check_result = {
            "status": "healthy",
            "issues": [],
            "details": {}
        }
        
        try:
            logs_dir = Path("data/logs")
            if logs_dir.exists():
                log_files = list(logs_dir.glob("*.log"))
                total_size = sum(f.stat().st_size for f in log_files if f.exists())
                
                check_result["details"] = {
                    "total_log_files": len(log_files),
                    "total_size_bytes": total_size,
                    "total_size_mb": round(total_size / (1024 * 1024), 2)
                }
                
                # Check if logs are taking too much space
                if total_size > 500 * 1024 * 1024:  # 500MB
                    check_result["status"] = "degraded"
                    check_result["issues"].append("Log files taking excessive disk space (> 500MB)")
            
        except Exception as e:
            check_result["status"] = "unknown"
            check_result["issues"].append(f"Failed to check log files: {e}")
        
        return check_result
    
    def get_backup_list(self) -> List[Dict[str, Any]]:
        """Get list of available backups"""
        
        backups = []
        
        try:
            for backup_dir in self.backup_dir.iterdir():
                if backup_dir.is_dir() and backup_dir.name.startswith("backup_"):
                    manifest_path = backup_dir / "manifest.json"
                    
                    if manifest_path.exists():
                        try:
                            with open(manifest_path) as f:
                                manifest = json.load(f)
                            
                            backup_info = {
                                "name": backup_dir.name,
                                "timestamp": manifest.get("timestamp"),
                                "type": manifest.get("type", "unknown"),
                                "status": manifest.get("status", "unknown"),
                                "size_bytes": manifest.get("size_bytes", 0),
                                "size_mb": round(manifest.get("size_bytes", 0) / (1024 * 1024), 2),
                                "components": list(manifest.get("components", {}).keys())
                            }
                            
                            backups.append(backup_info)
                            
                        except Exception as e:
                            self.logger.error(f"Failed to read backup manifest {manifest_path}: {e}")
            
            # Sort by timestamp (newest first)
            backups.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
            
        except Exception as e:
            self.logger.error(f"Failed to get backup list: {e}")
        
        return backups

# Global recovery service instance
recovery_service = RecoveryService()
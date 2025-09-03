"""
Enhanced Image Storage and Metadata Management Service

This service provides comprehensive image storage, organization, and metadata management
for generated images in the AI girlfriend assistant application.
"""

import os
import json
import asyncio
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import logging
import hashlib
from PIL import Image
import sqlite3

from models.database import get_db_manager

logger = logging.getLogger(__name__)

class ImageStorageManager:
    """
    Manages image file organization, metadata storage, and cleanup operations
    """
    
    def __init__(self, base_storage_path: str = "data/generated/images"):
        self.base_storage_path = Path(base_storage_path)
        self.base_storage_path.mkdir(parents=True, exist_ok=True)
        
        # Storage configuration
        self.max_images_per_agent = 1000  # Maximum images per agent
        self.cleanup_threshold_days = 30  # Days after which unused images are cleaned
        self.max_total_storage_gb = 10  # Maximum total storage in GB
        
        # Metadata cache for performance
        self.metadata_cache = {}
        self.cache_expiry = timedelta(minutes=30)
        
        logger.info(f"Image Storage Manager initialized with base path: {self.base_storage_path}")
    
    def get_agent_storage_path(self, agent_id: str) -> Path:
        """Get the storage directory path for a specific agent"""
        agent_path = self.base_storage_path / agent_id
        agent_path.mkdir(parents=True, exist_ok=True)
        return agent_path
    
    def get_organized_image_path(self, agent_id: str, image_id: str, 
                                created_at: datetime = None) -> Path:
        """
        Get organized file path for an image using date-based organization
        Structure: data/generated/images/{agent_id}/{year}/{month}/{image_id}.png
        """
        if created_at is None:
            created_at = datetime.now()
        
        agent_path = self.get_agent_storage_path(agent_id)
        year_path = agent_path / str(created_at.year)
        month_path = year_path / f"{created_at.month:02d}"
        
        # Create directory structure
        month_path.mkdir(parents=True, exist_ok=True)
        
        return month_path / f"{image_id}.png"
    
    async def save_image_with_metadata(self, agent_id: str, image_id: str, 
                                     image: Image.Image, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Save image with comprehensive metadata management
        """
        try:
            created_at = datetime.fromisoformat(metadata.get('created_at', datetime.now().isoformat()))
            
            # Get organized file path
            image_path = self.get_organized_image_path(agent_id, image_id, created_at)
            
            # Save image with optimization
            await self._save_image_optimized(image, image_path, metadata.get('quality', 95))
            
            # Calculate file size
            file_size = image_path.stat().st_size
            
            # Prepare comprehensive metadata
            enhanced_metadata = {
                **metadata,
                'file_path': str(image_path),
                'file_size': file_size,
                'storage_path': str(image_path.relative_to(self.base_storage_path)),
                'directory_structure': {
                    'agent_id': agent_id,
                    'year': created_at.year,
                    'month': created_at.month,
                    'day': created_at.day
                },
                'image_properties': await self._extract_image_properties(image),
                'storage_metadata': {
                    'compression_quality': metadata.get('quality', 95),
                    'format': 'PNG',
                    'color_mode': image.mode,
                    'has_transparency': image.mode in ('RGBA', 'LA') or 'transparency' in image.info
                }
            }
            
            # Store in database
            await self._store_image_metadata(image_id, agent_id, enhanced_metadata)
            
            # Update cache with complete metadata including database fields
            complete_metadata = {
                'image_id': image_id,
                'agent_id': agent_id,
                **enhanced_metadata
            }
            self._update_metadata_cache(image_id, complete_metadata)
            
            # Check storage limits and cleanup if needed
            await self._check_storage_limits(agent_id)
            
            logger.info(f"Successfully saved image {image_id} for agent {agent_id}")
            
            return {
                'success': True,
                'image_id': image_id,
                'file_path': str(image_path),
                'file_size': file_size,
                'metadata': enhanced_metadata
            }
            
        except Exception as e:
            logger.error(f"Failed to save image {image_id} for agent {agent_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'image_id': image_id
            }
    
    async def _save_image_optimized(self, image: Image.Image, path: Path, quality: int = 95):
        """Save image with optimization based on content and size"""
        try:
            # Optimize image based on content
            if image.mode == 'RGBA':
                # For images with transparency, use PNG
                image.save(path, format="PNG", optimize=True)
            else:
                # For opaque images, consider JPEG for better compression
                if quality < 95 and image.size[0] * image.size[1] > 1024 * 1024:  # Large images
                    # Save as JPEG for better compression
                    jpeg_path = path.with_suffix('.jpg')
                    rgb_image = image.convert('RGB')
                    rgb_image.save(jpeg_path, format="JPEG", quality=quality, optimize=True)
                    # Update path reference
                    if path.exists():
                        path.unlink()
                    path = jpeg_path
                else:
                    # Save as PNG
                    image.save(path, format="PNG", optimize=True, quality=quality)
                    
        except Exception as e:
            logger.error(f"Failed to save optimized image to {path}: {e}")
            # Fallback to basic save
            image.save(path, format="PNG")
    
    async def _extract_image_properties(self, image: Image.Image) -> Dict[str, Any]:
        """Extract comprehensive image properties for metadata"""
        try:
            return {
                'width': image.width,
                'height': image.height,
                'aspect_ratio': round(image.width / image.height, 3),
                'mode': image.mode,
                'format': image.format,
                'has_transparency': image.mode in ('RGBA', 'LA') or 'transparency' in image.info,
                'color_count': len(image.getcolors(maxcolors=256*256*256)) if image.mode in ('RGB', 'RGBA') else None,
                'file_info': dict(image.info) if image.info else {}
            }
        except Exception as e:
            logger.warning(f"Failed to extract image properties: {e}")
            return {
                'width': image.width,
                'height': image.height,
                'mode': image.mode
            }
    
    async def _store_image_metadata(self, image_id: str, agent_id: str, metadata: Dict[str, Any]):
        """Store comprehensive image metadata in database"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Prepare metadata for storage
            settings_json = json.dumps(metadata.get('settings', {}))
            metadata_json = json.dumps({
                'enhanced_prompt': metadata.get('enhanced_prompt', ''),
                'negative_prompt': metadata.get('negative_prompt', ''),
                'pipeline_used': metadata.get('pipeline_used', ''),
                'lora_adapters': metadata.get('lora_adapters', []),
                'generation_time': metadata.get('generation_time', 0),
                'character_seed': metadata.get('character_seed'),
                'image_properties': metadata.get('image_properties', {}),
                'storage_metadata': metadata.get('storage_metadata', {}),
                'directory_structure': metadata.get('directory_structure', {})
            })
            
            # Insert or update generated_content table
            conn.execute("""
                INSERT OR REPLACE INTO generated_content (
                    id, agent_id, type, file_path, prompt, settings, 
                    created_at, file_size, nsfw, favorite, tags, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                image_id,
                agent_id,
                'image',
                metadata['file_path'],
                metadata.get('prompt', ''),
                settings_json,
                metadata.get('created_at', datetime.now().isoformat()),
                metadata.get('file_size', 0),
                metadata.get('settings', {}).get('nsfw', False),
                False,  # favorite - default to False
                json.dumps(metadata.get('tags', [])),
                metadata_json
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to store image metadata for {image_id}: {e}")
            raise
    
    def _update_metadata_cache(self, image_id: str, metadata: Dict[str, Any]):
        """Update in-memory metadata cache"""
        self.metadata_cache[image_id] = {
            'metadata': metadata,
            'cached_at': datetime.now()
        }
    
    async def get_image_metadata(self, image_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve image metadata with caching"""
        # Check cache first
        if image_id in self.metadata_cache:
            cache_entry = self.metadata_cache[image_id]
            if datetime.now() - cache_entry['cached_at'] < self.cache_expiry:
                logger.debug(f"Returning cached metadata for {image_id}")
                return cache_entry['metadata']
        
        # Fetch from database
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            cursor = conn.execute("""
                SELECT * FROM generated_content WHERE id = ? AND type = 'image'
            """, (image_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                # Start with base metadata from database columns
                metadata = {
                    'image_id': row['id'],
                    'agent_id': row['agent_id'],
                    'file_path': row['file_path'],
                    'prompt': row['prompt'],
                    'settings': json.loads(row['settings']) if row['settings'] else {},
                    'created_at': row['created_at'],
                    'file_size': row['file_size'],
                    'nsfw': bool(row['nsfw']),
                    'favorite': bool(row['favorite']),
                    'tags': json.loads(row['tags']) if row['tags'] else []
                }
                
                # Add additional metadata fields from JSON column (without overwriting base fields)
                if row['metadata']:
                    additional_metadata = json.loads(row['metadata'])
                    for key, value in additional_metadata.items():
                        if key not in metadata:  # Don't overwrite base fields
                            metadata[key] = value
                
                # Update cache
                self._update_metadata_cache(image_id, metadata)
                return metadata
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to retrieve metadata for image {image_id}: {e}")
            return None
    
    async def list_agent_images(self, agent_id: str, limit: int = 50, 
                              offset: int = 0, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """List images for an agent with filtering and pagination"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Build query with filters
            where_clauses = ["agent_id = ?", "type = 'image'"]
            params = [agent_id]
            
            if filters:
                if filters.get('nsfw') is not None:
                    where_clauses.append("nsfw = ?")
                    params.append(filters['nsfw'])
                
                if filters.get('favorite') is not None:
                    where_clauses.append("favorite = ?")
                    params.append(filters['favorite'])
                
                if filters.get('date_from'):
                    where_clauses.append("created_at >= ?")
                    params.append(filters['date_from'])
                
                if filters.get('date_to'):
                    where_clauses.append("created_at <= ?")
                    params.append(filters['date_to'])
            
            where_clause = " AND ".join(where_clauses)
            
            # Get total count
            count_cursor = conn.execute(f"""
                SELECT COUNT(*) FROM generated_content WHERE {where_clause}
            """, params)
            total_count = count_cursor.fetchone()[0]
            
            # Get paginated results
            cursor = conn.execute(f"""
                SELECT * FROM generated_content 
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, params + [limit, offset])
            
            rows = cursor.fetchall()
            conn.close()
            
            # Process results
            images = []
            for row in rows:
                image_data = {
                    'image_id': row['id'],
                    'file_path': row['file_path'],
                    'prompt': row['prompt'],
                    'created_at': row['created_at'],
                    'file_size': row['file_size'],
                    'nsfw': bool(row['nsfw']),
                    'favorite': bool(row['favorite']),
                    'tags': json.loads(row['tags']) if row['tags'] else [],
                    'file_exists': Path(row['file_path']).exists() if row['file_path'] else False
                }
                
                # Add basic metadata
                if row['metadata']:
                    metadata = json.loads(row['metadata'])
                    image_data.update({
                        'generation_time': metadata.get('generation_time', 0),
                        'image_properties': metadata.get('image_properties', {}),
                        'pipeline_used': metadata.get('pipeline_used', '')
                    })
                
                images.append(image_data)
            
            return {
                'images': images,
                'total_count': total_count,
                'page_size': limit,
                'offset': offset,
                'has_more': offset + limit < total_count
            }
            
        except Exception as e:
            logger.error(f"Failed to list images for agent {agent_id}: {e}")
            return {
                'images': [],
                'total_count': 0,
                'error': str(e)
            }
    
    async def get_storage_statistics(self, agent_id: str = None) -> Dict[str, Any]:
        """Get storage statistics for an agent or globally"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            if agent_id:
                # Agent-specific statistics
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total_images,
                        SUM(file_size) as total_size,
                        AVG(file_size) as avg_size,
                        MIN(created_at) as oldest_image,
                        MAX(created_at) as newest_image,
                        SUM(CASE WHEN nsfw = 1 THEN 1 ELSE 0 END) as nsfw_count,
                        SUM(CASE WHEN favorite = 1 THEN 1 ELSE 0 END) as favorite_count
                    FROM generated_content 
                    WHERE agent_id = ? AND type = 'image'
                """, (agent_id,))
                
                stats = dict(cursor.fetchone())
                stats['agent_id'] = agent_id
                
                # Check file system consistency
                agent_path = self.get_agent_storage_path(agent_id)
                if agent_path.exists():
                    stats['directory_size'] = sum(
                        f.stat().st_size for f in agent_path.rglob('*') if f.is_file()
                    )
                    stats['directory_file_count'] = len(list(agent_path.rglob('*.png'))) + len(list(agent_path.rglob('*.jpg')))
                else:
                    stats['directory_size'] = 0
                    stats['directory_file_count'] = 0
                
            else:
                # Global statistics
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total_images,
                        SUM(file_size) as total_size,
                        AVG(file_size) as avg_size,
                        COUNT(DISTINCT agent_id) as agents_with_images,
                        MIN(created_at) as oldest_image,
                        MAX(created_at) as newest_image
                    FROM generated_content 
                    WHERE type = 'image'
                """)
                
                stats = dict(cursor.fetchone())
                
                # File system statistics
                if self.base_storage_path.exists():
                    stats['directory_size'] = sum(
                        f.stat().st_size for f in self.base_storage_path.rglob('*') if f.is_file()
                    )
                    stats['directory_file_count'] = (
                        len(list(self.base_storage_path.rglob('*.png'))) + 
                        len(list(self.base_storage_path.rglob('*.jpg')))
                    )
                else:
                    stats['directory_size'] = 0
                    stats['directory_file_count'] = 0
            
            conn.close()
            
            # Convert sizes to human readable
            stats['total_size_mb'] = (stats.get('total_size', 0) or 0) / (1024 * 1024)
            stats['directory_size_mb'] = (stats.get('directory_size', 0) or 0) / (1024 * 1024)
            stats['avg_size_kb'] = (stats.get('avg_size', 0) or 0) / 1024
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get storage statistics: {e}")
            return {'error': str(e)}
    
    async def _check_storage_limits(self, agent_id: str):
        """Check and enforce storage limits for an agent"""
        try:
            stats = await self.get_storage_statistics(agent_id)
            
            # Check image count limit
            if stats.get('total_images', 0) > self.max_images_per_agent:
                await self._cleanup_old_images(agent_id, keep_count=self.max_images_per_agent)
            
            # Check total storage limit
            total_size_gb = stats.get('directory_size_mb', 0) / 1024
            if total_size_gb > self.max_total_storage_gb:
                await self._cleanup_large_images(agent_id)
                
        except Exception as e:
            logger.error(f"Failed to check storage limits for agent {agent_id}: {e}")
    
    async def _cleanup_old_images(self, agent_id: str, keep_count: int = None):
        """Remove old images to maintain storage limits"""
        try:
            if keep_count is None:
                keep_count = self.max_images_per_agent
            
            db = get_db_manager()
            conn = db.get_connection()
            
            # Get images to delete (oldest first, excluding favorites)
            cursor = conn.execute("""
                SELECT id, file_path FROM generated_content 
                WHERE agent_id = ? AND type = 'image' AND favorite = 0
                ORDER BY created_at ASC
                LIMIT (
                    SELECT MAX(0, COUNT(*) - ?) 
                    FROM generated_content 
                    WHERE agent_id = ? AND type = 'image'
                )
            """, (agent_id, keep_count, agent_id))
            
            images_to_delete = cursor.fetchall()
            
            deleted_count = 0
            for image_id, file_path in images_to_delete:
                try:
                    # Delete file
                    if file_path and Path(file_path).exists():
                        Path(file_path).unlink()
                    
                    # Delete database record
                    conn.execute("DELETE FROM generated_content WHERE id = ?", (image_id,))
                    
                    # Remove from cache
                    if image_id in self.metadata_cache:
                        del self.metadata_cache[image_id]
                    
                    deleted_count += 1
                    
                except Exception as delete_error:
                    logger.warning(f"Failed to delete image {image_id}: {delete_error}")
            
            conn.commit()
            conn.close()
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old images for agent {agent_id}")
                
                # Clean up empty directories
                await self._cleanup_empty_directories(agent_id)
            
        except Exception as e:
            logger.error(f"Failed to cleanup old images for agent {agent_id}: {e}")
    
    async def _cleanup_large_images(self, agent_id: str):
        """Remove largest images to free up space"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Get largest images (excluding favorites)
            cursor = conn.execute("""
                SELECT id, file_path, file_size FROM generated_content 
                WHERE agent_id = ? AND type = 'image' AND favorite = 0
                ORDER BY file_size DESC
                LIMIT 10
            """, (agent_id,))
            
            large_images = cursor.fetchall()
            
            deleted_count = 0
            freed_space = 0
            
            for image_id, file_path, file_size in large_images:
                try:
                    # Delete file
                    if file_path and Path(file_path).exists():
                        Path(file_path).unlink()
                        freed_space += file_size
                    
                    # Delete database record
                    conn.execute("DELETE FROM generated_content WHERE id = ?", (image_id,))
                    
                    # Remove from cache
                    if image_id in self.metadata_cache:
                        del self.metadata_cache[image_id]
                    
                    deleted_count += 1
                    
                    # Stop if we've freed enough space (1GB)
                    if freed_space > 1024 * 1024 * 1024:
                        break
                        
                except Exception as delete_error:
                    logger.warning(f"Failed to delete large image {image_id}: {delete_error}")
            
            conn.commit()
            conn.close()
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} large images for agent {agent_id}, freed {freed_space / (1024*1024):.1f}MB")
                
                # Clean up empty directories
                await self._cleanup_empty_directories(agent_id)
            
        except Exception as e:
            logger.error(f"Failed to cleanup large images for agent {agent_id}: {e}")
    
    async def _cleanup_empty_directories(self, agent_id: str):
        """Remove empty directories in agent's storage path"""
        try:
            agent_path = self.get_agent_storage_path(agent_id)
            
            # Walk through directories bottom-up to remove empty ones
            for root, dirs, files in os.walk(agent_path, topdown=False):
                root_path = Path(root)
                
                # Skip the agent root directory
                if root_path == agent_path:
                    continue
                
                # Remove directory if empty
                try:
                    if not any(root_path.iterdir()):
                        root_path.rmdir()
                        logger.debug(f"Removed empty directory: {root_path}")
                except OSError:
                    # Directory not empty or other error
                    pass
                    
        except Exception as e:
            logger.warning(f"Failed to cleanup empty directories for agent {agent_id}: {e}")
    
    async def cleanup_unused_images(self, days_threshold: int = None) -> Dict[str, Any]:
        """
        Clean up images that haven't been accessed recently
        """
        if days_threshold is None:
            days_threshold = self.cleanup_threshold_days
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days_threshold)
            
            db = get_db_manager()
            conn = db.get_connection()
            
            # Find unused images (not favorites, older than threshold)
            cursor = conn.execute("""
                SELECT id, agent_id, file_path, file_size FROM generated_content 
                WHERE type = 'image' 
                AND favorite = 0 
                AND created_at < ?
                AND id NOT IN (
                    SELECT DISTINCT image_id FROM image_generation_queue 
                    WHERE image_id IS NOT NULL 
                    AND created_at > ?
                )
            """, (cutoff_date.isoformat(), cutoff_date.isoformat()))
            
            unused_images = cursor.fetchall()
            
            deleted_count = 0
            freed_space = 0
            agents_affected = set()
            
            for image_id, agent_id, file_path, file_size in unused_images:
                try:
                    # Delete file
                    if file_path and Path(file_path).exists():
                        Path(file_path).unlink()
                        freed_space += file_size or 0
                    
                    # Delete database record
                    conn.execute("DELETE FROM generated_content WHERE id = ?", (image_id,))
                    
                    # Remove from cache
                    if image_id in self.metadata_cache:
                        del self.metadata_cache[image_id]
                    
                    deleted_count += 1
                    agents_affected.add(agent_id)
                    
                except Exception as delete_error:
                    logger.warning(f"Failed to delete unused image {image_id}: {delete_error}")
            
            conn.commit()
            conn.close()
            
            # Clean up empty directories for affected agents
            for agent_id in agents_affected:
                await self._cleanup_empty_directories(agent_id)
            
            result = {
                'deleted_count': deleted_count,
                'freed_space_mb': freed_space / (1024 * 1024),
                'agents_affected': len(agents_affected),
                'threshold_days': days_threshold
            }
            
            logger.info(f"Cleanup completed: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to cleanup unused images: {e}")
            return {'error': str(e)}
    
    async def verify_storage_integrity(self, agent_id: str = None) -> Dict[str, Any]:
        """
        Verify integrity between database records and file system
        """
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Build query
            if agent_id:
                cursor = conn.execute("""
                    SELECT id, agent_id, file_path FROM generated_content 
                    WHERE agent_id = ? AND type = 'image'
                """, (agent_id,))
            else:
                cursor = conn.execute("""
                    SELECT id, agent_id, file_path FROM generated_content 
                    WHERE type = 'image'
                """)
            
            records = cursor.fetchall()
            conn.close()
            
            # Check integrity
            missing_files = []
            orphaned_records = []
            total_records = len(records)
            valid_records = 0
            
            for image_id, record_agent_id, file_path in records:
                if not file_path:
                    orphaned_records.append({
                        'image_id': image_id,
                        'agent_id': record_agent_id,
                        'issue': 'no_file_path'
                    })
                    continue
                
                file_path_obj = Path(file_path)
                if not file_path_obj.exists():
                    missing_files.append({
                        'image_id': image_id,
                        'agent_id': record_agent_id,
                        'file_path': file_path,
                        'issue': 'file_missing'
                    })
                else:
                    valid_records += 1
            
            # Find orphaned files (files without database records)
            orphaned_files = []
            if agent_id:
                search_paths = [self.get_agent_storage_path(agent_id)]
            else:
                search_paths = [self.base_storage_path]
            
            for search_path in search_paths:
                if search_path.exists():
                    for image_file in search_path.rglob('*.png'):
                        # Extract image_id from filename
                        image_id = image_file.stem
                        
                        # Check if record exists
                        db = get_db_manager()
                        conn = db.get_connection()
                        cursor = conn.execute("""
                            SELECT id FROM generated_content 
                            WHERE id = ? AND type = 'image'
                        """, (image_id,))
                        
                        if not cursor.fetchone():
                            orphaned_files.append({
                                'file_path': str(image_file),
                                'image_id': image_id,
                                'issue': 'no_database_record'
                            })
                        
                        conn.close()
            
            integrity_report = {
                'total_records': total_records,
                'valid_records': valid_records,
                'missing_files': missing_files,
                'orphaned_records': orphaned_records,
                'orphaned_files': orphaned_files,
                'integrity_score': valid_records / total_records if total_records > 0 else 1.0,
                'issues_found': len(missing_files) + len(orphaned_records) + len(orphaned_files)
            }
            
            return integrity_report
            
        except Exception as e:
            logger.error(f"Failed to verify storage integrity: {e}")
            return {'error': str(e)}
    
    async def repair_storage_integrity(self, agent_id: str = None, 
                                     remove_orphaned_files: bool = False,
                                     remove_orphaned_records: bool = True) -> Dict[str, Any]:
        """
        Repair storage integrity issues
        """
        try:
            # First, get integrity report
            integrity_report = await self.verify_storage_integrity(agent_id)
            
            if integrity_report.get('error'):
                return integrity_report
            
            repair_results = {
                'orphaned_records_removed': 0,
                'orphaned_files_removed': 0,
                'missing_file_records_removed': 0
            }
            
            db = get_db_manager()
            conn = db.get_connection()
            
            # Remove orphaned database records
            if remove_orphaned_records:
                for record in integrity_report['orphaned_records'] + integrity_report['missing_files']:
                    try:
                        conn.execute("DELETE FROM generated_content WHERE id = ?", (record['image_id'],))
                        
                        # Remove from cache
                        if record['image_id'] in self.metadata_cache:
                            del self.metadata_cache[record['image_id']]
                        
                        if record['issue'] == 'no_file_path':
                            repair_results['orphaned_records_removed'] += 1
                        else:
                            repair_results['missing_file_records_removed'] += 1
                            
                    except Exception as e:
                        logger.warning(f"Failed to remove orphaned record {record['image_id']}: {e}")
            
            # Remove orphaned files
            if remove_orphaned_files:
                for file_info in integrity_report['orphaned_files']:
                    try:
                        Path(file_info['file_path']).unlink()
                        repair_results['orphaned_files_removed'] += 1
                    except Exception as e:
                        logger.warning(f"Failed to remove orphaned file {file_info['file_path']}: {e}")
            
            conn.commit()
            conn.close()
            
            # Clean up empty directories
            if agent_id:
                await self._cleanup_empty_directories(agent_id)
            else:
                # Clean up for all agents that had issues
                affected_agents = set()
                for record in integrity_report['orphaned_records'] + integrity_report['missing_files']:
                    affected_agents.add(record['agent_id'])
                
                for affected_agent in affected_agents:
                    await self._cleanup_empty_directories(affected_agent)
            
            logger.info(f"Storage integrity repair completed: {repair_results}")
            return repair_results
            
        except Exception as e:
            logger.error(f"Failed to repair storage integrity: {e}")
            return {'error': str(e)}
    
    async def update_image_metadata(self, image_id: str, updates: Dict[str, Any]) -> bool:
        """Update image metadata"""
        try:
            db = get_db_manager()
            conn = db.get_connection()
            
            # Get current metadata
            cursor = conn.execute("""
                SELECT metadata, settings FROM generated_content 
                WHERE id = ? AND type = 'image'
            """, (image_id,))
            
            row = cursor.fetchone()
            if not row:
                return False
            
            # Update metadata
            current_metadata = json.loads(row['metadata']) if row['metadata'] else {}
            current_settings = json.loads(row['settings']) if row['settings'] else {}
            
            # Apply updates
            if 'metadata' in updates:
                current_metadata.update(updates['metadata'])
            
            if 'settings' in updates:
                current_settings.update(updates['settings'])
            
            # Handle direct field updates
            update_fields = {}
            if 'favorite' in updates:
                update_fields['favorite'] = updates['favorite']
            
            if 'tags' in updates:
                update_fields['tags'] = json.dumps(updates['tags'])
            
            # Build update query
            set_clauses = ['metadata = ?', 'settings = ?']
            params = [json.dumps(current_metadata), json.dumps(current_settings)]
            
            for field, value in update_fields.items():
                set_clauses.append(f"{field} = ?")
                params.append(value)
            
            params.append(image_id)
            
            conn.execute(f"""
                UPDATE generated_content 
                SET {', '.join(set_clauses)}
                WHERE id = ?
            """, params)
            
            conn.commit()
            conn.close()
            
            # Update cache
            if image_id in self.metadata_cache:
                del self.metadata_cache[image_id]
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update metadata for image {image_id}: {e}")
            return False
    
    async def delete_image(self, image_id: str) -> bool:
        """Delete an image and its metadata"""
        try:
            # Get image info first
            metadata = await self.get_image_metadata(image_id)
            if not metadata:
                return False
            
            # Delete file
            file_path = metadata.get('file_path')
            if file_path and Path(file_path).exists():
                Path(file_path).unlink()
            
            # Delete database record
            db = get_db_manager()
            conn = db.get_connection()
            
            conn.execute("DELETE FROM generated_content WHERE id = ?", (image_id,))
            conn.commit()
            conn.close()
            
            # Remove from cache
            if image_id in self.metadata_cache:
                del self.metadata_cache[image_id]
            
            # Clean up empty directories
            if metadata.get('agent_id'):
                await self._cleanup_empty_directories(metadata['agent_id'])
            
            logger.info(f"Successfully deleted image {image_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete image {image_id}: {e}")
            return False

# Global instance
_image_storage_manager = None

def get_image_storage_manager() -> ImageStorageManager:
    """Get the global image storage manager instance"""
    global _image_storage_manager
    if _image_storage_manager is None:
        _image_storage_manager = ImageStorageManager()
    return _image_storage_manager
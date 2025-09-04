#!/usr/bin/env python3
"""
Unified Artifact Store - Handles storage and retrieval of large data artifacts.
"""

import hashlib
import gzip
import json
from pathlib import Path
from typing import Dict, Any, Optional
from core.tools.logging.core.manager import get_logger


class UnifiedArtifactStore:
    """Unified artifact storage system for large data."""
    
    def __init__(self, storage_type: str = "file", base_path: str = "artifacts"):
        self.storage_type = storage_type
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True)
        self.logger = get_logger()
    
    def put_text(self, text: str, media_type: str = "text/plain", category: str = "general") -> str:
        """Store text and return artifact ID."""
        if not isinstance(text, str):
            raise ValueError("Text must be a string")
        
        # Generate artifact ID from content hash
        artifact_id = hashlib.sha256(text.encode()).hexdigest()[:16]
        
        # Create category subdirectory
        category_path = self.base_path / category
        category_path.mkdir(exist_ok=True)
        
        path = category_path / f"{artifact_id}.txt"
        
        # Only write if file doesn't exist (idempotent)
        if not path.exists():
            with gzip.open(path, "wt", encoding="utf-8") as f:
                f.write(text)
            
            # Store metadata
            metadata = {
                "artifact_id": artifact_id,
                "media_type": media_type,
                "category": category,
                "size_bytes": len(text.encode()),
                "compressed_size": path.stat().st_size,
                "created_at": str(Path().stat().st_mtime)
            }
            
            metadata_path = category_path / f"{artifact_id}.meta.json"
            with open(metadata_path, "w") as f:
                json.dump(metadata, f, indent=2)
            
            self.logger.emit("debug", message=f"Stored artifact {artifact_id} in category {category}", 
                           category="artifact_store", size_bytes=metadata["size_bytes"])
        
        return artifact_id
    
    def get_text(self, artifact_id: str) -> str:
        """Retrieve text by artifact ID."""
        # Search for artifact across all category subdirectories
        for category_dir in self.base_path.iterdir():
            if category_dir.is_dir():
                path = category_dir / f"{artifact_id}.txt"
                if path.exists():
                    try:
                        with gzip.open(path, "rt", encoding="utf-8") as f:
                            return f.read()
                    except Exception as e:
                        raise RuntimeError(f"Failed to read artifact {artifact_id}: {e}")
        
        raise FileNotFoundError(f"Artifact {artifact_id} not found in any category")
    
    def get_metadata(self, artifact_id: str) -> Optional[Dict[str, Any]]:
        """Get metadata for an artifact."""
        # Search for metadata across all category subdirectories
        for category_dir in self.base_path.iterdir():
            if category_dir.is_dir():
                metadata_path = category_dir / f"{artifact_id}.meta.json"
                if metadata_path.exists():
                    try:
                        with open(metadata_path, "r") as f:
                            return json.load(f)
                    except Exception as e:
                        self.logger.emit("warning", message=f"Failed to read metadata for {artifact_id}: {e}")
                        return None
        
        return None
    
    def exists(self, artifact_id: str) -> bool:
        """Check if artifact exists."""
        # Search for artifact across all category subdirectories
        for category_dir in self.base_path.iterdir():
            if category_dir.is_dir():
                path = category_dir / f"{artifact_id}.txt"
                if path.exists():
                    return True
        return False
    
    def delete(self, artifact_id: str) -> bool:
        """Delete an artifact and its metadata."""
        # Search for artifact across all category subdirectories
        for category_dir in self.base_path.iterdir():
            if category_dir.is_dir():
                text_path = category_dir / f"{artifact_id}.txt"
                meta_path = category_dir / f"{artifact_id}.meta.json"
                
                deleted = False
                if text_path.exists():
                    text_path.unlink()
                    deleted = True
                
                if meta_path.exists():
                    meta_path.unlink()
                
                if deleted:
                    return True
        
        return False
    
    def list_artifacts(self) -> Dict[str, Dict[str, Any]]:
        """List all artifacts with their metadata."""
        artifacts = {}
        
        # Search across all category subdirectories
        for category_dir in self.base_path.iterdir():
            if category_dir.is_dir():
                for meta_file in category_dir.glob("*.meta.json"):
                    artifact_id = meta_file.stem.replace(".meta", "")
                    metadata = self.get_metadata(artifact_id)
                    if metadata:
                        artifacts[artifact_id] = metadata
        
        return artifacts
    
    def cleanup_orphaned_metadata(self) -> int:
        """Remove metadata files for non-existent artifacts."""
        cleaned = 0
        
        # Search across all category subdirectories
        for category_dir in self.base_path.iterdir():
            if category_dir.is_dir():
                for meta_file in category_dir.glob("*.meta.json"):
                    artifact_id = meta_file.stem.replace(".meta", "")
                    if not self.exists(artifact_id):
                        meta_file.unlink()
                        cleaned += 1
        
        return cleaned

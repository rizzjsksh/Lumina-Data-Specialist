"""Supabase Storage service for file uploads, downloads, and management.

Replaces local file storage with Supabase Storage buckets.
"""

from __future__ import annotations

import os
from typing import Any, BinaryIO
from uuid import UUID, uuid4

from supabase import create_client, Client

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Default bucket name for organization files
DEFAULT_BUCKET = "lumina-files"

# Allowed file types
ALLOWED_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
    "application/json",
    "text/plain",
}

MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB


class StorageService:
    """Service for managing files in Supabase Storage."""
    
    def __init__(self):
        self._client: Client | None = None
        self._bucket_name = DEFAULT_BUCKET
    
    @property
    def client(self) -> Client:
        """Get or create Supabase client."""
        if self._client is None:
            settings = get_settings()
            self._client = create_client(
                settings.supabase_url,
                settings.supabase_service_role_key,
            )
        return self._client
    
    async def ensure_bucket_exists(self) -> bool:
        """Ensure the default bucket exists, create if needed."""
        try:
            # Try to get bucket info - will fail if doesn't exist
            buckets = self.client.storage.list_buckets()
            bucket_names = [b.name for b in buckets]
            
            if self._bucket_name not in bucket_names:
                # Create bucket
                self.client.storage.create_bucket(
                    self._bucket_name,
                    options={
                        "public": False,  # Private bucket for security
                        "file_size_limit": MAX_FILE_SIZE,
                        "allowed_mime_types": list(ALLOWED_CONTENT_TYPES),
                    },
                )
                logger.info("storage.bucket.created", bucket=self._bucket_name)
            return True
        except Exception as exc:
            logger.error("storage.bucket.ensure_failed", bucket=self._bucket_name, error=str(exc))
            return False
    
    def _get_storage_path(
        self,
        organization_id: UUID,
        user_id: UUID,
        filename: str,
    ) -> str:
        """Generate storage path: org_id/user_id/uuid_filename"""
        file_id = uuid4()
        # Sanitize filename
        safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
        return f"{organization_id}/{user_id}/{file_id}_{safe_filename}"
    
    async def upload_file(
        self,
        organization_id: UUID,
        user_id: UUID,
        file: BinaryIO,
        filename: str,
        content_type: str | None = None,
    ) -> dict[str, Any]:
        """Upload a file to Supabase Storage.
        
        Returns:
            dict with storage_key, content_type, size_bytes
        """
        # Validate file type
        if content_type and content_type not in ALLOWED_CONTENT_TYPES:
            logger.warning(
                "storage.upload.blocked_type",
                content_type=content_type,
                filename=filename,
            )
            # Allow but log warning
        
        # Generate storage path
        storage_key = self._get_storage_path(organization_id, user_id, filename)
        
        # Detect content type if not provided
        if not content_type:
            content_type = self._guess_content_type(filename)
        
        # Upload to Supabase Storage
        try:
            # Read file content
            file_content = file.read()
            file_size = len(file_content)
            
            if file_size > MAX_FILE_SIZE:
                raise ValueError(f"File size {file_size} exceeds maximum {MAX_FILE_SIZE}")
            
            # Upload
            response = self.client.storage.from_(self._bucket_name).upload(
                path=storage_key,
                file=file_content,
                file_options={
                    "content-type": content_type,
                    "upsert": False,
                },
            )
            
            if hasattr(response, "error") and response.error:
                raise Exception(response.error.message)
            
            logger.info(
                "storage.upload.success",
                bucket=self._bucket_name,
                storage_key=storage_key,
                size=file_size,
            )
            
            return {
                "storage_key": storage_key,
                "content_type": content_type,
                "size_bytes": file_size,
            }
            
        except Exception as exc:
            logger.error(
                "storage.upload.failed",
                bucket=self._bucket_name,
                storage_key=storage_key,
                error=str(exc),
            )
            raise
    
    async def download_file(
        self,
        organization_id: UUID,
        storage_key: str,
    ) -> bytes:
        """Download a file from Supabase Storage."""
        try:
            # Verify the storage key belongs to the organization
            if not storage_key.startswith(f"{organization_id}/"):
                raise ValueError("Storage key does not belong to organization")
            
            response = self.client.storage.from_(self._bucket_name).download(storage_key)
            
            if isinstance(response, bytes):
                return response
            
            # Handle response object
            if hasattr(response, "read"):
                return response.read()
            
            return response
            
        except Exception as exc:
            logger.error(
                "storage.download.failed",
                bucket=self._bucket_name,
                storage_key=storage_key,
                error=str(exc),
            )
            raise
    
    async def delete_file(
        self,
        organization_id: UUID,
        storage_key: str,
    ) -> bool:
        """Delete a file from Supabase Storage."""
        try:
            # Verify the storage key belongs to the organization
            if not storage_key.startswith(f"{organization_id}/"):
                raise ValueError("Storage key does not belong to organization")
            
            response = self.client.storage.from_(self._bucket_name).remove([storage_key])
            
            if hasattr(response, "error") and response.error:
                logger.warning(
                    "storage.delete.warning",
                    bucket=self._bucket_name,
                    storage_key=storage_key,
                    error=response.error.message,
                )
            
            logger.info(
                "storage.delete.success",
                bucket=self._bucket_name,
                storage_key=storage_key,
            )
            return True
            
        except Exception as exc:
            logger.error(
                "storage.delete.failed",
                bucket=self._bucket_name,
                storage_key=storage_key,
                error=str(exc),
            )
            return False
    
    async def get_file_url(
        self,
        organization_id: UUID,
        storage_key: str,
        expires_in: int = 3600,
    ) -> str:
        """Get a signed URL for temporary file access."""
        try:
            # Verify the storage key belongs to the organization
            if not storage_key.startswith(f"{organization_id}/"):
                raise ValueError("Storage key does not belong to organization")
            
            response = self.client.storage.from_(self._bucket_name).create_signed_url(
                storage_key,
                expires_in,
            )
            
            if hasattr(response, "error") and response.error:
                raise Exception(response.error.message)
            
            return response.get("signedURL", "")
            
        except Exception as exc:
            logger.error(
                "storage.signed_url.failed",
                bucket=self._bucket_name,
                storage_key=storage_key,
                error=str(exc),
            )
            raise
    
    async def list_files(
        self,
        organization_id: UUID,
        user_id: UUID | None = None,
    ) -> list[dict[str, Any]]:
        """List files in organization's storage path."""
        try:
            prefix = f"{organization_id}/"
            if user_id:
                prefix += f"{user_id}/"
            
            response = self.client.storage.from_(self._bucket_name).list(
                prefix,
                options={"limit": 1000},
            )
            
            if hasattr(response, "error") and response.error:
                raise Exception(response.error.message)
            
            files = []
            for item in response:
                if item.get("metadata"):
                    files.append({
                        "name": item["name"],
                        "size": item.get("metadata", {}).get("size", 0),
                        "content_type": item.get("metadata", {}).get("mimetype", ""),
                        "created_at": item.get("created_at"),
                        "updated_at": item.get("updated_at"),
                    })
            
            return files
            
        except Exception as exc:
            logger.error(
                "storage.list.failed",
                bucket=self._bucket_name,
                prefix=prefix,
                error=str(exc),
            )
            return []
    
    def _guess_content_type(self, filename: str) -> str:
        """Guess content type from filename extension."""
        ext = os.path.splitext(filename)[1].lower()
        mime_map = {
            ".csv": "text/csv",
            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ".xls": "application/vnd.ms-excel",
            ".pdf": "application/pdf",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".json": "application/json",
            ".txt": "text/plain",
        }
        return mime_map.get(ext, "application/octet-stream")


# Singleton instance
_storage_service: StorageService | None = None


def get_storage_service() -> StorageService:
    """Get the storage service singleton."""
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service
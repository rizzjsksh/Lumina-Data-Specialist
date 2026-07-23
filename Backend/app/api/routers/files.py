"""Files router — upload, list, download, delete using Supabase Storage."""

from uuid import UUID

from fastapi import APIRouter, UploadFile, status, HTTPException, Response
from fastapi.responses import StreamingResponse

from app.api.dependencies import DBSession
from app.auth.dependencies import PrincipalDep
from app.core.responses import Envelope
from app.schemas.schemas import FileOut, Page
from app.services.storage import get_storage_service
from app.models.models import File
from sqlalchemy import select

router = APIRouter(prefix="/files", tags=["files"])


@router.get(
    "",
    response_model=Envelope[Page[FileOut]],
    summary="List uploaded files",
)
async def list_files(session: DBSession, principal: PrincipalDep) -> Envelope[Page[FileOut]]:
    """List files for the current organization."""
    result = await session.execute(
        select(File).where(File.organization_id == principal.organization_id)
    )
    files = result.scalars().all()
    
    file_outs = [
        FileOut(
            id=f.id,
            organization_id=f.organization_id,
            filename=f.filename,
            content_type=f.content_type,
            size_bytes=f.size_bytes,
            created_at=f.created_at,
        )
        for f in files
    ]
    
    return Envelope(
        data=Page(items=file_outs, total=len(file_outs)),
        message="Files retrieved successfully",
    )


@router.post(
    "",
    response_model=Envelope[FileOut],
    status_code=status.HTTP_201_CREATED,
    summary="Upload a file",
)
async def upload_file(
    file: UploadFile, session: DBSession, principal: PrincipalDep
) -> Envelope[FileOut]:
    """Upload file to Supabase Storage and persist metadata."""
    storage_service = get_storage_service()
    
    # Ensure bucket exists
    await storage_service.ensure_bucket_exists()
    
    # Upload to Supabase Storage
    upload_result = await storage_service.upload_file(
        organization_id=principal.organization_id,
        user_id=principal.user_id,
        file=file.file,
        filename=file.filename or "unknown",
        content_type=file.content_type,
    )
    
    # Persist metadata to database
    db_file = File(
        organization_id=principal.organization_id,
        user_id=principal.user_id,
        filename=file.filename or "unknown",
        storage_key=upload_result["storage_key"],
        content_type=upload_result["content_type"],
        size_bytes=upload_result["size_bytes"],
        status="uploaded",
    )
    session.add(db_file)
    await session.commit()
    await session.refresh(db_file)
    
    return Envelope(
        data=FileOut(
            id=db_file.id,
            organization_id=db_file.organization_id,
            filename=db_file.filename,
            content_type=db_file.content_type,
            size_bytes=db_file.size_bytes,
            created_at=db_file.created_at,
        ),
        message="File uploaded successfully",
    )


@router.get(
    "/{file_id}",
    response_model=Envelope[FileOut],
    summary="Fetch file metadata",
)
async def get_file(
    file_id: UUID, session: DBSession, principal: PrincipalDep
) -> Envelope[FileOut]:
    """Get file metadata by ID."""
    result = await session.execute(
        select(File).where(
            File.id == file_id,
            File.organization_id == principal.organization_id,
        )
    )
    db_file = result.scalar_one_or_none()
    
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return Envelope(
        data=FileOut(
            id=db_file.id,
            organization_id=db_file.organization_id,
            filename=db_file.filename,
            content_type=db_file.content_type,
            size_bytes=db_file.size_bytes,
            created_at=db_file.created_at,
        ),
        message="File retrieved successfully",
    )


@router.get(
    "/{file_id}/download",
    summary="Download a file",
)
async def download_file(
    file_id: UUID, session: DBSession, principal: PrincipalDep
):
    """Download file from Supabase Storage."""
    result = await session.execute(
        select(File).where(
            File.id == file_id,
            File.organization_id == principal.organization_id,
        )
    )
    db_file = result.scalar_one_or_none()
    
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    
    storage_service = get_storage_service()
    file_content = await storage_service.download_file(
        organization_id=principal.organization_id,
        storage_key=db_file.storage_key,
    )
    
    return StreamingResponse(
        iter([file_content]),
        media_type=db_file.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{db_file.filename}"',
            "Content-Length": str(db_file.size_bytes),
        },
    )


@router.delete(
    "/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Delete a file",
)
async def delete_file(
    file_id: UUID, session: DBSession, principal: PrincipalDep
) -> Response:
    """Delete file from Supabase Storage and database."""
    result = await session.execute(
        select(File).where(
            File.id == file_id,
            File.organization_id == principal.organization_id,
        )
    )
    db_file = result.scalar_one_or_none()
    
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    
    storage_service = get_storage_service()
    await storage_service.delete_file(
        organization_id=principal.organization_id,
        storage_key=db_file.storage_key,
    )
    
    await session.delete(db_file)
    await session.commit()
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)

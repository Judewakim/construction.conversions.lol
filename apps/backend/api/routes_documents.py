from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict
from models.dto import DocumentResponse, DocumentUpdateRequest
from api.deps_auth import get_current_user
from services.documents import get_document, update_document

router = APIRouter()


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document_by_id(
    document_id: str,
    current_user: Dict[str, str] = Depends(get_current_user)
):
    document = get_document(document_id, current_user["user_id"])
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return DocumentResponse(**document)


@router.patch("/{document_id}", response_model=DocumentResponse)
async def update_document_by_id(
    document_id: str,
    request: DocumentUpdateRequest,
    current_user: Dict[str, str] = Depends(get_current_user)
):
    # Get current document
    document = get_document(document_id, current_user["user_id"])
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Prepare update fields
    update_fields = {}
    if request.vendor is not None:
        update_fields["vendor"] = request.vendor
    if request.date is not None:
        update_fields["date"] = request.date
    if request.total is not None:
        update_fields["total"] = request.total
    if request.lineItems is not None:
        update_fields["line_items"] = request.lineItems
    
    # Set status based on updates
    if update_fields:
        update_fields["status"] = request.status or "user_editing"
    
    # Update document
    success = update_document(document_id, current_user["user_id"], **update_fields)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update document"
        )
    
    # Return updated document
    updated_document = get_document(document_id, current_user["user_id"])
    return DocumentResponse(**updated_document)


@router.post("/{document_id}/approve")
async def approve_document(
    document_id: str,
    current_user: Dict[str, str] = Depends(get_current_user)
):
    # Verify document exists
    document = get_document(document_id, current_user["user_id"])
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Update status to approved (stub for QuickBooks integration)
    success = update_document(document_id, current_user["user_id"], status="approved")
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to approve document"
        )
    
    return {"message": "Document approved successfully"}
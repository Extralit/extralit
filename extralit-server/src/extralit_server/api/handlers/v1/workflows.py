import asyncio
import logging
import time
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Security, status
from rq.group import Group
from sqlalchemy import select
from sqlalchemy.exc import MultipleResultsFound
from sqlalchemy.ext.asyncio import AsyncSession

from extralit_server.api.policies.v1 import JobPolicy, authorize
from extralit_server.api.schemas.v1.workflows import (
    RestartWorkflowRequest,
    StartWorkflowRequest,
    StartWorkflowResponse,
    WorkflowStatusResponse,
)
from extralit_server.contexts import accounts
from extralit_server.contexts.workflows import (
    get_workflow_status,
    get_workflow_statuses_by_reference,
    restart_failed_jobs_in_workflow,
    stop_workflow_jobs,
)
from extralit_server.contexts.workflows import list_workflows as list_workflow_statuses
from extralit_server.database import get_async_db
from extralit_server.errors import ForbiddenOperationError
from extralit_server.errors.future import NotFoundError
from extralit_server.jobs.queues import REDIS_CONNECTION
from extralit_server.models import User
from extralit_server.models.database import Document, DocumentWorkflow, Workspace
from extralit_server.security import auth
from extralit_server.workflows.documents import create_document_workflow

_LOGGER = logging.getLogger(__name__)

router = APIRouter(tags=["workflows"])


@router.post(
    "/workflows/start",
)
async def start_workflow(
    *,
    request: StartWorkflowRequest,
    db: Annotated[AsyncSession, Depends(get_async_db)],
    current_user: Annotated[User, Security(auth.get_current_user)],
) -> StartWorkflowResponse:
    """Start PDF processing workflow for a document."""
    try:
        document = await Document.get_or_raise(db, request.document_id)
        await authorize(current_user, JobPolicy.manage(document.workspace_id))

        workspace_result = await db.execute(select(Workspace).where(Workspace.name == request.workspace_name))
        workspace = workspace_result.scalar_one_or_none()
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workspace `{request.workspace_name}` not found",
            )
        if workspace.id != document.workspace_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Document `{request.document_id}` is not in workspace `{request.workspace_name}`",
            )

        existing_workflow = await DocumentWorkflow.get_by_document_id(db, request.document_id)
        if existing_workflow and not request.force:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Workflow already exists for document {request.document_id}. Use force=true to restart.",
            )

        if existing_workflow:
            # The previous run writes to the same S3 keys and Lance rows as the new one.
            stop_workflow_jobs(existing_workflow.group_id)

        await create_document_workflow(
            document_id=request.document_id,
            s3_url=document.url,
            reference=document.reference,
            workspace_name=request.workspace_name,
            workspace_id=workspace.id,
            layout_parser=request.layout_parser,
        )

        # Get the created workflow
        workflow = await DocumentWorkflow.get_by_document_id(db, request.document_id)
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create workflow record",
            )

        if request.wait:
            start_time = time.time()
            group = None
            while request.timeout is None or time.time() - start_time < request.timeout:
                try:
                    group = Group.fetch(name=workflow.group_id, connection=REDIS_CONNECTION)
                    jobs = group.get_jobs()
                    if not jobs:
                        break
                    all_done = all(job.is_finished or job.is_failed for job in jobs)
                    if all_done:
                        break
                except Exception:
                    break
                await asyncio.sleep(5)
            workflow = await DocumentWorkflow.get_by_document_id(db, request.document_id)

        return StartWorkflowResponse(
            workflow_id=str(workflow.id),
            document_id=str(request.document_id),
            group_id=workflow.group_id,
            status=workflow.status,
            reference=document.reference,
            restarted_jobs=None,
        )

    except (HTTPException, ForbiddenOperationError, NotFoundError):
        raise
    except MultipleResultsFound as e:
        _LOGGER.error(f"Multiple documents found with ID {request.document_id} %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Multiple documents found with ID {request.document_id}",
        )
    except Exception as e:
        _LOGGER.error(f"Error starting workflow for document \n{type(e)}{e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start workflow: {e!s}",
        )


@router.get("/workflows/status", response_model=list[WorkflowStatusResponse])
async def get_workflow_status_endpoint(
    *,
    db: Annotated[AsyncSession, Depends(get_async_db)],
    current_user: Annotated[User, Security(auth.get_current_user)],
    document_id: Optional[UUID] = Query(None, description="Filter by document ID"),
    reference: Optional[str] = Query(None, description="Filter by document reference"),
    workspace_name: Optional[str] = Query(None, description="Filter by workspace name"),
) -> list[WorkflowStatusResponse] | None:
    """Get workflow status for documents."""
    await authorize(current_user, JobPolicy.get)

    try:
        if not document_id and not reference:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Must specify either document_id or reference",
            )

        if document_id:
            document = await db.get(Document, document_id)
            if document is not None:
                await authorize(current_user, JobPolicy.manage(document.workspace_id))

            # Get status for specific document
            workflow_status = await get_workflow_status(db, document_id)

            # Get workspace name if needed
            if workspace_name and workflow_status.get("workspace_id"):
                workspace = await db.get(Workspace, workflow_status["workspace_id"])
                if workspace and workspace.name != workspace_name:
                    return []  # Filter out if workspace doesn't match
                workflow_status["workspace_name"] = workspace.name if workspace else None

            return [_convert_to_workflow_status_response(workflow_status)]

        elif reference:
            # Get status for all documents with reference
            workspaces = await accounts.list_workspaces_for_user(db, current_user)
            workflow_statuses = await get_workflow_statuses_by_reference(
                db, reference, [workspace.id for workspace in workspaces]
            )

            results = []
            for workflow_status in workflow_statuses:
                # Get workspace name if needed
                if workspace_name and workflow_status.get("workspace_id"):
                    workspace = await db.get(Workspace, workflow_status["workspace_id"])
                    if workspace and workspace.name != workspace_name:
                        continue  # Skip if workspace doesn't match
                    workflow_status["workspace_name"] = workspace.name if workspace else None
                elif workflow_status.get("workspace_id"):
                    workspace = await db.get(Workspace, workflow_status["workspace_id"])
                    workflow_status["workspace_name"] = workspace.name if workspace else None

                results.append(_convert_to_workflow_status_response(workflow_status))

            return results

    except (HTTPException, ForbiddenOperationError, NotFoundError):
        raise
    except Exception as e:
        _LOGGER.error(f"Error getting workflow status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get workflow status: {e!s}",
        )


@router.post("/workflows/restart")
async def restart_workflow(
    *,
    db: Annotated[AsyncSession, Depends(get_async_db)],
    current_user: Annotated[User, Security(auth.get_current_user)],
    request: RestartWorkflowRequest,
) -> StartWorkflowResponse:
    """Restart failed workflow jobs using RQ Groups."""
    try:
        document = await Document.get_or_raise(db, request.document_id)
        await authorize(current_user, JobPolicy.manage(document.workspace_id))

        # Get workflow
        workflow = await DocumentWorkflow.get_by_document_id(db, request.document_id)
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow not found for document {request.document_id}",
            )

        # Check if workflow is resumable
        from extralit_server.contexts.workflows import is_workflow_resumable

        if not is_workflow_resumable(workflow.group_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Workflow is not in a resumable state (no failed jobs found)",
            )

        # Restart failed jobs
        restart_result = await restart_failed_jobs_in_workflow(db, workflow)

        if not restart_result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to restart workflow: {restart_result.get('error', 'Unknown error')}",
            )

        return StartWorkflowResponse(
            workflow_id=str(workflow.id),
            document_id=str(request.document_id),
            group_id=workflow.group_id,
            status="running",
            reference=workflow.reference,
            restarted_jobs=restart_result["restarted_jobs"],
        )

    except (HTTPException, ForbiddenOperationError, NotFoundError):
        raise
    except Exception as e:
        _LOGGER.error(f"Error restarting workflow for document {request.document_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to restart workflow: {e!s}",
        )


@router.get(
    "/workflows/",
)
async def list_workflows(
    *,
    db: Annotated[AsyncSession, Depends(get_async_db)],
    current_user: Annotated[User, Security(auth.get_current_user)],
    workspace_name: Optional[str] = Query(None, description="Filter by workspace name"),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, description="Maximum number of workflows to return"),
) -> list[WorkflowStatusResponse]:
    """List workflows with optional filtering."""
    await authorize(current_user, JobPolicy.get)

    if workspace_name:
        workspace = await Workspace.get_by(db, name=workspace_name)
        if not workspace:
            return []  # No workflows if workspace doesn't exist
        await authorize(current_user, JobPolicy.manage(workspace.id))
        workspaces = [workspace]
    else:
        workspaces = await accounts.list_workspaces_for_user(db, current_user)

    workspace_names = {workspace.id: workspace.name for workspace in workspaces}
    try:
        workflow_statuses = await list_workflow_statuses(
            db, workspace_ids=list(workspace_names), status_filter=status_filter, limit=limit
        )
    except Exception as e:
        _LOGGER.error(f"Error listing workflows: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list workflows: {e!s}",
        )

    return [
        _convert_to_workflow_status_response(
            {**workflow_status, "workspace_name": workspace_names[workflow_status["workspace_id"]]}
        )
        for workflow_status in workflow_statuses
    ]


def _convert_to_workflow_status_response(workflow_status: dict) -> WorkflowStatusResponse:
    """Convert workflow status dictionary to response schema."""
    return WorkflowStatusResponse(
        workflow_id=str(workflow_status.get("workflow_id", "")),
        document_id=str(workflow_status.get("document_id", "")),
        group_id=workflow_status.get("group_id", ""),
        status=workflow_status.get("status", "unknown"),
        progress=workflow_status.get("progress", 0.0),
        reference=workflow_status.get("reference"),
        workspace_name=workflow_status.get("workspace_name") if "workspace_name" in workflow_status else None,
        workspace_id=str(workflow_status.get("workspace_id", "")),
        workflow_type=workflow_status.get("workflow_type", "unknown"),
        total_jobs=workflow_status.get("total_jobs", 0),
        completed_jobs=workflow_status.get("completed_jobs", 0),
        failed_jobs=workflow_status.get("failed_jobs", 0),
        running_jobs=workflow_status.get("running_jobs", 0),
        created_at=workflow_status.get("created_at"),
        updated_at=workflow_status.get("updated_at"),
        error=workflow_status.get("error"),
        jobs=workflow_status.get("jobs") if "jobs" in workflow_status else None,
    )

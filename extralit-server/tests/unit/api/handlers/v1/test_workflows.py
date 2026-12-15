from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from extralit_server.constants import API_KEY_HEADER_NAME
from extralit_server.models import DocumentWorkflow, User, Workspace
from tests.factories import (
    AdminFactory,
    AnnotatorFactory,
    DocumentFactory,
    DocumentWorkflowFactory,
    WorkspaceFactory,
    WorkspaceUserFactory,
)

HANDLERS = "extralit_server.api.handlers.v1.workflows"


async def _member(workspace: Workspace, factory=AdminFactory) -> User:
    user = await factory.create()
    await WorkspaceUserFactory.create(workspace_id=workspace.id, user_id=user.id)
    return user


async def _workflow(workspace: Workspace, reference: str = "shared-ref") -> DocumentWorkflow:
    document = await DocumentFactory.create(workspace=workspace, reference=reference)
    return await DocumentWorkflowFactory.create(document=document)


def _auth(user: User) -> dict[str, str]:
    return {API_KEY_HEADER_NAME: user.api_key}


@pytest.mark.asyncio
class TestWorkflowWorkspaceAccess:
    """Workflow routes check the document's workspace membership, not only the user's role."""

    async def _start(self, async_client: AsyncClient, user: User, document_id, workspace_name: str, **mock_kwargs):
        with patch(f"{HANDLERS}.create_document_workflow", new_callable=AsyncMock, **mock_kwargs) as create_workflow:
            response = await async_client.post(
                "/api/v1/workflows/start",
                json={"document_id": str(document_id), "workspace_name": workspace_name, "wait": False},
                headers=_auth(user),
            )
        return response, create_workflow

    async def test_start_workflow_outside_the_workspace_is_denied(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        document = await DocumentFactory.create(workspace=other_workspace)
        admin = await _member(own_workspace)

        response, create_workflow = await self._start(async_client, admin, document.id, own_workspace.name)

        assert response.status_code == 403
        create_workflow.assert_not_awaited()

    async def test_start_workflow_as_annotator_is_denied(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        document = await DocumentFactory.create(workspace=workspace)
        annotator = await _member(workspace, AnnotatorFactory)

        response, create_workflow = await self._start(async_client, annotator, document.id, workspace.name)

        assert response.status_code == 403
        create_workflow.assert_not_awaited()

    async def test_start_workflow_rejects_a_workspace_the_document_is_not_in(self, async_client: AsyncClient):
        document_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        document = await DocumentFactory.create(workspace=document_workspace)
        admin = await _member(document_workspace)
        await WorkspaceUserFactory.create(workspace_id=other_workspace.id, user_id=admin.id)

        response, create_workflow = await self._start(async_client, admin, document.id, other_workspace.name)

        assert response.status_code == 422
        create_workflow.assert_not_awaited()

    async def test_start_workflow_inside_the_workspace_is_allowed(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        document = await DocumentFactory.create(workspace=workspace)
        admin = await _member(workspace)

        async def create_workflow_row(**_kwargs):
            await DocumentWorkflowFactory.create(document=document)

        response, create_workflow = await self._start(
            async_client, admin, document.id, workspace.name, side_effect=create_workflow_row
        )

        assert response.status_code == 200
        assert create_workflow.await_args.kwargs["workspace_id"] == workspace.id

    async def test_restart_workflow_outside_the_workspace_is_denied(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        workflow = await _workflow(other_workspace)
        admin = await _member(own_workspace)

        with patch(f"{HANDLERS}.restart_failed_jobs_in_workflow", new_callable=AsyncMock) as restart:
            response = await async_client.post(
                "/api/v1/workflows/restart", json={"document_id": str(workflow.document_id)}, headers=_auth(admin)
            )

        assert response.status_code == 403
        restart.assert_not_awaited()

    async def test_workflow_status_by_document_outside_the_workspace_is_denied(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        workflow = await _workflow(other_workspace)
        admin = await _member(own_workspace)

        response = await async_client.get(
            "/api/v1/workflows/status", params={"document_id": str(workflow.document_id)}, headers=_auth(admin)
        )

        assert response.status_code == 403

    async def test_workflow_status_by_reference_only_returns_own_workspaces(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        own = await _workflow(own_workspace)
        await _workflow(other_workspace)
        admin = await _member(own_workspace)

        response = await async_client.get(
            "/api/v1/workflows/status", params={"reference": "shared-ref"}, headers=_auth(admin)
        )

        assert response.status_code == 200
        assert [item["workflow_id"] for item in response.json()] == [str(own.id)]

    async def test_list_workflows_only_returns_own_workspaces(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        own = await _workflow(own_workspace)
        await _workflow(other_workspace)
        admin = await _member(own_workspace)

        response = await async_client.get("/api/v1/workflows/", headers=_auth(admin))

        assert response.status_code == 200
        assert [(item["workflow_id"], item["workspace_name"]) for item in response.json()] == [
            (str(own.id), own_workspace.name)
        ]

    async def test_list_workflows_for_another_workspace_is_denied(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        await _workflow(other_workspace)
        admin = await _member(own_workspace)

        response = await async_client.get(
            "/api/v1/workflows/", params={"workspace_name": other_workspace.name}, headers=_auth(admin)
        )

        assert response.status_code == 403

    async def test_list_workflows_query_error_returns_500(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        admin = await _member(workspace)

        with patch(f"{HANDLERS}.list_workflow_statuses", new_callable=AsyncMock, side_effect=RuntimeError("down")):
            response = await async_client.get("/api/v1/workflows/", headers=_auth(admin))

        assert response.status_code == 500
        assert response.json() == {"detail": "Failed to list workflows: down"}

    async def test_list_workflows_as_owner_returns_every_workspace(
        self, async_client: AsyncClient, owner_auth_header: dict
    ):
        workflows = [await _workflow(workspace) for workspace in await WorkspaceFactory.create_batch(2)]

        response = await async_client.get("/api/v1/workflows/", headers=owner_auth_header)

        assert response.status_code == 200
        assert {item["workflow_id"] for item in response.json()} == {str(workflow.id) for workflow in workflows}


@pytest.mark.asyncio
class TestJobWorkspaceAccess:
    """Job routes scope document, reference and group lookups to the caller's workspaces."""

    async def test_jobs_by_document_outside_the_workspace_is_denied(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        workflow = await _workflow(other_workspace)
        admin = await _member(own_workspace)

        response = await async_client.get(
            "/api/v1/jobs/", params={"document_id": str(workflow.document_id)}, headers=_auth(admin)
        )

        assert response.status_code == 403

    async def test_jobs_by_reference_only_returns_own_workspaces(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        own = await _workflow(own_workspace)
        await _workflow(other_workspace)
        admin = await _member(own_workspace)

        async def finished_job(_db, document_id):
            return [{"id": f"job-{document_id}", "status": "finished", "document_id": document_id}]

        with patch("extralit_server.contexts.workflows.get_jobs_for_document", side_effect=finished_job):
            response = await async_client.get("/api/v1/jobs/", params={"reference": "shared-ref"}, headers=_auth(admin))

        assert response.status_code == 200
        assert [item["document_id"] for item in response.json()] == [str(own.document_id)]

    async def test_jobs_by_group_outside_the_workspace_is_denied(self, async_client: AsyncClient):
        own_workspace, other_workspace = await WorkspaceFactory.create_batch(2)
        workflow = await _workflow(other_workspace)
        admin = await _member(own_workspace)

        response = await async_client.get("/api/v1/jobs/", params={"group_id": workflow.group_id}, headers=_auth(admin))

        assert response.status_code == 403

    async def test_jobs_by_group_inside_the_workspace_is_looked_up(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        workflow = await _workflow(workspace)
        admin = await _member(workspace)

        response = await async_client.get("/api/v1/jobs/", params={"group_id": workflow.group_id}, headers=_auth(admin))

        # The workflow row is found; its RQ group was never enqueued, so it reads as expired.
        assert response.status_code == 404
        assert "expired" in response.json()["detail"]

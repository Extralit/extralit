from unittest.mock import patch
from uuid import uuid4

import pytest
from httpx import AsyncClient
from redis.exceptions import ConnectionError as RedisConnectionError

from tests.factories import DocumentFactory, DocumentWorkflowFactory, WorkspaceFactory


@pytest.mark.asyncio
class TestJobsAPI:
    """Test jobs API endpoints with RQ Groups integration."""

    async def test_get_jobs_requires_filter(self, async_client: AsyncClient, owner_auth_header: dict):
        """Test that GET /jobs/ requires at least one filter parameter."""
        response = await async_client.get("/api/v1/jobs/", headers=owner_auth_header)

        assert response.status_code == 400
        assert "Must provide at least one filter" in response.json()["detail"]

    async def test_get_jobs_by_document_id_not_found(self, async_client: AsyncClient, owner_auth_header: dict):
        """Test GET /jobs/ with non-existent document_id returns empty list."""
        non_existent_id = uuid4()
        response = await async_client.get(f"/api/v1/jobs/?document_id={non_existent_id}", headers=owner_auth_header)

        assert response.status_code == 200
        assert response.json() == []

    async def test_get_jobs_by_document_id_with_expired_group(self, async_client: AsyncClient, owner_auth_header: dict):
        """Test GET /jobs/ reports an expired placeholder when the document's RQ group is gone."""
        document = await DocumentFactory.create(workspace=await WorkspaceFactory.create())
        await DocumentWorkflowFactory.create(document=document)  # its group is never enqueued

        response = await async_client.get(f"/api/v1/jobs/?document_id={document.id}", headers=owner_auth_header)

        assert response.status_code == 200
        [job] = response.json()
        assert (job["id"], job["status"], job["document_id"]) == ("group_expired", "expired", str(document.id))

    @pytest.mark.parametrize("failing_call", ["fetch", "get_jobs"])
    async def test_get_jobs_by_document_id_returns_500_when_redis_is_down(
        self, async_client: AsyncClient, owner_auth_header: dict, failing_call: str
    ):
        document = await DocumentFactory.create(workspace=await WorkspaceFactory.create())
        await DocumentWorkflowFactory.create(document=document)

        with patch("extralit_server.contexts.workflows.Group.fetch") as fetch:
            target = fetch if failing_call == "fetch" else fetch.return_value.get_jobs
            target.side_effect = RedisConnectionError("down")
            response = await async_client.get(f"/api/v1/jobs/?document_id={document.id}", headers=owner_auth_header)

        assert response.status_code == 500
        assert response.json() == {"detail": "Error retrieving jobs: down"}

    @pytest.mark.parametrize("failing_call", ["fetch", "get_jobs"])
    async def test_get_jobs_by_group_id_returns_500_when_redis_is_down(
        self, async_client: AsyncClient, owner_auth_header: dict, failing_call: str
    ):
        document = await DocumentFactory.create(workspace=await WorkspaceFactory.create())
        workflow = await DocumentWorkflowFactory.create(document=document)

        with patch("extralit_server.contexts.workflows.Group.fetch") as fetch:
            target = fetch if failing_call == "fetch" else fetch.return_value.get_jobs
            target.side_effect = RedisConnectionError("down")
            response = await async_client.get(f"/api/v1/jobs/?group_id={workflow.group_id}", headers=owner_auth_header)

        assert response.status_code == 500

    @pytest.mark.parametrize(
        "path", ["workflows/status?reference=ref-1", "workflows/status?document_id={id}", "workflows/"]
    )
    async def test_workflow_status_is_error_not_expired_when_redis_is_down(
        self, async_client: AsyncClient, owner_auth_header: dict, path: str
    ):
        document = await DocumentFactory.create(workspace=await WorkspaceFactory.create(), reference="ref-1")
        await DocumentWorkflowFactory.create(document=document)

        with patch("extralit_server.contexts.workflows.Group.fetch", side_effect=RedisConnectionError("down")):
            response = await async_client.get(f"/api/v1/{path.format(id=document.id)}", headers=owner_auth_header)

        assert response.status_code == 200
        assert [workflow["status"] for workflow in response.json()] == ["error"]

    async def test_get_jobs_by_reference_reports_an_error_when_redis_is_down(
        self, async_client: AsyncClient, owner_auth_header: dict
    ):
        document = await DocumentFactory.create(workspace=await WorkspaceFactory.create(), reference="ref-1")
        await DocumentWorkflowFactory.create(document=document)

        with patch("extralit_server.contexts.workflows.Group.fetch") as fetch:
            fetch.return_value.get_jobs.side_effect = RedisConnectionError("down")
            response = await async_client.get("/api/v1/jobs/?reference=ref-1", headers=owner_auth_header)

        assert response.status_code == 200
        [job] = response.json()
        assert (job["status"], job["document_id"]) == ("error", str(document.id))
        assert "down" in job["error"]

    @pytest.mark.parametrize("failing_call", ["fetch", "get_jobs"])
    async def test_restart_workflow_returns_500_when_redis_is_down(
        self, async_client: AsyncClient, owner_auth_header: dict, failing_call: str
    ):
        document = await DocumentFactory.create(workspace=await WorkspaceFactory.create())
        await DocumentWorkflowFactory.create(document=document)

        with patch("extralit_server.contexts.workflows.Group.fetch") as fetch:
            target = fetch if failing_call == "fetch" else fetch.return_value.get_jobs
            target.side_effect = RedisConnectionError("down")
            response = await async_client.post(
                "/api/v1/workflows/restart", json={"document_id": str(document.id)}, headers=owner_auth_header
            )

        assert response.status_code == 500

    @pytest.mark.parametrize("path", ["jobs/", "workflows/status"])
    async def test_reference_lookup_returns_500_when_the_query_fails(
        self, async_client: AsyncClient, owner_auth_header: dict, path: str
    ):
        with patch(
            "extralit_server.contexts.workflows.DocumentWorkflow.get_by_reference", side_effect=RuntimeError("down")
        ):
            response = await async_client.get(f"/api/v1/{path}?reference=ref-1", headers=owner_auth_header)

        assert response.status_code == 500

    async def test_get_jobs_by_reference_not_found(self, async_client: AsyncClient, owner_auth_header: dict):
        """Test GET /jobs/ with non-existent reference returns empty list."""
        response = await async_client.get("/api/v1/jobs/?reference=non_existent_reference", headers=owner_auth_header)

        assert response.status_code == 200
        assert response.json() == []

    async def test_get_jobs_by_group_id_not_found(self, async_client: AsyncClient, owner_auth_header: dict):
        """Test GET /jobs/ with non-existent group_id returns 404."""
        response = await async_client.get("/api/v1/jobs/?group_id=non_existent_group", headers=owner_auth_header)

        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    async def test_jobs_api_schema_validation(self, async_client: AsyncClient, owner_auth_header: dict):
        """Test that the API validates query parameters correctly."""
        # Test with invalid UUID format for document_id
        response = await async_client.get("/api/v1/jobs/?document_id=invalid_uuid", headers=owner_auth_header)

        assert response.status_code == 422  # Validation error

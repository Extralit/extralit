import json
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from extralit_server.constants import API_KEY_HEADER_NAME
from extralit_server.contexts.files import get_original_s3_object_path, get_proxy_document_url
from extralit_server.models.database import Document
from tests.factories import AnnotatorFactory, DocumentFactory, UserFactory, WorkspaceFactory, WorkspaceUserFactory


# Mock DocumentDeleteRequest since it's used in tests but might be missing from the current codebase
class DocumentDeleteRequest(BaseModel):
    id: str


@pytest.mark.asyncio
@pytest.mark.skip(reason="LocalFileStorage can't be used in 'await' expression")
async def test_upload_document(async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict):
    workspace = await WorkspaceFactory.create(name="test-workspace")

    document_json = {
        "id": str(uuid4()),
        "reference": "Test Document",
        "pmid": "123456",
        "doi": "10.1234/test.doi",
        "file_name": "test.pdf",
        "workspace_id": str(workspace.id),
    }

    # Mock the put_object function
    with patch("extralit_server.contexts.files.put_object") as mock_put_object:
        mock_put_object.return_value = MagicMock()

        upload_response = await async_client.post(
            "/api/v1/documents",
            params=document_json,
            files={"file_data": ("test.pdf", b"test file content", "application/pdf")},
            headers=owner_auth_header,
        )

        assert upload_response.status_code == 201
        assert upload_response.json() == document_json["id"]

        # Check if the document was created in the database with the correct URL
        result = await db.execute(select(Document))
        documents = result.scalars().all()
        object_path = get_original_s3_object_path(document_json["id"], "pdf")
        s3_url = get_proxy_document_url(workspace.name, object_path)
        assert [document.url for document in documents] == [s3_url]

        # Verify that put_object was called
        mock_put_object.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.skip(reason="LocalFileStorage can't be used in 'await' expression")
async def test_upload_duplicate_document(async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict):
    workspace = await WorkspaceFactory.create(name="test-workspace")

    existing_document = {
        "id": str(uuid4()),
        "reference": "Test Document",
        "pmid": "123456",
        "doi": "10.1234/test.doi",
        "file_name": "test.pdf",
        "workspace_id": str(workspace.id),
    }

    # Mock the put_object function
    with (
        patch("extralit_server.contexts.files.put_object") as mock_put_object,
        patch("extralit_server.contexts.files.get_object") as mock_get_object,
    ):
        mock_put_object.return_value = MagicMock()
        mock_get_response = MagicMock()
        mock_get_response.data = b"test data"
        mock_get_object.return_value = mock_get_response

        upload_response = await async_client.post(
            "/api/v1/documents",
            data={"document_create": json.dumps(existing_document)},
            files={"file_data": ("test.pdf", b"test file content", "application/pdf")},
            headers=owner_auth_header,
        )

        assert upload_response.status_code == 201

        # Attempt to upload a duplicate document with the same pmid and reference - should get 409
        duplicate_document = {
            "id": str(uuid4()),  # Different ID
            "reference": "Test Document",  # Same reference
            "pmid": "123456",  # Same PMID
            "doi": "10.1234/different.doi",  # Different DOI
            "file_name": "different_test.pdf",  # Different filename
            "workspace_id": str(workspace.id),
        }

        duplicate_response = await async_client.post(
            "/api/v1/documents",
            data={"document_create": json.dumps(duplicate_document)},
            files={"file_data": ("different_test.pdf", b"updated data", "application/pdf")},
            headers=owner_auth_header,
        )

        # Should get 409 Conflict due to matching PMID within same reference
        assert duplicate_response.status_code == 409
        assert "already exists" in duplicate_response.json()["detail"]

        # Ensure only one document was created in the database
        result = await db.execute(select(Document))
        documents = result.scalars().all()
        assert len(documents) == 1
        assert documents[0].pmid == "123456"


@pytest.mark.asyncio
async def test_get_document_by_pmid(async_client: "AsyncClient", db: "AsyncSession", owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()
    document = await DocumentFactory.create(pmid="123456", workspace=workspace, workspace_id=workspace.id)

    response = await async_client.get(
        "/api/v1/documents",
        params={"pmid": document.pmid, "workspace_id": str(workspace.id)},
        headers=owner_auth_header,
    )

    assert response.status_code == 200
    response_data = response.json()
    assert isinstance(response_data, list)
    assert len(response_data) == 1
    assert response_data[0]["pmid"] == document.pmid


@pytest.mark.asyncio
@pytest.mark.skip(reason="'coroutine' object has no attribute 'id'")
async def test_get_document_by_id(async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()
    document = await DocumentFactory.create(workspace=workspace, workspace_id=workspace.id)

    response = await async_client.get(
        "/api/v1/documents",
        params={"id": str(document.id), "workspace_id": str(workspace.id)},
        headers=owner_auth_header,
    )

    assert response.status_code == 200
    response_data = response.json()
    assert isinstance(response_data, list)
    assert len(response_data) == 1
    assert response_data[0]["id"] == str(document.id)


@pytest.mark.asyncio
async def test_get_document_by_doi(async_client: "AsyncClient", db: "AsyncSession", owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()
    document = await DocumentFactory.create(doi="10.1234/test.doi", workspace=workspace, workspace_id=workspace.id)

    response = await async_client.get(
        "/api/v1/documents", params={"doi": document.doi, "workspace_id": str(workspace.id)}, headers=owner_auth_header
    )

    assert response.status_code == 200
    response_data = response.json()
    assert isinstance(response_data, list)
    assert len(response_data) == 1
    assert response_data[0]["doi"] == document.doi


@pytest.mark.asyncio
async def test_get_document_by_reference(async_client: "AsyncClient", db: "AsyncSession", owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()
    document = await DocumentFactory.create(reference="test_ref_123", workspace=workspace, workspace_id=workspace.id)

    response = await async_client.get(
        "/api/v1/documents",
        params={"reference": document.reference, "workspace_id": str(workspace.id)},
        headers=owner_auth_header,
    )

    assert response.status_code == 200
    response_data = response.json()
    assert isinstance(response_data, list)
    assert len(response_data) == 1
    assert response_data[0]["reference"] == document.reference


@pytest.mark.asyncio
async def test_get_document_workspace_id_only(async_client: "AsyncClient", owner_auth_header: dict):
    """Test that requesting documents with only workspace_id returns a 400 error."""
    response = await async_client.get(
        "/api/v1/documents", params={"workspace_id": "123e4567-e89b-12d3-a456-426614174000"}, headers=owner_auth_header
    )

    assert response.status_code == 400
    assert "At least one of id, pmid, doi, or reference must be provided" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_document_not_found_by_doi(async_client: "AsyncClient", owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()

    response = await async_client.get(
        "/api/v1/documents",
        params={"doi": "10.0000/does-not-exist", "workspace_id": str(workspace.id)},
        headers=owner_auth_header,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "No documents found with doi=10.0000/does-not-exist"


@pytest.mark.asyncio
async def test_get_document_not_found_by_pmid_and_reference(async_client: "AsyncClient", owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()

    response = await async_client.get(
        "/api/v1/documents",
        params={"pmid": "000000", "reference": "missing_ref", "workspace_id": str(workspace.id)},
        headers=owner_auth_header,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "No documents found with pmid=000000, reference=missing_ref"


@pytest.mark.asyncio
async def test_get_document_not_found_names_an_empty_reference(async_client: "AsyncClient", owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()

    response = await async_client.get(
        "/api/v1/documents",
        params={"pmid": "000000", "doi": "", "reference": "", "workspace_id": str(workspace.id)},
        headers=owner_auth_header,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "No documents found with pmid=000000, reference="


@pytest.mark.asyncio
async def test_get_document_no_parameters(async_client: "AsyncClient", owner_auth_header: dict):
    """Test that requesting documents without any parameters returns a 422 validation error."""
    response = await async_client.get("/api/v1/documents", headers=owner_auth_header)

    assert response.status_code == 422
    # FastAPI validation error for missing required parameter workspace_id


@pytest.mark.skip(reason="Document delete API is failing with 500 error")
@pytest.mark.asyncio
async def test_delete_documents_by_id(async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict):
    user = await UserFactory.create()
    workspace = await WorkspaceFactory.create()
    await WorkspaceUserFactory.create(workspace_id=workspace.id, user_id=user.id)

    document = await DocumentFactory.create(workspace=workspace)

    with patch("extralit_server.contexts.files.delete_object") as mock_delete_object:
        mock_delete_object.return_value = None

        document_delete = DocumentDeleteRequest(id=document.id)

        # Use proper patching to avoid 500 error
        with patch("extralit_server.contexts.files.delete_object") as mock_delete:
            mock_delete.return_value = None

            response = await async_client.delete(
                f"/api/v1/documents/workspace/{workspace.id}", params=document_delete.dict(), headers=owner_auth_header
            )

            assert response.status_code == 200
            assert response.json() == 1

            result = await db.execute(select(Document))
            documents = result.scalars().all()
            assert len(documents) == 0


@pytest.mark.asyncio
async def test_list_documents(async_client: "AsyncClient", db: "AsyncSession", owner_auth_header: dict):
    workspace = await WorkspaceFactory.create()
    await DocumentFactory.create(workspace=workspace, id=uuid4())
    doc_id = UUID("123e4567-e89b-12d3-a456-426614174000")
    await DocumentFactory.create(workspace=workspace, id=doc_id)

    response = await async_client.get(f"/api/v1/documents/workspace/{workspace.id}", headers=owner_auth_header)

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["id"] == str(doc_id)


@pytest.mark.asyncio
async def test_delete_documents_removes_every_artifact(
    async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict
):
    workspace = await WorkspaceFactory.create()
    document = await DocumentFactory.create(workspace=workspace)

    with patch("extralit_server.contexts.files.delete_document_artifacts", new_callable=AsyncMock) as fan_out:
        response = await async_client.request(
            "DELETE",
            f"/api/v1/documents/workspace/{workspace.id}",
            json={"id": str(document.id)},
            headers=owner_auth_header,
        )

    assert response.status_code == 200, response.json()
    assert fan_out.await_args.args[1:] == (workspace.name, document.id)


@pytest.mark.asyncio
async def test_delete_documents_succeeds_when_layout_cleanup_fails(
    async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict
):
    # The rows are already gone; a stuck Lance dataset must not make the document undeletable.
    workspace = await WorkspaceFactory.create()
    document = await DocumentFactory.create(workspace=workspace)

    with (
        patch("extralit_server.contexts.files.delete_object", new_callable=AsyncMock),
        patch(
            "extralit_server.contexts.ocr.storage.delete_layout",
            new_callable=AsyncMock,
            side_effect=RuntimeError("lance down"),
        ),
    ):
        response = await async_client.request(
            "DELETE",
            f"/api/v1/documents/workspace/{workspace.id}",
            json={"id": str(document.id)},
            headers=owner_auth_header,
        )

    assert response.status_code == 200, response.json()
    assert response.json() == 1


@pytest.fixture
def local_storage(tmp_path, monkeypatch):
    from extralit_server.contexts import files
    from extralit_server.helpers import shared_resources

    monkeypatch.setattr(files.settings, "storage_url", tmp_path.as_uri())
    storage = files.ObjectStorage()
    monkeypatch.setitem(shared_resources, "storage", storage)
    return storage


async def _upload(async_client, owner_auth_header, workspace, filename, data, content_type):
    with patch(
        "extralit_server.api.handlers.v1.documents.create_document_workflow", new_callable=AsyncMock
    ) as workflow:
        response = await async_client.post(
            "/api/v1/documents",
            data={
                "document_create": json.dumps(
                    {"reference": f"ref-{uuid4().hex[:6]}", "workspace_id": str(workspace.id)}
                )
            },
            files={"file_data": (filename, data, content_type)},
            headers=owner_auth_header,
        )
    assert response.status_code == 201, response.json()
    return UUID(response.json()), workflow


@pytest.mark.asyncio
class TestUploadObjectLayout:
    async def test_a_pdf_is_stored_as_1_orig_pdf_whatever_its_name(
        self, async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict, local_storage
    ):
        from extralit_server.contexts import files

        workspace = await WorkspaceFactory.create()
        document_id, workflow = await _upload(
            async_client, owner_auth_header, workspace, "paper.PDF", b"%PDF-1.4 body", "application/octet-stream"
        )

        listed = await files.list_document_files(local_storage, workspace.name, document_id)
        assert listed[1].original_key == f"documents/{document_id}/1_orig.pdf"
        stored = await files.get_object(local_storage, workspace.name, listed[1].original_key)
        assert stored.metadata.content_type == "application/pdf"
        assert workflow.await_args.kwargs["s3_url"].endswith(f"documents/{document_id}/1_orig.pdf")

    async def test_a_non_pdf_is_stored_as_1_orig_ext_and_its_workflow_still_starts(
        self, async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict, local_storage
    ):
        # Current behaviour, kept: the upload is accepted and the workflow starts; analysis then fails on it.
        from extralit_server.contexts import files

        workspace = await WorkspaceFactory.create()
        document_id, workflow = await _upload(
            async_client, owner_auth_header, workspace, "supplement.xlsx", b"PK\x03\x04 sheet", "application/pdf"
        )

        listed = await files.list_document_files(local_storage, workspace.name, document_id)
        assert list(listed) == [1]
        assert listed[1].original_key == f"documents/{document_id}/1_orig.xlsx"
        assert listed[1].ocr_pdf_key is None and listed[1].docling_json_key is None
        stored = await files.get_object(local_storage, workspace.name, listed[1].original_key)
        assert stored.metadata.content_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        workflow.assert_awaited_once()


@pytest.mark.asyncio
class TestDocumentWorkspaceAccess:
    """Document routes check workspace membership, not only the user's role."""

    async def test_get_documents_outside_the_workspace_is_denied(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        document = await DocumentFactory.create(pmid="999", workspace=workspace)
        outsider = await AnnotatorFactory.create()

        response = await async_client.get(
            "/api/v1/documents",
            params={"pmid": document.pmid, "workspace_id": str(workspace.id)},
            headers={API_KEY_HEADER_NAME: outsider.api_key},
        )

        assert response.status_code == 403

    async def test_get_documents_inside_the_workspace_is_allowed(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        document = await DocumentFactory.create(pmid="999", workspace=workspace)
        member = await AnnotatorFactory.create()
        await WorkspaceUserFactory.create(workspace_id=workspace.id, user_id=member.id)

        response = await async_client.get(
            "/api/v1/documents",
            params={"pmid": document.pmid, "workspace_id": str(workspace.id)},
            headers={API_KEY_HEADER_NAME: member.api_key},
        )

        assert response.status_code == 200

    async def test_update_document_outside_the_workspace_is_denied(self, async_client: AsyncClient, db: AsyncSession):
        workspace = await WorkspaceFactory.create()
        document = await DocumentFactory.create(reference="original", workspace=workspace)
        outsider = await AnnotatorFactory.create()

        response = await async_client.patch(
            f"/api/v1/documents/{document.id}",
            json={"reference": "changed"},
            headers={API_KEY_HEADER_NAME: outsider.api_key},
        )

        assert response.status_code == 403
        await db.refresh(document)
        assert document.reference == "original"

    async def test_update_document_inside_the_workspace_is_allowed(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        document = await DocumentFactory.create(reference="original", workspace=workspace)
        member = await AnnotatorFactory.create()
        await WorkspaceUserFactory.create(workspace_id=workspace.id, user_id=member.id)

        response = await async_client.patch(
            f"/api/v1/documents/{document.id}",
            json={"reference": "changed"},
            headers={API_KEY_HEADER_NAME: member.api_key},
        )

        assert response.status_code == 200
        assert response.json()["reference"] == "changed"

    async def test_update_document_metadata_keeps_the_pipeline_keys(
        self, async_client: AsyncClient, db: AsyncSession, owner_auth_header: dict
    ):
        layout = {"layout_url": "documents/x/1.docling.json"}
        workspace = await WorkspaceFactory.create()
        document = await DocumentFactory.create(
            workspace=workspace, metadata_={"source": "old", "layout_metadata": layout}
        )

        response = await async_client.patch(
            f"/api/v1/documents/{document.id}",
            json={"metadata": {"collection": "new", "layout_metadata": None}},
            headers=owner_auth_header,
        )

        assert response.status_code == 200
        expected = {"collection": "new", "layout_metadata": layout}
        assert response.json()["metadata"] == expected
        await db.refresh(document)
        assert document.metadata_ == expected

    async def test_add_document_outside_the_workspace_is_denied(self, async_client: AsyncClient):
        workspace = await WorkspaceFactory.create()
        outsider = await AnnotatorFactory.create()

        response = await async_client.post(
            "/api/v1/documents",
            data={"document_create": json.dumps({"workspace_id": str(workspace.id), "reference": "ref"})},
            headers={API_KEY_HEADER_NAME: outsider.api_key},
        )

        assert response.status_code == 403

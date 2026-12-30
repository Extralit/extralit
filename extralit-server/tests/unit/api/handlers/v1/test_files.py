import io
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest

from extralit_server.constants import API_KEY_HEADER_NAME
from extralit_server.contexts import files
from extralit_server.contexts.files import ListObjectsResponse, ObjectMetadata
from extralit_server.helpers import shared_resources
from tests.factories import (
    MinioFileFactory,
    UserFactory,
    WorkspaceFactory,
    WorkspaceUserFactory,
)

if TYPE_CHECKING:
    from httpx import AsyncClient


@pytest.fixture
def local_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(files.settings, "storage_url", tmp_path.as_uri())
    storage = files.ObjectStorage()
    monkeypatch.setitem(shared_resources, "storage", storage)
    return storage


@pytest.mark.asyncio
async def test_put_file(async_client: "AsyncClient", owner_auth_header: dict):
    workspace = "workspace"
    object_name = "test_object"
    file_content = b"test file content"

    # Mock the Minio client and the response
    with patch("extralit_server.contexts.files.put_object") as mock_put_object:
        mock_response = ObjectMetadata(workspace=workspace, object_name=object_name)
        mock_put_object.return_value = mock_response

        response = await async_client.post(
            f"/api/v1/file/{workspace}/{object_name}",
            files={"file": ("test.txt", io.BytesIO(file_content), "application/octet-stream")},
            headers=owner_auth_header,
        )

        assert response.status_code == 200
        assert response.json()["object_name"] == mock_response.object_name

        # Verify put_object was called correctly
        mock_put_object.assert_called_once()


@pytest.mark.asyncio
async def test_get_file_without_auth(async_client: "AsyncClient"):
    response = await async_client.get("/api/v1/file/workspace/test_object")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_objects_without_auth(async_client: "AsyncClient"):
    response = await async_client.get("/api/v1/files/workspace/test_prefix")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_objects_non_workspace_user(async_client: "AsyncClient", annotator_auth_header: dict):
    workspace = "workspace"
    prefix = "test_prefix"

    response = await async_client.get(f"/api/v1/files/{workspace}/{prefix}", headers=annotator_auth_header)

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_objects(async_client: "AsyncClient", owner_auth_header: dict):
    workspace = "workspace"
    prefix = "test_prefix"

    workspace_a = await WorkspaceFactory.create(name=workspace)
    user_a = await UserFactory.create(username="username-a")
    await WorkspaceUserFactory.create(workspace_id=workspace_a.id, user_id=user_a.id)

    # Mock the Minio client and the response
    with patch("extralit_server.contexts.files.list_objects") as mock_list_objects:
        mock_response = ListObjectsResponse(
            objects=[
                ObjectMetadata(workspace=workspace, object_name=f"{prefix}/test1"),
                ObjectMetadata(workspace=workspace, object_name=f"{prefix}/test2"),
            ]
        )
        mock_list_objects.return_value = mock_response

        response = await async_client.get(
            f"/api/v1/files/{workspace}/{prefix}", headers={API_KEY_HEADER_NAME: user_a.api_key}
        )

        assert response.status_code == 200
        assert response.json() == mock_response.dict()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("range_header", "status_code", "content_range", "content"),
    [
        ("bytes=-3", 206, "bytes 7-9/10", b"789"),
        ("bytes=-10", 206, "bytes 0-9/10", b"0123456789"),
        ("bytes=-0", 416, "bytes */10", b""),
        ("bytes=0-2", 206, "bytes 0-2/10", b"012"),
        ("bytes=7-", 206, "bytes 7-9/10", b"789"),
        ("bytes=8-10", 206, "bytes 8-9/10", b"89"),
        ("bytes=10-20", 416, "bytes */10", b""),
        ("items=0-2", 200, None, b"0123456789"),
    ],
)
async def test_get_file_byte_ranges(
    async_client: "AsyncClient",
    owner_auth_header: dict,
    local_storage,
    range_header: str,
    status_code: int,
    content_range: str | None,
    content: bytes,
):
    workspace = "range-workspace"
    object_name = "ten-bytes.bin"
    await files.put_object(local_storage, workspace, object_name, b"0123456789")

    response = await async_client.get(
        f"/api/v1/file/{workspace}/{object_name}",
        headers={**owner_auth_header, "Range": range_header},
    )

    assert response.status_code == status_code
    assert response.headers.get("content-range") == content_range
    assert response.content == content


@pytest.mark.asyncio
async def test_delete_file(async_client: "AsyncClient", owner_auth_header: dict):
    workspace = "workspace"
    object_name = "test_object"

    # Create a test file
    file = MinioFileFactory.build(object_name=object_name, workspace=workspace)

    # Mock delete_object function
    with patch("extralit_server.contexts.files.delete_object") as mock_delete:
        mock_delete.return_value = None

        response = await async_client.delete(
            f"/api/v1/file/{file.workspace}/{file.object_name}", headers=owner_auth_header
        )

        assert response.status_code == 200
        assert response.json() == {"message": "File deleted"}

        # Verify delete was called - use any_call instead of specific argument checking
        assert mock_delete.called

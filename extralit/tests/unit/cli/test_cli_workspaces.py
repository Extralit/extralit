from unittest.mock import MagicMock, create_autospec, patch

import pytest
from typer.testing import CliRunner

from extralit._models import Role
from extralit.cli.app import app
from extralit.users import User
from extralit.workspaces import Workspace


@pytest.fixture
def runner():
    """Fixture providing a CLI runner."""
    return CliRunner()


@patch("extralit.cli.workspaces.__main__.get_workspaces")
@pytest.mark.skip(reason="Test temporarily disabled")
def test_workspaces_list(mock_get_workspaces, runner):
    """Test the 'list' command functionality."""
    # Import datetime here to avoid circular imports
    from datetime import datetime

    # Mock the get_workspaces function to return test data with proper datetime objects
    mock_get_workspaces.return_value = [
        {
            "id": "1",
            "name": "default",
            "inserted_at": datetime(2025, 4, 10, 10, 0, 0),
            "updated_at": datetime(2025, 4, 10, 10, 0, 0),
        },
        {
            "id": "2",
            "name": "research",
            "inserted_at": datetime(2025, 4, 12, 15, 30, 45),
            "updated_at": datetime(2025, 4, 12, 15, 30, 45),
        },
    ]

    result = runner.invoke(app, ["workspaces", "list"])
    assert result.exit_code == 0
    assert "default" in result.stdout
    assert "research" in result.stdout
    mock_get_workspaces.assert_called_once()


@pytest.mark.skip(reason="Test temporarily disabled")
def test_workspaces_create(runner):
    """Test the 'create' command functionality."""
    # We don't need to mock here as the create_workspace function is defined within the module
    # and doesn't make external API calls in the test environment

    result = runner.invoke(app, ["workspaces", "create", "test-workspace"])
    assert result.exit_code == 0
    assert "test-workspace" in result.stdout
    assert "successfully created" in result.stdout.lower()


def test_workspaces_add_user(runner):
    workspace = create_autospec(Workspace, instance=True)
    workspace.name = "research"
    user = create_autospec(User, instance=True)
    user.role = Role.annotator
    client = MagicMock()
    client.workspaces.return_value = workspace
    client.users.return_value = user

    with patch("extralit.cli.workspaces.__main__.init_callback", return_value=client):
        result = runner.invoke(app, ["workspaces", "--name", "research", "add-user", "annotator"])

    assert result.exit_code == 0, result.output
    assert "has been added to workspace=research" in " ".join(result.output.split())
    workspace.add_user.assert_called_once_with(user=user)


def test_workspaces_add_unknown_user(runner):
    client = MagicMock()
    client.users.return_value = None

    with patch("extralit.cli.workspaces.__main__.init_callback", return_value=client):
        result = runner.invoke(app, ["workspaces", "--name", "research", "add-user", "nobody"])

    assert result.exit_code == 1
    assert "User with username=nobody doesn't exist" in " ".join(result.output.split())


@pytest.mark.skip(reason="Test temporarily disabled")
@patch("extralit.cli.workspaces.__main__.get_workspace")
@patch("extralit.cli.workspaces.__main__.get_user")
def test_workspaces_delete_user(mock_get_user, mock_get_workspace, runner):
    """Test the 'delete-user' command functionality."""
    # Mock the workspace and user retrieval functions
    mock_get_workspace.return_value = {
        "id": "2",
        "name": "research",
        "inserted_at": "2025-04-12 15:30:45",
        "updated_at": "2025-04-12 15:30:45",
    }

    # Mock a non-owner user
    mock_get_user.return_value = {"id": "3", "username": "annotator", "role": "annotator", "is_owner": False}

    result = runner.invoke(app, ["workspaces", "--name", "research", "delete-user", "annotator"])

    assert result.exit_code == 0
    assert "annotator" in result.stdout
    assert "research" in result.stdout
    assert "removed" in result.stdout.lower()
    mock_get_workspace.assert_called_once_with("research")
    mock_get_user.assert_called_once_with("annotator")

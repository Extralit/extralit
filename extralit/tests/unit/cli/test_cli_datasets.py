from unittest.mock import create_autospec, patch

import pytest
from typer.testing import CliRunner

from extralit.cli.app import app
from extralit.datasets import Dataset


@pytest.fixture
def runner():
    """Fixture providing a CLI runner."""
    return CliRunner()


@patch("extralit.cli.datasets.__main__.list_datasets")
@pytest.mark.skip(reason="Test temporarily disabled")
def test_datasets_list(mock_list_datasets, runner):
    """Test the 'list' command functionality."""
    # Mock the list_datasets function to return test data
    mock_list_datasets.return_value = [
        {
            "id": "dataset1",
            "name": "sentiment-analysis",
            "workspace": "research",
            "type": "text_classification",
            "created_at": "2025-04-10 10:00:00",
            "updated_at": "2025-04-10 10:00:00",
        },
        {
            "id": "dataset2",
            "name": "named-entity-recognition",
            "workspace": "default",
            "type": "token_classification",
            "created_at": "2025-04-12 15:30:45",
            "updated_at": "2025-04-12 15:30:45",
        },
    ]

    result = runner.invoke(app, ["datasets", "list", "--workspace", "research"])
    assert result.exit_code == 0
    assert "sentiment-analysis" in result.stdout
    assert "named-entity-recognition" in result.stdout
    assert "research" in result.stdout
    assert "default" in result.stdout
    mock_list_datasets.assert_called_once()


@patch("extralit.cli.datasets.__main__.create_dataset")
@pytest.mark.skip(reason="Test temporarily disabled")
def test_datasets_create(mock_create_dataset, runner):
    """Test the 'create' command functionality."""
    # Mock the create_dataset function
    mock_create_dataset.return_value = {
        "id": "new-dataset",
        "name": "test-dataset",
        "workspace": "research",
        "type": "text_classification",
        "tags": [],
        "created_at": "2025-04-14 12:00:00",
        "updated_at": "2025-04-14 12:00:00",
    }

    result = runner.invoke(
        app,
        ["datasets", "create", "--name", "test-dataset", "--workspace", "research", "--type", "text_classification"],
    )

    assert result.exit_code == 0
    assert "Dataset created" in result.stdout
    assert "test-dataset" in result.stdout
    assert "research" in result.stdout
    mock_create_dataset.assert_called_once()


@patch("extralit.cli.datasets.__main__.delete_dataset")
@pytest.mark.skip(reason="Test temporarily disabled")
def test_datasets_delete(mock_delete_dataset, runner):
    """Test the 'delete' command functionality."""
    # Mock the delete_dataset function
    mock_delete_dataset.return_value = True

    # Mock user confirmation
    with patch("typer.confirm", return_value=True):
        result = runner.invoke(
            app,
            [
                "datasets",
                "delete",
                "--name",
                "test-dataset",
                "--workspace",
                "research",
            ],
        )

    assert result.exit_code == 0
    assert "Dataset deleted" in result.stdout
    assert "test-dataset" in result.stdout
    mock_delete_dataset.assert_called_once()


@patch("extralit.cli.datasets.__main__.init_callback")
def test_datasets_push_to_hf(mock_init_callback, runner):
    """Test the 'push-to-huggingface' command functionality."""
    client = mock_init_callback.return_value
    dataset = create_autospec(Dataset, instance=True)
    dataset.name = "test-dataset"
    client.datasets.return_value = dataset

    result = runner.invoke(
        app,
        [
            "datasets",
            "push-to-huggingface",
            "test-dataset",
            "--workspace",
            "research",
            "--repo-id",
            "username/test-dataset",
            "--private",
        ],
    )

    assert result.exit_code == 0
    assert "username/test-dataset" in result.stdout
    client.datasets.assert_called_once_with(name="test-dataset", workspace="research")
    dataset.to_hub.assert_called_once_with(repo_id="username/test-dataset", private=True, token=None)

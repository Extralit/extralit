from uuid import uuid4

import pytest
from datasets import Dataset, Features, Image, Sequence, Value, load_dataset
from PIL import Image as PILImage

import extralit as ex
from extralit.records._io import HFDatasetsIO, _datasets
from extralit.records._mapping import IngestedRecordMapper


@pytest.fixture
def image_path(tmp_path) -> str:
    path = tmp_path / "image.png"
    PILImage.new("RGB", (2, 2)).save(path)
    return str(path)


class TestHFDatasetsIO:
    def test_to_datasets_with_partial_values_in_records(self):
        mock_dataset = ex.Dataset(
            name="test",
            settings=ex.Settings(
                fields=[
                    ex.TextField(name="field"),
                ],
                questions=[
                    ex.TextQuestion(name="question"),
                ],
            ),
        )
        records = [
            ex.Record(fields={"field": "The field"}, metadata={"a": "a"}),
            ex.Record(fields={"field": "Other field", "other": "Field"}, metadata={"b": "b"}),
            ex.Record(fields={"field": "Again"}, suggestions=[ex.Suggestion("question", value="value")]),
            ex.Record(
                fields={"field": "Field"}, responses=[ex.Response("other_question", value="value", user_id=uuid4())]
            ),
            ex.Record(
                fields={"field": "The record field including more type of responses"},
                suggestions=[
                    ex.Suggestion("rating", value=1),
                    ex.Suggestion("ranking", value=["value1", "value2"]),
                    ex.Suggestion("spans", value=[{"start": 0, "end": 10, "label": "test"}]),
                ],
                responses=[
                    ex.Response("rating", value=1, user_id=uuid4()),
                    ex.Response("ranking", value=["value1", "value2"], user_id=uuid4()),
                    ex.Response("spans", value=[{"start": 0, "end": 10, "label": "test"}], user_id=uuid4()),
                ],
            ),
        ]

        ds = HFDatasetsIO.to_datasets(records, dataset=mock_dataset)
        assert ds.features == Features(
            {
                "status": Value(dtype="string", id=None),
                "_server_id": Value(dtype="null", id=None),
                "a": Value(dtype="string", id=None),
                "b": Value(dtype="string", id=None),
                "field": Value(dtype="string", id=None),
                "id": Value(dtype="string", id=None),
                "other": Value(dtype="string", id=None),
                "other_question.responses": Sequence(feature=Value(dtype="string", id=None), length=-1, id=None),
                "other_question.responses.status": Sequence(feature=Value(dtype="null", id=None), length=-1, id=None),
                "other_question.responses.users": Sequence(feature=Value(dtype="string", id=None), length=-1, id=None),
                "question.suggestion": Value(dtype="string", id=None),
                "question.suggestion.agent": Value(dtype="null", id=None),
                "question.suggestion.score": Value(dtype="null", id=None),
                "ranking.responses": Sequence(
                    feature=Sequence(feature=Value(dtype="string", id=None), length=-1, id=None), length=-1, id=None
                ),
                "ranking.responses.status": Sequence(feature=Value(dtype="null", id=None), length=-1, id=None),
                "ranking.responses.users": Sequence(feature=Value(dtype="string", id=None), length=-1, id=None),
                "ranking.suggestion": Sequence(feature=Value(dtype="string", id=None), length=-1, id=None),
                "ranking.suggestion.agent": Value(dtype="null", id=None),
                "ranking.suggestion.score": Value(dtype="null", id=None),
                "rating.responses": Sequence(feature=Value(dtype="int64", id=None), length=-1, id=None),
                "rating.responses.status": Sequence(feature=Value(dtype="null", id=None), length=-1, id=None),
                "rating.responses.users": Sequence(feature=Value(dtype="string", id=None), length=-1, id=None),
                "rating.suggestion": Value(dtype="int64", id=None),
                "rating.suggestion.agent": Value(dtype="null", id=None),
                "rating.suggestion.score": Value(dtype="null", id=None),
                "spans.responses": [
                    [
                        {
                            "end": Value(dtype="int64", id=None),
                            "label": Value(dtype="string", id=None),
                            "start": Value(dtype="int64", id=None),
                        }
                    ]
                ],
                "spans.responses.status": Sequence(feature=Value(dtype="null", id=None), length=-1, id=None),
                "spans.responses.users": Sequence(feature=Value(dtype="string", id=None), length=-1, id=None),
                "spans.suggestion": [
                    {
                        "end": Value(dtype="int64", id=None),
                        "label": Value(dtype="string", id=None),
                        "start": Value(dtype="int64", id=None),
                    }
                ],
                "spans.suggestion.agent": Value(dtype="null", id=None),
                "spans.suggestion.score": Value(dtype="null", id=None),
            }
        )

    def test_to_extralit_with_sequence_of_class_labels(self):
        dataset = ex.Dataset(name="test", settings=ex.Settings(fields=[ex.TextField(name="text")]))
        mapper = IngestedRecordMapper(dataset, uuid4())

        hf_ds = load_dataset("google-research-datasets/go_emotions", name="simplified", split="train[:5]")

        hf_ds = HFDatasetsIO.to_extralit(hf_ds, mapper)

        assert hf_ds.to_list() == [
            {
                "text": "My favourite food is anything I didn't have to cook myself.",
                "labels": ["neutral"],
                "id": "eebbqej",
            },
            {
                "text": "Now if he does off himself, everyone will think hes having a laugh screwing with people instead of actually dead",
                "labels": ["neutral"],
                "id": "ed00q6i",
            },
            {
                "text": "WHY THE FUCK IS BAYLESS ISOING",
                "labels": ["anger"],
                "id": "eezlygj",
            },
            {
                "text": "To make her feel threatened",
                "labels": ["fear"],
                "id": "ed7ypvh",
            },
            {
                "text": "Dirty Southern Wankers",
                "labels": ["annoyance"],
                "id": "ed0bdzj",
            },
        ]

    def test_uncast_images_casts_every_image_column(self, image_path: str):
        columns = ["a", "b", "c"]

        ds = _datasets._uncast_uris_as_images(Dataset.from_dict({c: [image_path] for c in columns}), columns)

        assert all(isinstance(feature, Image) for feature in ds.features.values())
        assert [ds[0][column].size for column in columns] == [(2, 2)] * 3

    @pytest.mark.parametrize("missing", ["a", "b", "c"])
    def test_uncast_images_keeps_only_the_column_with_a_missing_file_as_string(
        self, monkeypatch, image_path: str, missing: str
    ):
        # Leaves paths to `datasets`, as already happens for URLs, so a missing one fails without network access.
        monkeypatch.setattr(_datasets, "uncast_image", lambda path: path)
        values = {column: ["missing.png" if column == missing else image_path] for column in ("a", "b", "c")}

        with pytest.warns(UserWarning, match=f"Image file not found for column {missing}"):
            ds = _datasets._uncast_uris_as_images(Dataset.from_dict(values), list(values))

        assert {name for name, feature in ds.features.items() if not isinstance(feature, Image)} == {missing}
        assert ds[0][missing] == "missing.png"

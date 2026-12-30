from unittest.mock import AsyncMock, patch

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from extralit_server.api.schemas.v1.records import RecordUpsert
from extralit_server.api.schemas.v1.records_bulk import RecordsBulkUpsert
from extralit_server.api.schemas.v1.responses import UserDraftResponseCreate
from extralit_server.api.schemas.v1.suggestions import SuggestionCreate
from extralit_server.contexts.records_bulk import UpsertRecordsBulk
from extralit_server.enums import DatasetStatus
from extralit_server.models import Record, Response, Suggestion, Vector
from extralit_server.search_engine import SearchEngine
from tests.factories import (
    DatasetFactory,
    RecordFactory,
    TextFieldFactory,
    TextQuestionFactory,
    UserFactory,
    VectorSettingsFactory,
)


class TestUpsertRecordsBulk:
    async def test_upsert_records_bulk_handles_all_invalid_rows(
        self, db: AsyncSession, mock_search_engine: SearchEngine
    ):
        dataset = await DatasetFactory.create(status=DatasetStatus.ready)
        items = [
            RecordUpsert(external_id="invalid-row-1", fields={"text": "invalid row 1"}),
            RecordUpsert(external_id="invalid-row-2", fields={"text": "invalid row 2"}),
        ]

        upsert_bulk = UpsertRecordsBulk(db, mock_search_engine)
        with patch(
            "extralit_server.contexts.records_bulk.RecordUpsertValidator.validate",
            new=AsyncMock(side_effect=[ValueError("invalid row 1"), ValueError("invalid row 2")]),
        ):
            result = await upsert_bulk.upsert_records_bulk(
                dataset,
                RecordsBulkUpsert(items=items),
                raise_on_error=False,
            )

        assert result.items == []
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 0

    async def test_upsert_records_bulk_keeps_relationships_aligned_after_skipping_invalid_record(
        self, db: AsyncSession, mock_search_engine: SearchEngine
    ):
        dataset = await DatasetFactory.create(status=DatasetStatus.ready)
        question = await TextQuestionFactory.create(name="relationship-question", dataset=dataset)
        user = await UserFactory.create()
        vector_settings = await VectorSettingsFactory.create(name="relationship-vector", dimensions=2, dataset=dataset)
        await dataset.awaitable_attrs.vectors_settings

        invalid_item = RecordUpsert(
            external_id="invalid-row",
            fields={"text": "invalid row"},
            suggestions=[SuggestionCreate(question_id=question.id, value="suggestion-from-invalid-row")],
            responses=[
                UserDraftResponseCreate(
                    user_id=user.id,
                    values={question.name: {"value": "response-from-invalid-row"}},
                    status="draft",
                )
            ],
            vectors={vector_settings.name: [0.1, 0.2]},
        )
        valid_item = RecordUpsert(
            external_id="valid-row",
            fields={"text": "valid row"},
            suggestions=[SuggestionCreate(question_id=question.id, value="suggestion-for-valid-row")],
            responses=[
                UserDraftResponseCreate(
                    user_id=user.id,
                    values={question.name: {"value": "response-for-valid-row"}},
                    status="draft",
                )
            ],
            vectors={vector_settings.name: [0.3, 0.4]},
        )

        upsert_bulk = UpsertRecordsBulk(db, mock_search_engine)
        with patch(
            "extralit_server.contexts.records_bulk.RecordUpsertValidator.validate",
            new=AsyncMock(side_effect=[ValueError("invalid row"), None]),
        ):
            result = await upsert_bulk.upsert_records_bulk(
                dataset,
                RecordsBulkUpsert(items=[invalid_item, valid_item]),
                raise_on_error=False,
            )

        assert [record.external_id for record in result.items] == ["valid-row"]
        record = result.items[0]

        suggestion = (await db.execute(select(Suggestion).where(Suggestion.record_id == record.id))).scalar_one()
        assert suggestion.value == "suggestion-for-valid-row"

        responses = (await db.execute(select(Response))).scalars().all()
        assert len(responses) == 1
        response = responses[0]
        assert response.record_id == record.id
        assert response.values == {question.name: {"value": "response-for-valid-row"}}

        vectors = (await db.execute(select(Vector))).scalars().all()
        assert len(vectors) == 1
        vector = vectors[0]
        assert vector.record_id == record.id
        assert vector.value == [0.3, 0.4]

        assert suggestion.value != "suggestion-from-invalid-row"
        assert response.values != {question.name: {"value": "response-from-invalid-row"}}
        assert vector.value != [0.1, 0.2]

    @patch("extralit_server.contexts.records_bulk.RecordUpsertValidator.validate")
    async def test_upsert_records_bulk_with_existing_external_id(
        self, mock_validate, db: AsyncSession, mock_search_engine: SearchEngine
    ):
        """Tests that records with existing external_id are updated instead of creating duplicates."""
        # Mock the validator to avoid SQLAlchemy greenlet spawn issues
        mock_validate.return_value = AsyncMock()

        dataset = await DatasetFactory.create(status=DatasetStatus.ready)
        await TextFieldFactory.create(name="text-field", dataset=dataset)

        # Create initial record with external_id
        await RecordFactory.create(fields={"text-field": "original value"}, external_id="existing-id", dataset=dataset)

        # Verify we have 1 record initially
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 1

        # Create UpsertRecordsBulk instance
        upsert_bulk = UpsertRecordsBulk(db, mock_search_engine)

        # Upsert record with same external_id (should update existing record)
        bulk_upsert = RecordsBulkUpsert(
            items=[
                RecordUpsert(external_id="existing-id", fields={"text-field": "updated value"}),
            ]
        )

        await upsert_bulk.upsert_records_bulk(dataset, bulk_upsert)

        # Verify we still have only 1 record (existing record was updated)
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 1

        # Verify the record was updated
        record = (await db.execute(select(Record))).scalar_one()
        assert record.external_id == "existing-id"
        assert record.fields["text-field"] == "updated value"

    @patch("extralit_server.contexts.records_bulk.RecordUpsertValidator.validate")
    async def test_upsert_records_bulk_with_reference_metadata_external_id(
        self, mock_validate, db: AsyncSession, mock_search_engine: SearchEngine
    ):
        """Tests that external_id from metadata (like reference field) is properly used for deduplication."""
        # Mock the validator to avoid SQLAlchemy greenlet spawn issues
        mock_validate.return_value = AsyncMock()

        dataset = await DatasetFactory.create(status=DatasetStatus.ready)
        await TextFieldFactory.create(name="text-field", dataset=dataset)

        # Create initial record with external_id from reference metadata
        await RecordFactory.create(
            fields={"text-field": "original value"},
            external_id="ref_123456",
            metadata_={"reference": "123456", "doi": "10.1000/sample"},
            dataset=dataset,
        )

        # Verify we have 1 record initially
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 1

        # Create UpsertRecordsBulk instance
        upsert_bulk = UpsertRecordsBulk(db, mock_search_engine)

        # Attempt to upsert record with same external_id (simulating ImportHistory workflow)
        bulk_upsert = RecordsBulkUpsert(
            items=[
                RecordUpsert(
                    external_id="ref_123456",  # Same external_id generated from reference
                    fields={"text-field": "updated from import"},
                    metadata={"reference": "123456", "doi": "10.1000/sample", "pmid": "987654"},
                )
            ]
        )

        await upsert_bulk.upsert_records_bulk(dataset, bulk_upsert)

        # Verify we still have only 1 record (deduplication worked)
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 1

        # Verify the record was updated with new field and metadata
        record = (await db.execute(select(Record))).scalar_one()
        assert record.external_id == "ref_123456"
        assert record.fields["text-field"] == "updated from import"
        assert record.metadata_["reference"] == "123456"
        assert record.metadata_["pmid"] == "987654"  # New metadata added

    @patch("extralit_server.contexts.records_bulk.RecordUpsertValidator.validate")
    async def test_upsert_records_bulk_updates_existing_records_with_matching_external_id(
        self, mock_validate, db: AsyncSession, mock_search_engine: SearchEngine
    ):
        """Tests that existing records with matching external_id have their fields updated from the upsert."""
        # Mock the validator to avoid SQLAlchemy greenlet spawn issues
        mock_validate.return_value = AsyncMock()

        dataset = await DatasetFactory.create(status=DatasetStatus.ready)
        await TextFieldFactory.create(name="title", dataset=dataset)
        await TextFieldFactory.create(name="content", dataset=dataset)

        # Create initial record
        original_record = await RecordFactory.create(
            fields={"title": "Original Title", "content": "Original Content"},
            external_id="update-test-123",
            metadata_={"source": "initial"},
            dataset=dataset,
        )

        # Store the original record ID and timestamps
        original_id = original_record.id
        original_inserted_at = original_record.inserted_at

        # Verify we have 1 record initially
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 1

        # Create UpsertRecordsBulk instance
        upsert_bulk = UpsertRecordsBulk(db, mock_search_engine)

        # Upsert record with same external_id but different field values
        bulk_upsert = RecordsBulkUpsert(
            items=[
                RecordUpsert(
                    external_id="update-test-123",
                    fields={"title": "Updated Title", "content": "Updated Content"},
                    metadata={"source": "updated", "version": "2.0"},
                )
            ]
        )

        await upsert_bulk.upsert_records_bulk(dataset, bulk_upsert)

        # Verify we still have only 1 record (existing record was updated)
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 1

        # Verify the same record was updated, not replaced
        updated_record = (await db.execute(select(Record))).scalar_one()
        assert updated_record.id == original_id  # Same record ID
        assert updated_record.external_id == "update-test-123"
        assert updated_record.inserted_at == original_inserted_at  # Insert time preserved
        assert updated_record.updated_at > original_inserted_at  # Update time changed

        # Verify field values were updated
        assert updated_record.fields["title"] == "Updated Title"
        assert updated_record.fields["content"] == "Updated Content"

        # Verify metadata was updated
        assert updated_record.metadata_["source"] == "updated"
        assert updated_record.metadata_["version"] == "2.0"

    @patch("extralit_server.contexts.records_bulk.RecordUpsertValidator.validate")
    async def test_upsert_records_bulk_preserves_different_external_ids(
        self, mock_validate, db: AsyncSession, mock_search_engine: SearchEngine
    ):
        """Tests that records with different external_ids are both preserved."""
        # Mock the validator to avoid SQLAlchemy greenlet spawn issues
        mock_validate.return_value = AsyncMock()

        dataset = await DatasetFactory.create(status=DatasetStatus.ready)
        await TextFieldFactory.create(name="document", dataset=dataset)

        # Create initial records with different external_ids
        record_1 = await RecordFactory.create(fields={"document": "Document 1"}, external_id="doc_001", dataset=dataset)

        record_2 = await RecordFactory.create(fields={"document": "Document 2"}, external_id="doc_002", dataset=dataset)

        # Verify we have 2 records initially
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 2

        # Create UpsertRecordsBulk instance
        upsert_bulk = UpsertRecordsBulk(db, mock_search_engine)

        # Upsert with different external_ids (no conflicts)
        bulk_upsert = RecordsBulkUpsert(
            items=[
                RecordUpsert(
                    external_id="doc_003",  # New external_id
                    fields={"document": "Document 3"},
                ),
                RecordUpsert(
                    external_id="doc_001",  # Existing external_id (should update)
                    fields={"document": "Document 1 Updated"},
                ),
            ]
        )

        await upsert_bulk.upsert_records_bulk(dataset, bulk_upsert)

        # Verify we have 3 records total (1 new, 1 updated, 1 preserved)
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 3

        # Get all records ordered by external_id
        records = (await db.execute(select(Record).order_by(Record.external_id))).scalars().all()

        # Verify doc_001 was updated
        assert records[0].external_id == "doc_001"
        assert records[0].fields["document"] == "Document 1 Updated"
        assert records[0].id == record_1.id  # Same record ID

        # Verify doc_002 was preserved unchanged
        assert records[1].external_id == "doc_002"
        assert records[1].fields["document"] == "Document 2"
        assert records[1].id == record_2.id  # Same record ID

        # Verify doc_003 was created as new record
        assert records[2].external_id == "doc_003"
        assert records[2].fields["document"] == "Document 3"
        assert records[2].id != record_1.id and records[2].id != record_2.id  # New record ID

    @patch("extralit_server.contexts.records_bulk.RecordUpsertValidator.validate")
    async def test_upsert_records_bulk_mixed_new_and_duplicate_external_ids(
        self, mock_validate, db: AsyncSession, mock_search_engine: SearchEngine
    ):
        """Tests handling of batch with both new external_ids and duplicate external_ids."""
        # Mock the validator to avoid SQLAlchemy greenlet spawn issues
        mock_validate.return_value = AsyncMock()

        dataset = await DatasetFactory.create(status=DatasetStatus.ready)
        await TextFieldFactory.create(name="title", dataset=dataset)

        # Create initial records
        existing_record_1 = await RecordFactory.create(
            fields={"title": "Existing Paper 1"},
            external_id="paper_001",
            metadata_={"reference": "001"},
            dataset=dataset,
        )

        existing_record_2 = await RecordFactory.create(
            fields={"title": "Existing Paper 2"},
            external_id="paper_002",
            metadata_={"reference": "002"},
            dataset=dataset,
        )

        # Verify we have 2 records initially
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 2

        # Create UpsertRecordsBulk instance
        upsert_bulk = UpsertRecordsBulk(db, mock_search_engine)

        # Upsert batch with mix of new, duplicate, and updating external_ids
        bulk_upsert = RecordsBulkUpsert(
            items=[
                RecordUpsert(
                    external_id="paper_003",  # New external_id
                    fields={"title": "New Paper 3"},
                    metadata={"reference": "003"},
                ),
                RecordUpsert(
                    external_id="paper_001",  # Existing external_id (update)
                    fields={"title": "Updated Paper 1"},
                    metadata={"reference": "001", "updated": True},
                ),
                RecordUpsert(
                    external_id="paper_004",  # Another new external_id
                    fields={"title": "New Paper 4"},
                    metadata={"reference": "004"},
                ),
            ]
        )

        await upsert_bulk.upsert_records_bulk(dataset, bulk_upsert)

        # Verify final record count: 2 existing + 2 new = 4 total
        # (paper_001 updated, paper_002 unchanged, paper_003 and paper_004 new)
        assert (await db.execute(select(func.count(Record.id)))).scalar_one() == 4

        # Get all records ordered by external_id
        records = (await db.execute(select(Record).order_by(Record.external_id))).scalars().all()

        # Verify paper_001 was updated
        assert records[0].external_id == "paper_001"
        assert records[0].fields["title"] == "Updated Paper 1"
        assert records[0].metadata_["updated"] is True
        assert records[0].id == existing_record_1.id  # Same record ID

        # Verify paper_002 was unchanged (not in upsert batch)
        assert records[1].external_id == "paper_002"
        assert records[1].fields["title"] == "Existing Paper 2"
        assert records[1].id == existing_record_2.id  # Same record ID

        # Verify paper_003 was created as new record
        assert records[2].external_id == "paper_003"
        assert records[2].fields["title"] == "New Paper 3"
        assert records[2].metadata_["reference"] == "003"

        # Verify paper_004 was created as new record
        assert records[3].external_id == "paper_004"
        assert records[3].fields["title"] == "New Paper 4"
        assert records[3].metadata_["reference"] == "004"

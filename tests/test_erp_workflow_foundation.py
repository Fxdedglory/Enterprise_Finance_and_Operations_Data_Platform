from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.backend.erp_workflow import (
    WorkflowContext,
    append_erp_csv_record,
    build_preview_response,
    commit_workflow_operation,
    ensure_erp_foundation,
    read_erp_csv,
    read_erp_json,
    read_workflow_operations,
    validation_error,
    write_erp_json,
)


def foundation_context(record_id: str = "FIX-001") -> WorkflowContext:
    return WorkflowContext(
        module="ERP",
        domain="Foundation",
        workflow="Preview Commit Fixture",
        action="COMMIT_FIXTURE",
        record_type="foundation_fixture",
        record_id=record_id,
    )


def preview_for(context: WorkflowContext) -> dict[str, object]:
    return build_preview_response(
        context=context,
        request_summary={"record_id": context.record_id, "requested_status": "Active"},
        preview_payload={"record_id": context.record_id, "status": "Active"},
        impact_summary={"records_to_write": 1},
    )


def test_preview_response_does_not_mutate_data(tmp_path: Path) -> None:
    data_root = tmp_path / "data" / "erp"
    audit_path = tmp_path / "metadata" / "workflow_operations.json"
    ensure_erp_foundation(erp_data_root=data_root, workflow_operations_path=audit_path)
    before_files = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file())

    response = preview_for(foundation_context())

    after_files = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file())
    assert response["status"] == "preview_ready"
    assert response["preview_hash"]
    assert before_files == after_files
    assert read_erp_json(audit_path) == []
    assert not (data_root / "foundation_fixture.csv").exists()


def test_commit_fails_without_confirm_generation_header(tmp_path: Path) -> None:
    audit_path = tmp_path / "metadata" / "workflow_operations.json"
    context = foundation_context()
    preview = preview_for(context)

    with pytest.raises(HTTPException) as exc_info:
        commit_workflow_operation(
            context=context,
            confirmation_header=None,
            actor="tester@example.com",
            status_before="Draft",
            status_after="Active",
            preview_hash=str(preview["preview_hash"]),
            request_summary={"record_id": context.record_id},
            result_summary={"record_id": context.record_id},
            workflow_operations_path=audit_path,
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail["status"] == "confirmation_required"
    assert exc_info.value.detail["required_header"] == "X-Confirm-Generation"
    assert read_workflow_operations(audit_path) == []


def test_commit_succeeds_with_confirm_generation_header_and_appends_audit_event(
    tmp_path: Path,
) -> None:
    audit_path = tmp_path / "metadata" / "workflow_operations.json"
    context = foundation_context()
    preview = preview_for(context)

    response = commit_workflow_operation(
        context=context,
        confirmation_header="true",
        actor="tester@example.com",
        status_before="Draft",
        status_after="Active",
        preview_hash=str(preview["preview_hash"]),
        request_summary={"record_id": context.record_id},
        result_summary={"record_id": context.record_id, "status": "Active"},
        workflow_operations_path=audit_path,
    )

    operations = read_workflow_operations(audit_path)
    assert response["status"] == "committed"
    assert len(operations) == 1
    event = operations[0]
    assert event["operation_id"] == response["operation_id"]
    assert event["module"] == "ERP"
    assert event["domain"] == "Foundation"
    assert event["workflow"] == "Preview Commit Fixture"
    assert event["action"] == "COMMIT_FIXTURE"
    assert event["record_type"] == "foundation_fixture"
    assert event["record_id"] == "FIX-001"
    assert event["status_before"] == "Draft"
    assert event["status_after"] == "Active"
    assert event["actor"] == "tester@example.com"
    assert event["confirm_generation"] is True
    assert event["preview_hash"] == preview["preview_hash"]
    assert event["request_summary"] == {"record_id": "FIX-001"}
    assert event["result_summary"] == {"record_id": "FIX-001", "status": "Active"}


def test_validation_errors_use_standard_shape() -> None:
    error = validation_error(
        field="amount",
        code="required",
        message="Amount is required.",
        value=None,
    )

    response = build_preview_response(
        context=foundation_context(),
        request_summary={"record_id": "FIX-001"},
        preview_payload={},
        validation_errors=[error],
    )

    assert response["status"] == "validation_failed"
    assert response["validation"] == {
        "valid": False,
        "error_count": 1,
        "errors": [
            {
                "field": "amount",
                "code": "required",
                "message": "Amount is required.",
                "severity": "error",
            }
        ],
    }


def test_operation_ids_are_unique_for_repeated_commits(tmp_path: Path) -> None:
    audit_path = tmp_path / "metadata" / "workflow_operations.json"
    operation_ids = set()

    for idx in range(8):
        context = foundation_context(record_id=f"FIX-{idx:03d}")
        preview = preview_for(context)
        response = commit_workflow_operation(
            context=context,
            confirmation_header="true",
            actor="tester@example.com",
            status_before="Draft",
            status_after="Active",
            preview_hash=str(preview["preview_hash"]),
            request_summary={"record_id": context.record_id},
            result_summary={"record_id": context.record_id},
            workflow_operations_path=audit_path,
        )
        operation_ids.add(str(response["operation_id"]))

    assert len(operation_ids) == 8
    assert len(read_workflow_operations(audit_path)) == 8


def test_erp_persistence_helpers_use_json_and_csv_safe_writes(tmp_path: Path) -> None:
    data_root = tmp_path / "data" / "erp"
    json_path = data_root / "fixture_config.json"
    csv_path = data_root / "foundation_fixture.csv"

    write_erp_json(
        json_path,
        {
            "timestamp": datetime(2026, 6, 12, 13, 0, tzinfo=UTC),
            "path": data_root,
        },
    )
    append_erp_csv_record(
        csv_path,
        {"record_id": "FIX-001", "status": "Active"},
    )

    assert read_erp_json(json_path) == {
        "timestamp": "2026-06-12T13:00:00Z",
        "path": str(data_root),
    }
    assert read_erp_csv(csv_path) == [{"record_id": "FIX-001", "status": "Active"}]

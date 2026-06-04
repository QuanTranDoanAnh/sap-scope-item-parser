from dataclasses import dataclass

from models.scope_item import ScopeItem
from models.document import DocumentType


@dataclass
class QualityIssue:
    scope_item_id: str
    title: str | None
    severity: str
    issue_type: str
    message: str
    recommendation: str


def evaluate_scope_item_quality(item: ScopeItem) -> list[QualityIssue]:
    issues: list[QualityIssue] = []

    has_test_script = any(
        doc.document_type == DocumentType.TEST_SCRIPT for doc in item.documents
    )

    has_setup_instruction = any(
        doc.document_type == DocumentType.SETUP_INSTRUCTION for doc in item.documents
    )

    failed_docs = [doc for doc in item.documents if doc.extraction_status != "SUCCESS"]

    if not item.title:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="HIGH",
                issue_type="MISSING_TITLE",
                message="Scope Item title was not extracted.",
                recommendation="Improve title extraction or manually maintain the title.",
            )
        )

    if not has_test_script:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="HIGH",
                issue_type="MISSING_TEST_SCRIPT",
                message="No Test Script document found for this Scope Item.",
                recommendation="Upload or locate the BPD/Test Script DOCX file.",
            )
        )

    if not has_setup_instruction:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="MEDIUM",
                issue_type="MISSING_SETUP_INSTRUCTION",
                message="No Set-Up Instruction document found for this Scope Item.",
                recommendation="Upload or locate the Set-Up Instruction PDF file.",
            )
        )

    if len(item.roles) == 0:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="MEDIUM",
                issue_type="NO_ROLES",
                message="No business roles were extracted.",
                recommendation="Check the Roles section extraction logic.",
            )
        )

    if len(item.master_data) == 0:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="MEDIUM",
                issue_type="NO_MASTER_DATA",
                message="No master data objects were extracted.",
                recommendation="Check the Master Data section extraction logic.",
            )
        )

    if len(item.process_steps) == 0:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="HIGH",
                issue_type="NO_PROCESS_STEPS",
                message="No process steps were extracted.",
                recommendation="Check Overview Table and Test Procedures extraction.",
            )
        )

    if len(item.apps) == 0:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="LOW",
                issue_type="NO_APPS",
                message="No SAP Fiori apps or transactions were extracted.",
                recommendation="Improve app name extraction using app ID patterns.",
            )
        )

    for doc in failed_docs:
        issues.append(
            QualityIssue(
                scope_item_id=item.scope_item_id,
                title=item.title,
                severity="HIGH",
                issue_type="DOCUMENT_EXTRACTION_FAILED",
                message=f"Document extraction failed: {doc.file_name}",
                recommendation=doc.extraction_error or "Review document parser error.",
            )
        )

    return issues


def calculate_quality_score(item: ScopeItem) -> int:
    score = 100

    issues = evaluate_scope_item_quality(item)

    for issue in issues:
        if issue.severity == "HIGH":
            score -= 25
        elif issue.severity == "MEDIUM":
            score -= 12
        elif issue.severity == "LOW":
            score -= 5

    return max(score, 0)


def classify_quality(score: int) -> str:
    if score >= 85:
        return "GOOD"

    if score >= 60:
        return "REVIEW_NEEDED"

    return "POOR"


def build_quality_summary(scope_items: list[ScopeItem]) -> list[dict]:
    rows = []

    for item in scope_items:
        issues = evaluate_scope_item_quality(item)
        score = calculate_quality_score(item)

        high = len([x for x in issues if x.severity == "HIGH"])
        medium = len([x for x in issues if x.severity == "MEDIUM"])
        low = len([x for x in issues if x.severity == "LOW"])

        rows.append(
            {
                "Scope Item ID": item.scope_item_id,
                "Title": item.title,
                "Quality Score": score,
                "Quality Class": classify_quality(score),
                "High Issues": high,
                "Medium Issues": medium,
                "Low Issues": low,
                "Documents": len(item.documents),
                "Roles": len(item.roles),
                "Master Data": len(item.master_data),
                "Process Steps": len(item.process_steps),
                "Apps": len(item.apps),
                "Setup Activities": len(item.setup_activities),
                "Confidence": item.confidence,
            }
        )

    return rows


def build_quality_issue_rows(scope_items: list[ScopeItem]) -> list[dict]:
    rows = []

    for item in scope_items:
        issues = evaluate_scope_item_quality(item)

        for issue in issues:
            rows.append(
                {
                    "Scope Item ID": issue.scope_item_id,
                    "Title": issue.title,
                    "Severity": issue.severity,
                    "Issue Type": issue.issue_type,
                    "Message": issue.message,
                    "Recommendation": issue.recommendation,
                }
            )

    return rows

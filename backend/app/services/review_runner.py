import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.code_review import CodeReview, ReviewStatus
from app.models.github_account import GitHubAccount
from app.models.github_import_option import GitHubImportOption
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.models.review_finding import FindingCategory, FindingSeverity, ReviewFinding
from app.services.github_integration import GitHubClient, GitHubIntegrationError
from app.services.llm_settings import LLMSettings, load_current_llm_settings

logger = logging.getLogger(__name__)

MAX_DIFF_CHARS = 120_000


def process_pending_reviews(db: Session, limit: int = 3) -> int:
    """Pick pending reviews, run them, and persist results. Returns processed count."""
    reviews = db.scalars(
        select(CodeReview)
        .where(CodeReview.status == ReviewStatus.PENDING)
        .order_by(CodeReview.created_at.asc())
        .limit(limit)
    ).all()

    for review in reviews:
        review.status = ReviewStatus.RUNNING
        db.commit()
        _run_single_review(db, review)

    return len(reviews)


def _run_single_review(db: Session, review: CodeReview) -> None:
    review_id = str(review.id)
    try:
        llm = load_current_llm_settings(db)
        if llm is None:
            raise RuntimeError(
                "No usable LLM provider. Configure and activate an OpenAI-compatible "
                "provider (OpenAI/DeepSeek/Gemini/Groq/OpenRouter/Ollama) in Setup > Models."
            )

        pull_request = db.get(PullRequest, review.pull_request_id)
        repository = db.get(Repository, pull_request.repository_id) if pull_request else None
        if pull_request is None or repository is None:
            raise RuntimeError("Pull request or repository not found")

        diff = _fetch_pull_request_diff(db, repository, pull_request)
        if not diff.strip():
            raise RuntimeError("Pull request has no reviewable diff")

        findings, metadata = _run_agent(
            llm=llm,
            task={
                "repository": repository.full_name,
                "pull_request": pull_request.number,
                "diff": diff,
            },
        )

        for item in findings:
            severity = _normalize_finding_severity(item.get("severity"))
            category = _normalize_finding_category(item.get("category"))
            db.add(
                ReviewFinding(
                    code_review_id=review.id,
                    file_path=item["file_path"][:1000],
                    line_number=item["line_number"],
                    severity=severity.value,
                    category=category.value,
                    title=item["title"][:255],
                    description=item["description"],
                    recommendation=item.get("recommendation"),
                    suggested_fix=item.get("suggested_fix"),
                )
            )

        review.total_findings = len(findings)
        review.llm_model = f"{llm.provider}:{llm.model}"
        review.summary = f"AI review completed with {len(findings)} finding(s)."
        if metadata.get("errors"):
            review.error_message = "; ".join(metadata["errors"])[:2000]
        review.status = ReviewStatus.COMPLETED
        db.commit()
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("review_failed", extra={"review_id": review_id})
        failed_review = db.get(CodeReview, review.id)
        if failed_review is None:
            return
        failed_review.status = ReviewStatus.FAILED
        failed_review.error_message = str(exc)[:2000]
        db.commit()


def _normalize_finding_severity(value: object) -> FindingSeverity:
    normalized = str(value or "").strip().lower()
    if normalized in {member.value for member in FindingSeverity}:
        return FindingSeverity(normalized)

    aliases = {
        "warn": FindingSeverity.MEDIUM,
        "warning": FindingSeverity.MEDIUM,
        "error": FindingSeverity.HIGH,
    }
    return aliases.get(normalized, FindingSeverity.MEDIUM)


def _normalize_finding_category(value: object) -> FindingCategory:
    normalized = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    if normalized in {member.value for member in FindingCategory}:
        return FindingCategory(normalized)

    aliases = {
        "quality": FindingCategory.CODE_QUALITY,
        "best_practices": FindingCategory.BEST_PRACTICE,
        "bestpractice": FindingCategory.BEST_PRACTICE,
    }
    return aliases.get(normalized, FindingCategory.LOGIC)


def _run_agent(*, llm: LLMSettings, task: dict) -> tuple[list[dict], dict]:
    # Imported lazily so the backend API does not require the engine package.
    from agent_engine.agents.review_agent import ReviewAgent
    from agent_engine.harness.agent_state import AgentState
    from agent_engine.llm.openai_provider import OpenAIProvider

    provider = OpenAIProvider(
        api_key=llm.api_key,
        model=llm.model,
        base_url=llm.base_url,
    )
    agent = ReviewAgent(llm_provider=provider)
    state = agent.step(AgentState(task=task))

    return state.findings, {"errors": state.errors, "llm": state.metadata.get("llm", {})}


def _fetch_pull_request_diff(db: Session, repository: Repository, pull_request: PullRequest) -> str:
    account = db.scalar(
        select(GitHubAccount).where(
            GitHubAccount.user_id == repository.owner_id,
            GitHubAccount.provider == "github",
        )
    )
    if account is None or not account.access_token_encrypted:
        raise RuntimeError("GitHub account is not connected for this repository")

    option = db.scalar(
        select(GitHubImportOption)
        .where(GitHubImportOption.github_account_id == account.id)
        .order_by(GitHubImportOption.updated_at.desc())
    )
    api_url = option.github_api_url if option and option.github_api_url else settings.github_api_url

    client = GitHubClient(base_url=api_url, personal_access_token=account.access_token_encrypted)
    try:
        files = asyncio.run(client.list_pull_request_files(repository.full_name, pull_request.number))
    except GitHubIntegrationError as exc:
        raise RuntimeError(str(exc)) from exc

    parts: list[str] = []
    total = 0
    for file_item in files:
        patch = file_item.get("patch")
        filename = file_item.get("filename")
        if not patch or not filename:
            continue
        chunk = f"--- a/{filename}\n+++ b/{filename}\n{patch}\n"
        if total + len(chunk) > MAX_DIFF_CHARS:
            break
        parts.append(chunk)
        total += len(chunk)

    return "".join(parts)

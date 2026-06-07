import traceback

from repositories.background_job_repository import BackgroundJobRepository
from repositories.requirement_repository import RequirementRepository
from repositories.recommendation_repository import RecommendationRepository
from services.requirement_scope_matching_service import RequirementScopeMatchingService


class BackgroundJobRunner:
    def __init__(self):
        self.job_repo = BackgroundJobRepository()
        self.requirement_repo = RequirementRepository()
        self.recommendation_repo = RecommendationRepository()

    def run_job(self, job_id: str) -> None:
        job = self.job_repo.get_job(job_id)

        if not job:
            raise RuntimeError(f"Job not found: {job_id}")

        if job.get("status") not in ["PENDING", "RUNNING"]:
            raise RuntimeError(
                f"Job {job_id} cannot be started because its status is {job.get('status')}."
            )

        job_type = job.get("job_type")

        try:
            self.job_repo.mark_running(
                job_id,
                current_step=f"Starting {job_type}",
            )

            if job_type == "REQUIREMENT_TO_SCOPE_MATCHING":
                self.run_requirement_to_scope_matching(job_id, job)
            else:
                raise ValueError(f"Unsupported job type: {job_type}")

        except Exception as exc:
            traceback_text = traceback.format_exc()
            self.job_repo.mark_failed(
                job_id=job_id,
                error_message=f"{exc}\n\n{traceback_text}",
            )

    def run_requirement_to_scope_matching(
        self,
        job_id: str,
        job: dict,
    ) -> None:
        payload = job.get("input_payload") or {}

        extraction_session_id = payload["extraction_session_id"]
        session_name = (
            payload.get("recommendation_session_name")
            or "Background Requirement-to-Scope Matching"
        )
        created_by = payload.get("created_by")
        project_id = payload.get("project_id") or job.get("project_id")
        semantic_match_count = int(payload.get("semantic_match_count") or 30)
        top_scope_items_per_requirement = int(
            payload.get("top_scope_items_per_requirement") or 10
        )
        max_final_scope_items = int(payload.get("max_final_scope_items") or 100)
        generate_explanations = bool(payload.get("generate_explanations") or False)

        self.job_repo.update_progress(
            job_id,
            progress_percent=5,
            current_step="Loading extracted requirements",
            log_message="Loading extracted requirements from Supabase",
        )

        extraction_session = self.requirement_repo.get_extraction_session(
            extraction_session_id
        )

        requirements = self.requirement_repo.list_confirmed_or_pending_requirements(
            extraction_session_id
        )

        if not requirements:
            raise RuntimeError("No requirements found for matching.")

        self.job_repo.update_progress(
            job_id,
            progress_percent=10,
            current_step=f"Loaded {len(requirements)} requirements",
            log_message=f"Loaded {len(requirements)} requirements",
        )

        service = None

        try:
            service = RequirementScopeMatchingService()

            def progress_callback(index, total, requirement_code, requirement_text):
                percent = 15 + int((index / total) * 55)

                self.job_repo.update_progress(
                    job_id,
                    progress_percent=percent,
                    current_step=f"Matching {requirement_code} ({index}/{total})",
                    log_message=f"Matching {requirement_code}: {requirement_text[:120]}",
                )

            result = service.match_requirements_to_scope_items(
                requirements=requirements,
                semantic_match_count=semantic_match_count,
                top_scope_items_per_requirement=top_scope_items_per_requirement,
                max_final_scope_items=max_final_scope_items,
                generate_explanations=generate_explanations,
                progress_callback=progress_callback,
            )

        finally:
            if service:
                service.close()

        requirement_level_matches = result.get("requirement_level_matches", [])
        aggregated_candidates = result.get("aggregated_candidates", [])

        self.job_repo.update_progress(
            job_id,
            progress_percent=75,
            current_step="Saving recommendation session",
            log_message=(
                f"Matching completed. Requirement-level matches: "
                f"{len(requirement_level_matches)}, aggregated candidates: "
                f"{len(aggregated_candidates)}"
            ),
        )

        recommendation_session_id = (
            self.recommendation_repo.create_session_with_candidates(
                session_name=session_name,
                requirement_text=extraction_session.get("raw_text") or "",
                semantic_match_count=semantic_match_count,
                top_scope_items=max_final_scope_items,
                candidates=aggregated_candidates,
                created_by=created_by,
                project_id=project_id,
            )
        )

        self.job_repo.update_progress(
            job_id,
            progress_percent=85,
            current_step="Saving requirement-level matches",
            log_message=f"Recommendation session created: {recommendation_session_id}",
        )

        self.requirement_repo.delete_requirement_scope_matches(
            extraction_session_id=extraction_session_id,
        )

        self.requirement_repo.insert_requirement_scope_matches(
            extraction_session_id=extraction_session_id,
            matches=requirement_level_matches,
            recommendation_session_id=recommendation_session_id,
        )

        self.job_repo.mark_completed(
            job_id,
            output_payload={
                "extraction_session_id": extraction_session_id,
                "recommendation_session_id": recommendation_session_id,
                "requirement_count": len(requirements),
                "requirement_level_match_count": len(requirement_level_matches),
                "aggregated_candidate_count": len(aggregated_candidates),
            },
            current_step="Requirement-to-Scope Matching completed",
        )

"""Jobs: ask the pipeline to work on one ruling, and follow the job."""

from typing import Annotated

from fastapi import APIRouter, Depends

from suva.api.dependencies import get_jobs, get_repository, get_store
from suva.api.errors import APIError, responses
from suva.api.jobs import Jobs
from suva.api.models import JobInput, JobOutput, RequestInput
from suva.api.repository import Repository
from suva.api.routers.decisions import case_of
from suva.api.store import Store

router = APIRouter(tags=["jobs"])
JobsDep = Annotated[Jobs, Depends(get_jobs)]
RepositoryDep = Annotated[Repository, Depends(get_repository)]
StoreDep = Annotated[Store, Depends(get_store)]


@router.post("/rulings/{ruling_id}/jobs", operation_id="startJob", status_code=201, responses=responses(404, 422))
def start_job(ruling_id: str, job: JobInput, jobs: JobsDep, repository: RepositoryDep, store: StoreDep) -> JobOutput:
    """Start a job for one ruling. The request goes into the ruling's history ("request_summary")."""
    case = case_of(ruling_id, repository)
    store.record(case, RequestInput(kind="request_summary"))
    return jobs.start(case, job.kind)


@router.get("/rulings/{ruling_id}/jobs", operation_id="listJobs", responses=responses(404, 422))
def list_jobs(ruling_id: str, jobs: JobsDep, repository: RepositoryDep) -> list[JobOutput]:
    """The jobs of one ruling, newest first."""
    return jobs.of_case(case_of(ruling_id, repository))


@router.get("/jobs/{job_id}", operation_id="getJob", responses=responses(404, 422))
def get_job(job_id: int, jobs: JobsDep) -> JobOutput:
    """One job with its status."""
    if (job := jobs.get(job_id)) is None:
        raise APIError(404, "job_not_found", f"No job {job_id}.")
    return job

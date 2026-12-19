# Backend Architecture: Scoped Service Extraction and Router Split

## Current Phase 2 boundary

`backend/main.py` remains the FastAPI composition root for application setup, shared dependencies, and route registration. Production batch orchestration now lives in `backend/production_job_service.py`; `backend/job_queue.py` owns persistent job-state operations. The service receives its storyboard-engine factory and concurrency semaphore from the composition root and does not import `main.py`.

The job record persists the selected frame IDs and options, plus completed and failed frame checkpoints. On startup, queued or interrupted jobs are re-enqueued; completed frames are skipped and failed frames are retried. Credentials are not copied into job input records. Existing SQLite databases receive additive resume columns.

## Phased router split

Keep the next extractions bounded to cohesive route families:

1. **Production jobs (completed in this phase):** keep HTTP validation and response mapping in the route; move job creation, execution, persistence, cancellation checkpoints, and restart recovery to the production-job service.
2. **Storyboard and animatics:** extract frame/image/video orchestration behind a service after defining shared request/response types and verifying that synchronous and queued workflows retain equivalent behavior.
3. **Projects and scripts:** separate project lifecycle, uploads, script versioning, and exports only after the existing path-containment and optimistic-locking tests are available at the router boundary.
4. **Provider and security configuration:** centralize provider construction and configuration routes after credential merge, encryption, Host, CORS, and session-token behavior is covered by route tests.
5. **Exports and knowledge base:** separate export and knowledge routes last, retaining streamed-file cleanup, input limits, and provenance controls.

## Guardrails

- Keep `main.py` as the composition root; avoid a one-step rewrite of all routes.
- Move one route family per change and preserve endpoint paths, schemas, and status codes.
- Put shared behavior in a service only when callers actually share it; avoid forwarding wrappers and duplicate implementations.
- Keep database sessions owned and closed within the service operation that opens them.
- Add route-level regression tests before moving each family and keep security checks at the request boundary.
- Run the full isolated backend suite after each extraction; run frontend typecheck, tests, and build when a response contract changes.

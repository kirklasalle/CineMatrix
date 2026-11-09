Sora Video Cost & Ops Guidance

Summary
- Use sora-2 for fast prototyping; switch to sora-2-pro for final renders (1080p production quality).
- Higher resolution and longer durations materially increase render time and cost.

Recommendations
- Iteration phase: 8s clips, 720p, model=sora-2.
- Final renders: model=sora-2-pro, 1080p (1920x1080) or vertical 1080x1920 if needed.
- Store generated MP4s in long-term object storage immediately (download links are short-lived).

Monitoring
- Track: job id, prompt, model, size, seconds, created_at, completed_at, cost estimate.
- Set cost alerts for high-resolution / long-duration renders.

Scheduling
- Prefer on-demand renders for user-facing flows; use batch API for nightly large renders.

Safety
- Validate prompts and input images locally to catch likely rejections before sending to API.

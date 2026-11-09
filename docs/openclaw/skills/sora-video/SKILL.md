---
name: sora-video
description: Sora video-generation skill — end-to-end support for creating, polling, downloading, and managing Sora (OpenAI) video jobs. Includes test harness, webhook handler, prompt-tuning helper, cost & ops guidance, and documentation for safe production use. Triggered when working with Sora video creation, integration, or prompt engineering.
---

# Sora Video Skill

Purpose
- Provide a reproducible, auditable, and production-ready integration to OpenAI's Sora video API.
- Bundle scripts that implement a minimal test harness, webhook handler, prompt tuner, and cost/operations checklist.

Included resources
- scripts/test_harness.js — minimal Node.js harness to create a video job, poll status, and download MP4.
- scripts/webhook_server.js — example Express webhook receiver and verifier for video.completed/video.failed events.
- scripts/prompt_tuner.py — simple Python prompt iteration helper (log and save candidate prompts and metadata).
- references/costs.md — operational guidance and cost/latency considerations.
- references/usage_examples.md — curated prompting examples and best-practices.
- Library/Sora_Video_Research.md — full research notes and findings saved to the Library.

How to use
1. Populate environment: set OPENAI_API_KEY in your environment.
2. Run the test harness: `node scripts/test_harness.js --prompt "Your prompt here"` (creates job and downloads result to artifacts/).
3. Start webhook server (for production): `node scripts/webhook_server.js` and configure OpenAI project webhook URL.
4. Use the prompt tuner to iterate prompts and record best outputs for final render with sora-2-pro.

Security & safe defaults
- The skill enforces policy guidance from Sora docs: no real people, copyrighted characters, or copyrighted music.
- Scripts are intentionally minimal and expect the operator to provide API keys securely.

Notes for maintainers
- Keep prompt examples and tuned prompts in references/prompt_archive.md for reproducibility.
- When packaging for production, add monitoring, retries, and cost-alerting to the deployment.

If you want I can package this skill and run the test harness (requires OPENAI_API_KEY).
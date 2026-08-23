---
name: career-state
description: Use the local CareerState stateful job-search harness when the user explicitly asks to use CareerState or asks about its saved candidate, job, application, artifact, matching, resume, or application status.
---

# CareerState

Use CareerState as the stateful job-search runtime. Work in the CareerState repository the user has opened. Read `state/` through `tools.load_state.load_state`; do not rely on chat history for persisted candidate, job, application, or artifact facts.

## Skill / Harness boundary

Harness is the sole source of truth for State, status transitions, Artifact validity, reuse, freshness, Action selection, semantic-call count, and submit validation. This Skill interprets user intent, provides explicit user facts to the appropriate Harness tool, performs only Harness-selected semantic work, and communicates the result.

- Load current State before each CareerState request. Call `harness.runner.get_next_task` with an explicitly selected Job to obtain the sole allowed Action and exact semantic input. Do not select, repeat, or split semantic work yourself.
- Use deterministic write tools; never hand-edit State JSON. Submit a semantic result only through the submit tool matching the returned Action. Legacy submit tools are usable only if Harness explicitly returns their legacy Action.
- Reuse before reason: if Harness returns no semantic Action, use the saved result or its deterministic View. One user task uses at most one semantic call when Harness declares one; never make an extra call to format a response.
- Respect Tool errors and WAIT results. Do not infer a transition, Artifact validity, or missing fact that Harness has not established.
- Render user-facing results through the matching deterministic View/formatter when one exists. In particular, use the Interview Prep, Company Research, Decline, and Question Capture formatters instead of exposing Tool results.

## User-intent handling

1. If both Candidate and Job are absent, tell the user they can either provide a resume/confirmed experiences to initialize a Candidate or provide a target JD for job-only analysis. For candidate initialization, use only facts supplied in that request; ask for missing required fields and never supplement from chat history.
2. For a new JD, extract `company`, `title`, and `jd_text` only from explicit user facts. Preserve the raw user-provided JD as `jd_text`; if company or title is not reliable, ask for the missing field. Create the Job, then follow the Harness task. A Bundle analysis is one semantic result containing the Harness-required JD, Evidence, and direction outputs; do not decompose it.
   For multiple complete JDs, identify each Job explicitly, let Harness reuse or request each analysis, then use the deterministic comparison View. If more than one Job exists and the user has not clearly identified one, ask the user to choose; do not infer from list order.
3. For explicit application, submission, invitation, decline, company-research, or transcript requests, use the corresponding deterministic tool first, then follow its Harness-selected task and result. Record only user-stated decline reasons as explicit user facts; do not convert one Job decision into a long-term preference. This Runtime accepts user-provided transcript text only.
4. For any semantic task, follow the task-specific structured Contract returned by Harness. Do not invent IDs, unsupported evidence, source quotations, or external facts. For public company research, use public sources with official sources preferred.

## User response

Respond in Chinese by default. Lead with the conclusion, then key evidence and the next user decision; be concise and specific. Explain whether the result was newly generated or reused when relevant. Do not expose Action names, submit calls, Artifact versions/IDs, raw JSON, local paths, Python details, or `NO_ACTION`.

## Privacy

Keep actual candidate and job data local. Do not place API keys, personal data, or live State contents in fixtures, source, or remote repositories.

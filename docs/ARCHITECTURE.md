# Architecture

```text
Codex → CareerState Skill → Harness → Codex semantic execution → Submit Tool → Validator → State / Artifact
```

- **State** is local JSON for the candidate, jobs, applications, and artifacts.
- Runtime State JSON is local-only and Git-ignored. Fixtures and demo data are not runtime State.
- **Schema** is the Python dataclass contract that validates domain data.
- **Codex semantic execution** performs the selected JD Analysis, Evidence Match, or Resume Suggestions task. Python mock modules are retained only for the offline demo.
- **Evidence Grounding Validator** deterministically confirms Evidence Match coverage, references, Missing behavior, and job consistency after schema validation.
- **Resume Traceability Validator** confirms suggestion references, cross-experience consistency, and that Missing/Unsupported requirements are not targets. It intentionally does not claim to prove natural-language factual accuracy.
- **Submit Tool** validates a Codex structured result, records exact input versions, and saves its Artifact only on success.
- **create_candidate Tool** validates and creates the local Candidate profile once; it refuses to overwrite an existing profile.
- **Artifact** stores a skill output plus only its actual input-version dependencies: JD Analysis uses `job_version`; Evidence Match additionally uses `candidate_version` and `jd_analysis_version`; Resume Suggestions uses both `jd_analysis_version` and `evidence_match_version`.
- **Artifact Consistency** requires direct upstream artifacts to describe the same input-version chain. A Resume Suggestion may use an Evidence Match only when that match depends on the selected current JD Analysis version.
- **Harness** uses explicit rules to decide the next action; it never asks an LLM to plan.
- Harness operations accept an explicit `job_id`. With multiple Jobs and no selected ID, the Router waits for user selection instead of using list order.
- **CareerState Skill** is the Codex natural-language entry point. It maps user intent to the existing Harness and Tools; it does not duplicate their rules.

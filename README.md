# CareerState

CareerState is a local-file, stateful job-search harness for Codex. Its normal loop is: state → harness action → Codex semantic execution → validated submit tool → artifact → state.

## Codex Skill

The canonical Codex Skill source is [`skill/SKILL.md`](skill/SKILL.md). Install that file into Codex's local Skill directory, restart or open a new Codex task, then say “请使用 CareerState” (or use `$career-state`). The Skill reads local State first and routes changes through the existing Harness and Tools.

`state/` is reserved for local runtime data and its JSON files are ignored by Git. Demo candidates live in `eval/fixtures/`; when no local Candidate profile exists, CareerState stops before Evidence Match or Resume Suggestions and reports that the profile has not been initialized.

On an empty State, CareerState offers two valid entry points: provide a resume or confirmed experience facts to initialize a Candidate through `create_candidate`, or provide a Job JD to start job-only analysis. Candidate creation only saves facts explicitly supplied in that initialization request.

For a new JD, the Codex Skill uses only explicitly supplied company, title, and raw JD text. If company or title is unclear it asks before creating a Job. Harness calls accept an explicit `job_id`; when multiple saved Jobs exist and none is identified, CareerState asks the user to choose rather than processing the first Job.

Install dependencies with `python -m pip install -e .`. The normal Codex Runtime requires no `OPENAI_API_KEY`: `get_next_task(...)` returns the Harness-selected action and inputs, and Codex submits its structured result through `submit_jd_analysis`, `submit_evidence_match`, or `submit_resume_suggestions`. Evidence Match is grounding-validated and Resume Suggestions is traceability-validated before either can be saved. Run the offline mock demo with `python examples/v0_demo.py` and tests with `python -m pytest`.

V0 deliberately includes no LLM integration, web UI, database, RAG, or automatic applications.

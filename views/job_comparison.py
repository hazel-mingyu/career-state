"""Deterministic comparison of independently valid Job Decisions."""
from harness.router import _current_jd, _valid_evidence


def build_job_comparison_view(state: dict, job_ids: list[str] | None = None) -> dict:
    candidate = state.get("candidate")
    selected = set(job_ids) if job_ids else {job["job_id"] for job in state["jobs"]}
    rows = []
    for job in state["jobs"]:
        if job["job_id"] not in selected or not candidate:
            continue
        jd = _current_jd(state["artifacts"], job)
        evidence = next((item for item in state["artifacts"] if _valid_evidence(item, candidate, job, state["artifacts"])), None)
        if not jd or not evidence:
            continue
        fit = next((item for item in state["artifacts"] if item["artifact_type"] == "fit_decision" and item["job_id"] == job["job_id"] and item["input_refs"].get("jd_analysis_version") == jd["version"] and item["input_refs"].get("evidence_match_version") == evidence["version"]), None)
        if not fit:
            continue
        requirement = {item["requirement_id"]: item["description"] for item in jd["content"]["requirements"]}
        matches = evidence["content"]["matches"]
        rows.append({"job_id": job["job_id"], "company": job["company"], "role": job["title"], "match_score": fit["content"]["match_score"], "apply_score": fit["content"]["apply_score"], "recommendation": fit["content"]["recommendation"], "top_strengths": [requirement[m["requirement_id"]] for m in matches if m["status"] == "Strong"], "critical_gaps": [requirement[m["requirement_id"]] for m in matches if m["status"] in {"Missing", "Unsupported"}]})
    rows.sort(key=lambda row: (-row["apply_score"], -row["match_score"], row["job_id"]))
    for index, row in enumerate(rows, 1): row["rank"] = index
    return {"jobs": rows, "ranking": [row["job_id"] for row in rows]}


def format_job_comparison(view: dict) -> str:
    lines = ["岗位横向比较", "| 排名 | 公司 / 岗位 | 匹配度 | 建议投递度 | 当前判断 |", "| --: | --- | --: | --: | --- |"]
    labels = {"apply": "优先投递", "consider": "审慎投递", "not_priority": "暂不优先"}
    for row in view["jobs"]:
        lines.append(f"| {row['rank']} | {row['company']} / {row['role']} | {row['match_score']} | {row['apply_score']} | {labels[row['recommendation']]} |")
        lines.extend([f"{row['company']}：核心优势：{'；'.join(row['top_strengths']) or '无'}。主要缺口：{'；'.join(row['critical_gaps']) or '无'}。"])
    if view["jobs"]:
        first, second = view["jobs"][0], view["jobs"][1] if len(view["jobs"]) > 1 else None
        close = second and abs(first["apply_score"] - second["apply_score"]) <= 5
        lines.append("排名前两位差距很小，应结合个人实际时间安排处理。" if close else "如果当前只能优先处理一个岗位，优先关注排名最高的岗位。")
    return "\n".join(lines)

"""Deterministic user-facing projection of a completed Analyze Job Bundle."""
from harness.router import _current_jd, _valid_evidence, select_job


def format_job_decision(state: dict, job_id: str | None = None) -> str:
    job = select_job(state, job_id)
    if job is None:
        raise ValueError("A Job must be explicitly selected")
    jd = _current_jd(state["artifacts"], job)
    candidate = state.get("candidate")
    evidence = next((item for item in state["artifacts"] if candidate and _valid_evidence(item, candidate, job, state["artifacts"])), None)
    if not jd or not evidence:
        raise ValueError("A valid JD Analysis and Evidence Match are required")
    fit = next((item for item in state["artifacts"] if item["artifact_type"] == "fit_decision" and item["job_id"] == job["job_id"] and item["input_refs"].get("jd_analysis_version") == jd["version"] and item["input_refs"].get("evidence_match_version") == evidence["version"]), None)
    if not fit:
        raise ValueError("A valid Fit Decision is required")
    requirements = {item["requirement_id"]: item["description"] for item in jd["content"]["requirements"]}
    grouped = {status: [] for status in ("Strong", "Partial", "Missing", "Unsupported")}
    requirement_by_id = {item["requirement_id"]: item for item in jd["content"]["requirements"]}
    for match in evidence["content"]["matches"]:
        grouped[match["status"]].append(requirements[match["requirement_id"]])
    score = fit["content"]
    recommendation = {"apply": "建议优先投递", "consider": "建议审慎投递", "not_priority": "建议暂不优先"}[score["recommendation"]]
    timely = [requirements[item["requirement_id"]] for item in evidence["content"]["matches"] if item["status"] in {"Missing", "Unsupported"} and requirement_by_id[item["requirement_id"]]["category"] in {"credential", "availability"}]
    real_gaps = [requirements[item["requirement_id"]] for item in evidence["content"]["matches"] if item["status"] in {"Missing", "Unsupported"} and requirement_by_id[item["requirement_id"]]["category"] not in {"credential", "availability"}]
    lines = [
        f"{job['company']}｜{job['title']}",
        "岗位核心要求：" + "；".join(requirements.values()),
        f"简历匹配度：{score['match_score']} 分", f"建议投递度：{score['apply_score']} 分", f"明确投递建议：{recommendation}",
        "强匹配：" + ("；".join(grouped['Strong']) or "无"),
        "部分匹配：" + ("；".join(grouped['Partial']) or "无"),
        "主要缺口：" + ("；".join(grouped['Missing'] + grouped['Unsupported']) or "无"),
        "核心优势：" + ("；".join(grouped['Strong']) or "暂无已确认强匹配"),
    ]
    if timely:
        lines.append("需要及时补充确认：" + "；".join(timely))
    if real_gaps:
        lines.append("不能通过简历包装伪造的真实能力缺口：" + "；".join(real_gaps))
    if score["direction_fit"] == "unknown":
        lines.append("当前未设置明确目标方向，本次建议投递度未纳入方向契合度。")
    else:
        labels = {"aligned": "一致", "partial": "部分一致", "mismatched": "不一致", "unknown": "暂无法判断"}
        lines.append(f"目标方向匹配：{labels.get(score.get('direction_alignment', 'unknown'))}。{score.get('direction_alignment_rationale', '')}")
    lines.append("建议原因：评分由现有证据、核心要求准备度及硬条件规则确定，不以简历措辞替代真实能力。")
    return "\n".join(lines)

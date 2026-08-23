from harness.router import _current_jd, _valid_evidence, _valid_resume, select_job


def format_application_prep(state: dict, job_id: str) -> str:
    job = select_job(state, job_id); candidate = state["candidate"]
    application = next(item for item in state["applications"] if item["job_id"] == job_id)
    jd = _current_jd(state["artifacts"], job)
    evidence = next(item for item in state["artifacts"] if _valid_evidence(item, candidate, job, state["artifacts"]))
    resume = next(item for item in state["artifacts"] if _valid_resume(item, candidate, job, application, state["artifacts"]))
    requirements = {item["requirement_id"]: item["description"] for item in jd["content"]["requirements"]}
    evidence_by_id = {item["evidence_id"]: item["statement"] for item in candidate["evidence"]}
    gaps = [requirements[m["requirement_id"]] for m in evidence["content"]["matches"] if m["status"] in {"Missing", "Unsupported"}]
    lines = ["结果", f"投递准备｜{job['company']} {job['title']}", "当前状态：准备投递", "", "洞察"]
    for index, item in enumerate(resume["content"]["suggestions"], 1):
        lines.append(f"{index}. {item['suggested_text']}（对应：{'；'.join(requirements[r] for r in item['target_requirement_ids'])}；证据：{'；'.join(evidence_by_id[e] for e in item['supporting_evidence_ids'])}）")
    if gaps: lines.append("不能通过简历包装伪造的真实能力缺口：" + "；".join(gaps))
    lines.extend(["", "行动", "按上述建议完成定向简历修改并核对硬条件后，再实际提交。"])
    return "\n".join(lines)

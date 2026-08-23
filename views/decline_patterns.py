"""Deterministic, read-only aggregation of distinct-job Decline records."""

from collections import defaultdict


def _topic(value: str) -> str:
    return " ".join(value.lower().split())


def build_decline_pattern_view(state: dict) -> dict:
    groups = defaultdict(list)
    for decline in state.get("declines", []):
        groups[(decline["reason_type"], _topic(decline["topic"]))].append(decline)

    patterns = []
    for (reason_type, topic), values in groups.items():
        jobs = sorted({item["job_id"] for item in values})
        count = len(jobs)
        status = "recurring_pattern" if count >= 3 else "suspected_pattern" if count == 2 else "observation"
        if reason_type in {"direction_mismatch", "user_preference"}:
            action = "search_direction"
        elif reason_type in {"capability_gap", "knowledge_gap"}:
            fits = {
                item["job_id"]: item["content"]
                for item in state.get("artifacts", [])
                if item.get("artifact_type") == "fit_decision"
            }
            support = [fits.get(job_id, {}) for job_id in jobs]
            aligned_apply = sum(
                item.get("direction_alignment", "unknown") == "aligned"
                and item.get("recommendation") == "apply"
                for item in support
            )
            mismatched = sum(item.get("direction_alignment", "unknown") == "mismatched" for item in support)
            # Two independently aligned, worthwhile jobs are the minimum evidence
            # for an ability recommendation; mismatched majority redirects search.
            action = "capability_building" if aligned_apply >= 2 else "search_direction" if mismatched > len(jobs) / 2 else "insufficient_evidence"
        elif reason_type == "hard_constraint":
            action = "search_filter"
        elif reason_type == "evidence_gap":
            action = "evidence_completion"
        else:
            action = "review"
        patterns.append(
            {
                "pattern_id": f"{reason_type}:{topic}",
                "pattern_type": reason_type,
                "topic": topic,
                "status": status,
                "occurrence_count": count,
                "supporting_decline_ids": [item.get("decline_id", item["job_id"]) for item in values],
                "supporting_job_ids": jobs,
                "confidence": "high" if count >= 3 else "medium" if count == 2 else "low",
                "recommendation_type": action,
                "sources": sorted({item["source"] for item in values}),
            }
        )

    return {"patterns": sorted(patterns, key=lambda item: (-item["occurrence_count"], item["pattern_id"]))}


def format_decline_patterns(view: dict) -> str:
    lines = ["近期不投岗位的重复问题"]
    labels = {
        "search_direction": "这些缺口主要来自方向不匹配岗位，建议调整筛选方向。",
        "capability_building": "已在多个方向一致且值得投递的岗位中重复出现，更像能力补充问题。",
        "insufficient_evidence": "当前缺少足够方向一致的岗位证据，暂不形成强能力建议。",
        "search_filter": "更像硬条件过滤问题，建议调整岗位过滤条件或确认个人约束。",
        "evidence_completion": "更像证据不足，建议补充 Candidate Evidence 或简历表达。",
        "review": "建议继续观察更多岗位。",
    }
    for item in view["patterns"]:
        lines.append(f"{item['topic']}：{item['occurrence_count']} 个不同岗位，{item['status']}。{labels[item['recommendation_type']]}")
    return "\n".join(lines)

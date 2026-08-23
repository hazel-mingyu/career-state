def format_decline_response(job: dict, decline: dict, gaps: list[str]) -> str:
    reason = decline["detail"] or ("；".join(gaps) if gaps else "当前岗位优先级较低")
    return f"结果\n已记录该岗位暂不投递。\n\n洞察\n主要原因：{reason}。该判断仅针对本岗位，未形成长期偏好。\n\n行动\n暂不继续投入该岗位；后续是否调整搜索方向需积累更多独立记录后再判断。"

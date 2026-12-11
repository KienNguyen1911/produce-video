"""Analyze CH01–CH03 in Antigravity and save one local report per channel.

Run via the Antigravity run_workflow tool with this file as ScriptPath.
"""

import json
from datetime import datetime, timezone
from pathlib import Path


WORKSPACE_ROOT = (
    Path(__file__).resolve().parents[2] if globals().get("__file__") else Path("D:/html-video")
)
REPORTS_ROOT = WORKSPACE_ROOT / "outputs" / "reports"

CHANNELS = [
    {
        "key": "ch01",
        "name": "CH01 Tâm lý học & Não bộ (ユングの眼鏡Jun)",
        "folder": "ch01-jp-psychology",
    },
    {
        "key": "ch02",
        "name": "CH02 Tài chính & Kinh tế JP (数字の余白)",
        "folder": "ch02-jp-finance",
    },
    {
        "key": "ch03",
        "name": "CH03 Tài liệu & Lịch sử JP (歴史の交差点)",
        "folder": "ch03-jp-documentary",
    },
]

VIDEO_DIAGNOSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "video_id": {"type": "string"},
        "series": {
            "type": "string",
            "description": "Series đã xác định từ hồ sơ tập. Để trống nếu chưa xác định.",
        },
        "age_hours": {"type": "number"},
        "growth_tier": {"type": "string"},
        "metric_meaning": {"type": "string"},
        "transcript_findings": {"type": "string"},
        "motion_pacing_findings": {"type": "string"},
        "experiment_updates": {"type": "array", "items": {"type": "string"}},
        "next_video_improvements": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Đề xuất kèm mốc hoặc số liệu cho video hay series đã xác định.",
        },
    },
    "required": [
        "video_id",
        "series",
        "growth_tier",
        "metric_meaning",
        "transcript_findings",
        "motion_pacing_findings",
        "experiment_updates",
        "next_video_improvements",
    ],
}


def build_channel_schema(channel_key):
    return {
        "type": "object",
        "properties": {
            "channel_key": {"type": "string", "enum": [channel_key]},
            "summary_vi": {"type": "string"},
            "video_diagnoses": {"type": "array", "items": VIDEO_DIAGNOSIS_SCHEMA},
        },
        "required": ["channel_key", "summary_vi", "video_diagnoses"],
    }


def build_channel_prompt(channel):
    channel_key = channel["key"]
    channel_root = (WORKSPACE_ROOT / "outputs" / channel["folder"]).as_posix()
    reports_root = REPORTS_ROOT.as_posix()
    return f"""Phân tích YouTube cho {channel['name']}, mã kênh {channel_key}.
Phiên này phân tích dữ liệu và trả kết quả theo schema. Chỉ sử dụng thao tác đọc.
Mọi thay đổi trên Studio, file sản xuất, lịch, skill và tài liệu quy tắc thuộc công việc riêng.

1. Đọc snapshot đúng kênh tại {reports_root}/daily_snapshots.jsonl
   và CHANNEL_PLAN.md trong {channel_root} nếu có. Dùng hồ sơ tập, tài liệu
   series đã duyệt và ảnh analytics của video đang xét. Nếu dùng phần EXPERIMENTS
   cũ trong {reports_root}/KNOWLEDGE_BASE.md, chỉ đọc thử nghiệm khớp kênh và video.
   Ghi ngày dữ liệu và giới hạn nếu thiếu nguồn hoặc số liệu chưa đủ. Dùng danh sách
   video rỗng nếu chưa xác định được video nào từ dữ liệu hiện có.
2. Đọc CTR, thời lượng xem, retention và nguồn truy cập theo tuổi video, cỡ mẫu
   và mục tiêu đã duyệt của đúng series. Khi chưa có mục tiêu, mô tả số liệu và
   giới hạn. Dùng các nhãn Đang phát triển tốt, Đang chững, Kém phát triển
   hoặc Chưa đủ dữ liệu khi phù hợp với số liệu.
3. Nếu có điểm rơi đáng xem, đối chiếu mốc đó với transcript hoặc lời dẫn và
   bản dựng, storyboard hay timeline thực tế của tập. Nhận xét theo cách kể
   của series. Ghi rõ giả thuyết nếu dữ liệu chỉ cho thấy tương quan.
4. Với thử nghiệm đã có, ghi Before, After và đề xuất KEEP, REVERT, ITERATE
   hoặc TESTING theo tiêu chí của thử nghiệm. Ghi rõ mục còn thiếu để kết luận.
5. Đưa đề xuất vào next_video_improvements cùng căn cứ và phạm vi áp dụng.
   Ghi tên series từ hồ sơ nếu xác định được. Khi chưa xác định series, để trống
   tên series và giới hạn đề xuất vào video đang xét.
"""


phase("Phân tích YouTube theo kênh")
channel_results = await parallel(
    CHANNELS,
    lambda channel: agent(
        prompt=build_channel_prompt(channel),
        schema=build_channel_schema(channel["key"]),
        role=f"{channel['key'].upper()} YouTube Analyst",
    ),
)

results_by_channel = {report["channel_key"]: report for report in channel_results}
expected_channels = {channel["key"] for channel in CHANNELS}
if len(channel_results) != len(CHANNELS) or results_by_channel.keys() != expected_channels:
    raise ValueError("Expected exactly one report for each configured channel.")

phase("Lưu báo cáo riêng từng kênh")
run_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%S.%fZ")
for channel in CHANNELS:
    channel_key = channel["key"]
    report = results_by_channel[channel_key]
    report_path = REPORTS_ROOT / "channel-reviews" / channel_key / f"{run_timestamp}.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    log(f"[{channel_key.upper()}] {report_path.as_posix()}")
    print(f"[{channel_key.upper()}] {report['summary_vi']}")

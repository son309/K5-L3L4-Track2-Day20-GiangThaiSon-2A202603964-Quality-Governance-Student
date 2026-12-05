"""S13: xuất kết quả chất lượng thành metric Prometheus (Track 5 / Module 6: Prometheus + Grafana).

Job batch không sống đủ lâu để Prometheus scrape, nên mẫu chuẩn là đẩy lên Pushgateway
rồi Prometheus scrape Pushgateway với honor_labels: true. Bài này viết định dạng text exposition
bằng tay để hiểu nó; khi làm thật có thể dùng prometheus-client (CollectorRegistry + push_to_gateway).
"""

from math import isfinite
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from lib.clock import parse_utc

ACTION_LEVEL = {"PASS": 0, "WARN": 1, "QUARANTINE": 2, "HOLD": 3}


def render_metrics(rules: list, batch_action: str, finished_at: str) -> str:
    """Nhận kết quả luật [{"rule_id", "dimension", "pass_rate" (0–100 hoặc None), "eligible_count"}],
    hành động của batch (PASS/WARN/QUARANTINE/HOLD) và mốc kết thúc UTC "...Z".
    Trả văn bản text exposition 0.0.4, mỗi họ metric có dòng # HELP và # TYPE gauge:
    - n20_quality_rule_pass_ratio{dimension,rule_id}: pass_rate / 100, làm tròn 4 chữ số.
      Luật có pass_rate None (không có hàng đủ điều kiện) thì bỏ qua, không phát NaN.
    - n20_quality_rule_eligible_rows{dimension,rule_id}: eligible_count (mọi luật).
    - n20_quality_batch_action_level: theo ACTION_LEVEL.
    - n20_quality_last_success_timestamp_seconds: epoch giây của finished_at, chỉ khi batch PASS hoặc WARN.
    Nhãn sắp theo tên; giá trị nhãn thoát \\ thành \\\\, " thành \\" và xuống dòng thành \\n.
    Mẫu trong cùng họ sắp theo rule_id. Văn bản kết thúc bằng một ký tự xuống dòng.
    """
    def escape(value):
        return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")

    def labels(rule):
        return '{dimension="' + escape(rule["dimension"]) + '",rule_id="' + escape(rule["rule_id"]) + '"}'

    families = [("n20_quality_rule_pass_ratio", "Fraction of eligible units passing the rule", []),
                ("n20_quality_rule_eligible_rows", "Number of eligible units", []),
                ("n20_quality_batch_action_level", "Batch action severity", [str(ACTION_LEVEL[batch_action])])]
    for rule in sorted(rules, key=lambda row: row["rule_id"]):
        if rule["pass_rate"] is not None:
            ratio = rule["pass_rate"] / 100
            if not isfinite(ratio) or not 0 <= ratio <= 1:
                raise ValueError("Tỷ lệ chất lượng cần thuộc [0, 100]")
            families[0][2].append(labels(rule) + " " + str(round(ratio, 4)))
        eligible = rule["eligible_count"]
        if not isfinite(eligible) or eligible < 0:
            raise ValueError("Số đơn vị đủ điều kiện phải hữu hạn không âm")
        families[1][2].append(labels(rule) + " " + str(eligible))
    if batch_action in {"PASS", "WARN"}:
        families.append(("n20_quality_last_success_timestamp_seconds", "Last successful batch time", [
            str(parse_utc(finished_at).timestamp())]))
    lines = []
    for name, help_text, samples in families:
        lines.extend([f"# HELP {name} {help_text}", f"# TYPE {name} gauge"])
        lines.extend(name + sample if sample.startswith("{") else name + " " + sample for sample in samples)
    return "\n".join(lines) + "\n"


def push_metrics(text: str, gateway_url: str, job: str = "n20_quality") -> int:
    """Tùy chọn, cần Pushgateway (compose profile obs). Gửi PUT {gateway_url}/metrics/job/{job}
    với Content-Type "text/plain; version=0.0.4". Trả mã HTTP. Chỉ chạy với địa chỉ 127.0.0.1.
    """
    if urlsplit(gateway_url).hostname != "127.0.0.1":
        raise ValueError("Pushgateway phải ở 127.0.0.1")
    url = gateway_url.rstrip("/") + "/metrics/job/" + quote(job, safe="")
    request = Request(url, data=text.encode("utf-8"), method="PUT",
                      headers={"Content-Type": "text/plain; version=0.0.4"})
    with urlopen(request, timeout=15) as response:
        return response.status

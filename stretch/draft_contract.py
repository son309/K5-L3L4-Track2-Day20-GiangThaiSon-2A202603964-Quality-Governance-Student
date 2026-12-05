import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.contracts import load_contract
from lib.io import canonical, read_jsonl, write_json, write_text
from lib.llm import draft
from lib.paths import CONTRACTS, DATA, RESULTS
from stretch.draft_review import review


def run(out):
    """Nhận thư mục results cần ghi bản nháp, đối chiếu và usage.
    Trả danh sách vấn đề từ bản nháp so với hợp đồng chuẩn.
    Xử lý YAML sai hoặc YAML bọc trong code fence. Mặc định mock.
    Mẫu tối đa 50 lần nhận cho bản nháp mock có 4 sai lệch.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và B-M1 s97.
    """
    out = Path(out)
    # Exclude customer identifiers and free text from the model prompt.
    fields = {"status", "amount_vnd", "currency"}
    samples = [{key: value for key, value in raw.get("after", {}).items() if key in fields}
               for raw in read_jsonl(DATA / "integration/order_events.jsonl")[:50] if isinstance(raw, dict)]
    messages = [{"role": "system", "content": "Draft an ODCS v3.2.0 DataContract in YAML. "
                 "Include schema properties, primary keys, required flags, enums and classification. "
                 "This is a draft for human review, never an approved contract."},
                {"role": "user", "content": "Synthetic order samples: " + canonical(samples)}]
    reply = draft(messages, out)
    text = reply.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
    write_text(out / "stretch/draft.odcs.yaml", text + "\n")
    try:
        document = yaml.safe_load(text)
        issues = review(document, load_contract(CONTRACTS / "orders.odcs.yaml"),
                        load_contract(CONTRACTS / "customers.odcs.yaml"))
    except (yaml.YAMLError, TypeError, KeyError, IndexError, AttributeError):
        issues = ["INVALID_DRAFT"]
    write_json(out / "stretch/draft_review.json", {"issues": issues, "sample_count": len(samples)})
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="So bản nháp ODCS với hợp đồng chuẩn")
    parser.add_argument("--out", type=Path, default=RESULTS)
    print("\n".join(run(parser.parse_args().out)))

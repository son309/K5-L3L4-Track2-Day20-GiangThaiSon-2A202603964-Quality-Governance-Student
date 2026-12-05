import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import duckdb
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.harness import ci_matrix
from lib.io import read_jsonl, read_yaml, write_json
from lib.paths import CONTRACTS, FIXTURES, RESULTS, ROOT, SCHEMAS


def run(out):
    """Nhận thư mục đích cho JUnit và JSON parity.
    Trả danh sách kết quả DCC và core theo ca, đồng thời ghi out/dcc_parity.json dạng
    {"cases": [{"case", "core", "breaking_exit", "ci_exit", ...}], "explanation": "..."}.
    Báo lỗi rõ nếu thiếu CLI. Ghi kết quả CLI kể cả khi phát hiện breaking.
    Ghi 3 ca đối chiếu cho 1 minor và 2 major.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s38–s44.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    uv = shutil.which("uv") or str(Path(sys.executable).parent / ("uv.exe" if os.name == "nt" else "uv"))
    if not Path(uv).is_file():
        raise RuntimeError("Cần uv để chạy datacontract-cli 1.2.12 trong môi trường riêng")
    command = [uv, "tool", "run", "--python", "3.12", "--from",
               "datacontract-cli[duckdb]==1.2.12", "datacontract"]
    core = ci_matrix(out / "core")
    cases = []
    (ROOT / ".work").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ROOT / ".work", prefix="dcc-") as folder:
        folder = Path(folder)
        database = folder / "orders.duckdb"
        # DCC has its own DuckDB version; use an explicitly compatible storage format.
        con = duckdb.connect(str(database), config={"storage_compatibility_version": "v1.4.0"})
        try:
            rows = read_jsonl(FIXTURES / "cp3/orders_v2.jsonl")
            con.execute("CREATE TABLE orders(order_id VARCHAR PRIMARY KEY, customer_id VARCHAR, "
                        "order_status VARCHAR, amount_vnd INTEGER, currency VARCHAR)")
            con.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", [
                [row[name] for name in ("order_id", "customer_id", "order_status", "amount_vnd", "currency")]
                for row in rows])
        finally:
            con.close()
        for name, candidate in (("minor_rename", "minor_rename.odcs.yaml"),
                                ("major_unapproved", "major.odcs.yaml"),
                                ("major_approved", "major.odcs.yaml")):
            proposed = FIXTURES / "cp3" / candidate
            breaking = subprocess.run(command + ["breaking", str(CONTRACTS / "orders.odcs.yaml"),
                                                 str(proposed), "--output-format", "json"],
                                      capture_output=True, text=True, encoding="utf-8", timeout=120)
            document = read_yaml(proposed)
            document["servers"][0]["database"] = database.as_posix()
            temporary_contract = folder / f"{name}.odcs.yaml"
            temporary_contract.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
            junit = out / f"dcc_{name}.xml"
            ci = subprocess.run(command + ["ci", str(temporary_contract), "--server", "lab",
                                           "--json-schema", str(SCHEMAS / "odcs-3.2.0.json"),
                                           "--output-format", "junit", "--output", str(junit)],
                                capture_output=True, text=True, encoding="utf-8", timeout=120)
            if not junit.is_file() or breaking.returncode not in (0, 1) or ci.returncode not in (0, 1):
                raise RuntimeError("DCC không tạo được bằng chứng: " + ci.stderr[-1500:])
            cases.append({"case": name, "core": core[name].decision,
                          "breaking_exit": breaking.returncode, "ci_exit": ci.returncode,
                          "junit": junit.name, "breaking_output": breaking.stdout.strip()})
    write_json(out / "dcc_parity.json", {
        "cases": cases,
        "explanation": "DCC kiểm tương thích cấu trúc và schema của fixture. Core còn yêu cầu semver, "
                       "registry phê duyệt đủ consumer gắn đúng SHA-256 và migration. "
                       "Một candidate có schema hợp lệ vẫn bị core BLOCK nếu thiếu các điều kiện đó."})
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy so chéo datacontract-cli")
    parser.add_argument("--out", type=Path, default=RESULTS / "stretch")
    run(parser.parse_args().out)

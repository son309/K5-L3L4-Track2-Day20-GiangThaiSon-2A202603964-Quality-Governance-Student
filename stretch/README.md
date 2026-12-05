# Phần mở rộng

Đã triển khai S1–S14. Đã kiểm GX, DCC, OPA, MLflow SQLite và các phép kiểm offline.
S4 chưa xác nhận với Marquez: Docker daemon ngừng phản hồi khi thử khởi động; cũng chưa kiểm Pushgateway/Prometheus và Airflow thật.
Cách kiểm và tính điểm ở [STRETCH](../docs/STRETCH.md). Bonus do giảng viên xác nhận, không nằm trong điểm D công khai.

| Mã | Lệnh hoặc điểm vào | Bằng chứng |
|---|---|---|
| S1 | `uv sync --locked --extra gx`, sau đó `python -m pytest tests/stretch/test_s1_gx.py` | GX Checkpoint so với Q03–Q05 |
| S2 | `python stretch/dcc_parity.py` | `results/stretch/dcc_parity.json` và ba tệp JUnit |
| S3 | `opa test policy/`, sau đó `python -m pytest tests/stretch/test_s3_opa_parity.py` | Quyết định Rego khớp PDP Python |
| S4 | `python run.py up`, `python stretch/replay_lineage.py`, `python run.py down` | `results/stretch/marquez_jobs.json` |
| S5 | `python stretch/draft_contract.py` | Báo cáo bốn lỗi và log chi phí chế độ mock |
| S6 | `volume.volume_check`, `freshness_check`, `baseline_band`, `distribution_check`, `slo_check` | Năm tín hiệu quan sát Ch5: volume, freshness, dải nền, phân phối và SLO |
| S7 | `training_gate.check_training` | ID feature đến sau giờ dự báo và đơn trùng split |
| S8 | `python stretch/erasure.py` | Kế hoạch xoá theo tài sản dẫn xuất |
| S9 | `unit_drift.classify_unit_change`, `unit_drift.unit_drift_check` | Đổi đơn vị major và tỷ lệ trung vị |
| S10 | `escalation.validate_raci`, `escalation.escalation_decision` | Một A, người quyết định và hạn phản hồi |
| S11 | `orchestrated_lineage.dag_run_events`, `derive_task_graph` | Sự kiện DAG/task có ParentRunFacet và đồ thị task |
| S12 | `training_lineage.training_run_record`, `training_event`, `log_to_mlflow` | Tag `lineage.*`, dataset input và facet `mlflow` |
| S13 | `quality_metrics.render_metrics`, `push_metrics` | Text exposition Prometheus, tùy chọn Pushgateway |
| S14 | `retention.contract_retention_days`, `retention_plan`, `dsar_deadlines` | Kế hoạch retention và hạn DSAR |

`ol_facets.py` là helper có sẵn để kiểm facet parent và jobType theo schema đã vendor.

## Tái tạo trên Windows

Trong PowerShell, dùng `.venv/Scripts/python.exe` sau khi `uv sync --locked --extra gx --extra obs`.
Để tránh quyền Temp Windows, đặt `$env:PYTEST_ADDOPTS = '--basetemp=.work/pytest-local -p no:cacheprovider'`.
Chạy `python run.py all`, `python stretch/dcc_parity.py`, `python stretch/draft_contract.py`, `python stretch/erasure.py`.
Với OPA, đặt `LAB_OPA_BIN` tới binary đã đối chiếu checksum rồi chạy `opa test policy/` và test parity S3.
Lượt kiểm dùng OPA Windows 1.23.0, SHA-256 `ceac79fc9f9ee73a27429e8f291f8841d6638768db2e93be2bab277f5fdfaf1c`.

Khối Python sau sinh bằng chứng từ fixture và hàm đã triển khai. Có thể lưu tạm trong `.work/` và chạy với repo trong PYTHONPATH.

```python
from dataclasses import asdict, replace
from pathlib import Path
import json, os, subprocess
from lib.fixtures import cp2, cp5
from lib.io import read_json, write_json, write_jsonl, write_text
from lib.paths import FIXTURES, ROOT, RESULTS
from lab_api import decide
from stretch.gx_suite import check
from stretch.volume import volume_check, freshness_check, baseline_band, distribution_check, slo_check
from stretch.training_gate import check_training
from stretch.unit_drift import classify_unit_change, unit_drift_check
from stretch.escalation import validate_raci, escalation_decision
from stretch.orchestrated_lineage import dag_run_events, derive_task_graph
from stretch.training_lineage import training_run_record, training_event, log_to_mlflow
from stretch.quality_metrics import render_metrics
from stretch.retention import contract_retention_days, retention_plan, dsar_deadlines
from stretch.ol_facets import validate_full

out = RESULTS / 'stretch'
raw, _ = cp2('replay')
row = raw[0]['after'] | {'source_seq': raw[0]['source']['source_seq']}
write_json(out/'gx_parity.json', {'clean': check([row]), 'duplicate': check([row, row]),
    'invalid': check([row | {'customer_id': ' ', 'amount_vnd': -1, 'status': 'unknown'}])})
s = read_json(FIXTURES/'s6/signals.json')
write_json(out/'observability.json', {
    'volume': volume_check(1000, s['volume']['observed']),
    'freshness': freshness_check(**s['freshness']),
    'baseline': baseline_band(s['volume']['history'], s['volume']['observed']),
    'distribution': distribution_check(s['distribution']['history'], s['distribution']['observed']),
    'slo': slo_check(**s['slo'])})
t = {'order_id': 'O-1', 'feature_id': 'late', 'split': 'train',
     'available_at': '2026-12-03T02:00:01Z', 'prediction_at': '2026-12-03T02:00:00Z'}
write_json(out/'training_gate.json', check_training([t, t | {'split': 'test', 'feature_id': 'ok',
    'available_at': t['prediction_at']}]))
u = read_json(FIXTURES/'s9/contracts.json')
write_json(out/'unit_drift.json', {'changes': classify_unit_change(u['base'], u['candidate']),
    'runtime': unit_drift_check(u['baseline_values'], u['observed_values'])})
c = read_json(FIXTURES/'s10/charter.json')
write_json(out/'escalation.json', {'raci': validate_raci(c['change_raci']),
    'incident': escalation_decision(c['incident'], c)})
d = read_json(FIXTURES/'s11/dag.json')
events = dag_run_events(d['dag_id'], d['logical_date'], d['tasks'])
failed = dag_run_events(d['dag_id'], d['logical_date'], d['tasks'], 'publish_gold')
for event in events + failed:
    validate_full(event)
write_jsonl(out/'dag_events.jsonl', events)
write_jsonl(out/'dag_failed_events.jsonl', failed)
write_json(out/'task_graph.json', derive_task_graph(events))
m = read_json(FIXTURES/'s12/training.json')
record = training_run_record(m['gate_publish'], m['snapshot'], m['params'])
tracking = 'sqlite:///' + (ROOT/'.work/stretch_mlflow.db').as_posix()
mlflow_id = log_to_mlflow(record, tracking, 'n20_cancel')
event = training_event(record, mlflow_id, 'n20_cancel', '2026-12-04T02:00:00Z')
validate_full(event)
write_json(out/'training_record.json', record)
write_json(out/'training_event.json', event)
q = read_json(FIXTURES/'s13/quality.json')
write_text(out/'quality.prom', render_metrics(q['rules'], 'WARN', q['finished_at']))
r = read_json(FIXTURES/'s14/retention.json')
write_json(out/'retention.json', {'contract_days': contract_retention_days(r['contract']),
    'plan': retention_plan(r['assets'], r['now']),
    'deadlines': dsar_deadlines('delete', '2026-12-30T09:00:00Z', r['holidays'])})
if os.environ.get('LAB_OPA_BIN'):
    binary = os.environ['LAB_OPA_BIN']
    principals, requests, _ = cp5()
    cases = requests + [replace(requests[i % len(requests)], region=region)
                        for i, region in enumerate(('CENTRAL', 'NORTH', 'SOUTH', None) * 3)]
    comparisons = []
    for request in cases:
        principal = principals.get(request.principal_id)
        payload = {'principal': asdict(principal) if principal else None, 'request': asdict(request)}
        process = subprocess.run([binary, 'eval', '-I', '-d', str(ROOT/'policy/orders_authz.rego'),
            'data.orders_authz'], input=json.dumps(payload), text=True, capture_output=True, check=True)
        got = json.loads(process.stdout)['result'][0]['expressions'][0]['value']
        expected = decide(principal, request)
        comparisons.append({'request_id': request.request_id, 'python': asdict(expected), 'opa': got,
            'match': (got['allow'], got['reason'], got.get('region')) ==
                     (expected.allow, expected.reason, expected.region)})
    write_json(out/'opa_parity.json', {'cases': comparisons, 'matched': sum(x['match'] for x in comparisons)})
```

`quality.prom` nhận pass_rate theo phần trăm từ fixture S13; kết quả CP1 dùng tỷ lệ 0–1 nên phải đổi đơn vị khi tích hợp.
Retention S14 theo fixture: năm quy đổi 365 ngày, nhưng hồ sơ sự cố kiểm thêm mốc kỷ niệm đủ 5 năm.
Đối chiếu Công báo cho thấy nội dung lưu phù hợp mục đích nằm ở Điều 3 khoản 3 Luật 91, thay cho khoản 4 trong ghi chú S14 ban đầu.
Nhãn và thời hạn ở fixture là chính sách giả lập; vận hành thật cần phê duyệt của owner/pháp chế.

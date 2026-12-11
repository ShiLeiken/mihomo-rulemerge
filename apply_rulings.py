# -*- coding: utf-8 -*-
"""apply_rulings.py — 应用人工复核裁定（rulings.yaml），merge.py 之后执行。

职责：
  1. 读取 rulings.yaml：
     - admit.*  → 追加收录到 merged/Extra_{Proxy,Direct,Reject}.yaml（去重）
     - keep_out → 从 merged/Observe.csv 中移除（终审关闭，防回潮登记在 rulings.yaml）
  2. 重写三个 Extra 规则集与 Observe.csv
  3. 生成 merged/RULING-REPORT.md 裁定汇总

用法：
  python apply_rulings.py [工作目录]   # 默认脚本所在目录
"""
import sys
import os
from datetime import date

try:
    import yaml
except ImportError:
    sys.exit("需要 PyYAML：pip install pyyaml")

TARGET_FILES = {
    "Extra_Proxy": "Extra_Proxy.yaml",
    "Extra_Direct": "Extra_Direct.yaml",
    "Extra_Reject": "Extra_Reject.yaml",
}


def load_yaml(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return yaml.safe_load(f) or {}


def parse_entry(s):
    """'DOMAIN-SUFFIX,example.com' -> ('DOMAIN-SUFFIX', 'example.com')"""
    t, v = s.split(",", 1)
    return t.strip(), v.strip()


def write_payload(path, entries):
    """entries: [('TYPE','value'), ...]，保持顺序去重后写回。"""
    seen = set()
    payload = []
    for t, v in entries:
        key = (t, v)
        if key in seen:
            continue
        seen.add(key)
        payload.append(f"- '{t},{v}'")
    lines = ["payload:"]
    if payload:
        lines.extend(payload)
    else:
        lines.append("  []")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    merged = os.path.join(root, "merged")
    rulings = load_yaml(os.path.join(root, "rulings.yaml"))

    admit = rulings.get("admit") or {}
    keep_out = rulings.get("keep_out") or []
    keep_keys = {parse_entry(s) for s in keep_out}

    # ---- 1. 合并裁定收录到 Extra 规则集 ----
    counts = {}
    for target, fname in TARGET_FILES.items():
        path = os.path.join(merged, fname)
        existing = []
        if os.path.exists(path):
            doc = load_yaml(path)
            for s in doc.get("payload") or []:
                t, v = parse_entry(s) if "," in str(s) else (None, None)
                if t:
                    existing.append((t, v))
        adds = [parse_entry(s) for s in (admit.get(target) or [])]
        merged_list = existing + [e for e in adds if e not in existing]
        write_payload(path, merged_list)
        counts[target] = (len(existing), len(merged_list))

    # ---- 2. 重写 Observe.csv：剔除已裁定条目 ----
    obs_path = os.path.join(merged, "Observe.csv")
    if os.path.exists(obs_path):
        import csv
        with open(obs_path, "r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
            fieldnames = list(rows[0].keys()) if rows else [
                "type", "value", "reason", "authors", "configs", "policies"]
        admitted_keys = set()
        for lst in admit.values():
            admitted_keys |= {parse_entry(s) for s in lst}
        kept, removed = [], 0
        for r in rows:
            key = (r.get("type", "").strip(), r.get("value", "").strip())
            if key in admitted_keys or key in keep_keys:
                removed += 1
                continue
            kept.append(r)
        with open(obs_path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(kept)
    else:
        kept, removed = [], 0

    # ---- 3. 生成裁定报告 ----
    report = ["# 观察清单复核裁定报告", "",
              f"裁定日期：{date.today().isoformat()}（按 MAINTENANCE.md 归属实证口径逐条终审）", "",
              "## 裁定汇总", ""]
    total_admit = sum(len(v) for v in admit.values())
    report.append(f"- 裁定收录：{total_admit} 条")
    for target in TARGET_FILES:
        a, b = counts[target]
        report.append(f"  - {target}：+{b - a} 条（现共 {b} 条）")
    report.append(f"- 终审维持不收：{len(keep_out)} 条（防回潮登记于 rulings.yaml）")
    report.append(f"- 观察清单剩余未裁定条目：{len(kept)} 条（每日合并新出现的单源候选）")
    report.append("")
    report.append("## 裁定口径")
    report.append("")
    report.append("- 归属实证定方向：国内厂商直连、海外服务代理、广告追踪拦截")
    report.append("- 相似名/拼音不单独作证据；拿不准不收（宁可漏不可误杀）")
    report.append("- GEOSITE,GEOIP 兜底可直连的 .cn/微软国内面不再收（收之无益）")
    report.append("- 代理软件/面板/机场/反代周边禁收；平台整段、TLD、宽关键词维持不收")
    report.append("- 破例收录理由逐条登记在 rulings.yaml 注释中")
    report.append("")
    report.append("## 逐条裁定")
    report.append("")
    for target in TARGET_FILES:
        report.append(f"### {target}（收录）")
        for s in (admit.get(target) or []):
            report.append(f"- `{s}`")
        report.append("")
    report.append("### 维持不收（终审关闭）")
    for s in keep_out:
        report.append(f"- `{s}`")
    report.append("")

    with open(os.path.join(merged, "RULING-REPORT.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(report))

    print(f"admit={total_admit} keep_out={len(keep_out)} observe_remaining={len(kept)}")
    for target, (a, b) in counts.items():
        print(f"{target}: {a} -> {b}")


if __name__ == "__main__":
    main()

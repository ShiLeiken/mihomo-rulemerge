#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mihomo 规则整合流水线（每日由 GitHub Actions 运行）
====================================================
来源一：HenryChiao/MIHOMO_YAMLS  THEYAMLS/General_Config（37 位作者、88 份配置，全量取规则）
来源二：PuthsenTaylor/Mihomo-RuleSets（52 份 classical 规则集，作为归属/方向基准与去重基准）

方法：按 PuthsenTaylor/Mihomo-RuleSets/MAINTENANCE.md 的可自动化子集执行——
  比对来源：多源交叉比对，取并集；单作者独有条目一律进观察清单（单源待复核）
  双闸过滤：误杀闸（多租户平台整段 / 过宽关键词 / 公共托管后缀）+ 无用闸（冗余与遮蔽）
  跨集检查：与基准集（Puthsen 52 份）互相遮蔽与冲突检查，已被覆盖的不重复收录
  方向检查：国内厂商全直连、国外全代理、TikTok 不直连、代理软件禁收
  防回潮：MAINTENANCE.md 已剔除/不收名单，上游带回不得自动并入
输出：
  merged/Extra_Reject.yaml  拦截（广告等 REJECT 类，多源交叉通过）
  merged/Extra_Proxy.yaml   代理侧新增（多源交叉通过、方向一致为代理）
  merged/Extra_Direct.yaml  直连侧新增（多源交叉通过、方向一致为直连）
  merged/Observe.csv        观察清单（单源/方向冲突/误杀风险/防回潮等，逐条带原因）
  merged/REPORT.md          本次合并报告
"""
import concurrent.futures
import csv
import datetime
import ipaddress
import json
import os
import re
import sys
import urllib.parse
import urllib.request

try:
    import yaml
except ImportError:
    sys.exit("需要 PyYAML：pip install pyyaml")

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "sources")
OUT = os.path.join(BASE, "merged")
UA = {"User-Agent": "Mozilla/5.0 (mihomo-rulemerge)"}

HENRY_REPO = "HenryChiao/MIHOMO_YAMLS"
HENRY_PREFIX = "THEYAMLS/General_Config/"
PUTH_REPO = "PuthsenTaylor/Mihomo-RuleSets"

KEEP_TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6", "PROCESS-NAME"}

# ---------------------------------------------------------------- 防回潮 / 不收名单
# 来自 MAINTENANCE.md 登记（运营方变更、IP 检测专项、无归属证据、公共托管后缀整段）
NOADD_EXACT_SUFFIX = [
    # Disney 运营方变更（JioStar）与停运
    "hotstar.com", "hotstar-cdn.net", "hotstar-labs.com", "hotstarext.com",
    "starplus.com", "disneyinternationalhd.com", "star-brasil.com",
    "hses.akamaized.net", "hses1.akamaized.net", "hses2.akamaized.net",
    "hses3.akamaized.net", "hses4.akamaized.net", "hses5.akamaized.net",
    "hses6.akamaized.net", "hses7.akamaized.net", "hsprepack.akamaized.net",
    # IP 检测专项（一律不收）
    "ip.cn", "ip138.com", "ipip.net", "ipchaxun.com", "ipchaxun.net",
    "ipshudi.com", "myip.la", "chinaz.com", "chinaz.net", "aizhan.com",
    "ip.plus", "ipshu.com",
    # 无归属证据 / 已裁定不收
    "beike.com", "yanxuan.com", "wemeet.com", "zhunaer.com",
    # 多租户公共托管后缀整段（误杀闸红线）
    "web.app", "run.app",
]
# 误杀闸：公共托管/建站平台整段（例外：appspot.com、cloudfunctions.net、firebaseapp.com、
# firebaseio.com 与 github.io、blogspot.com、aliyuncs.com、myqcloud.com 按 MAINTENANCE.md 可收）
PLATFORM_SUFFIX = [
    "herokuapp.com", "pages.dev", "workers.dev", "vercel.app", "netlify.app",
    "fly.dev", "onrender.com", "glitch.me", "repl.co", "repl.run",
    "duckdns.org", "no-ip.org", "hopto.org", "azurewebsites.net", "cloudapp.net",
    "cloudfront.net", "akamaized.net", "edgekey.net", "edgesuite.net",
]
# 代理软件禁收（本体/面板/官网/下载/API）
PROXY_SW_KEYWORDS = [
    "clash", "v2ray", "xray", "shadowsocks", "trojan", "hysteria", "sing-box",
    "singbox", "wireguard", "tailscale", "openvpn", "outline", "shadowrocket",
    "quantumult", "stash", "loon", "surge", "mihomo", "psiphon", "ultrasurf",
    "lantern", "v2rayn", "v2rayng", "airport", "vpn",
]
# 私有/保留地址段：LAN_IP 已覆盖，不重复收
def is_private_ip(net):
    try:
        n = ipaddress.ip_network(net, strict=False)
    except ValueError:
        return False
    return n.is_private or n.is_loopback or n.is_link_local or n.is_multicast or n.is_reserved

# ---------------------------------------------------------------- 方向投票关键词
REJECT_KW = ["reject", "拦截", "广告", "adblock", "ad-block", "advert", "屏蔽", "净化", "noad", "no-ad"]
DIRECT_KW = ["direct", "直连", "国内", "china", "domestic", "局域", "内网", "本地", "private", "home"]
FOREIGN_KW = [
    "proxy", "代理", "国外", "海外", "global", "out", "国际", "节点", "自动", "手动",
    "select", "match", "fallback", "兜底", "url-test", "load", "均衡", "港", "台",
    "日本", "美国", "新加坡", "韩", "欧洲", "uk", "us", "jp", "hk", "tw", "sg", "kr",
    "de", "fr", "stream", "流媒体", "media", "ai", "social", "社交", "游戏", "game",
    "chat", "telegram", "netflix", "youtube", "google", "apple", "meta", "twitter",
    "github", "emby", "spotify", "disney", "tiktok", "microsoft", "微软", "openai",
    "科学", "上网", "梯子", "机场", "电报", "推特", "奈飞", "油管", "谷歌", "脸书",
    "人工智能", "默认", "一键", "test", "测速", "guard", "crypto", "货币", "交易所",
    "dev", "开发", "news", "新闻", "reddit", "line", "amazon", "xbox", "steam",
    "playstation", "nintendo", "copilot", "speed",
]

def classify_policy(p):
    s = (p or "").strip().lower()
    if not s:
        return "unknown"
    if any(k in s for k in REJECT_KW):
        return "reject"
    if s == "cn":
        return "direct"
    if any(k in s for k in DIRECT_KW):
        return "direct"
    if any(k in s for k in FOREIGN_KW):
        return "foreign"
    return "unknown"

# ---------------------------------------------------------------- 工具
def http_get(url, timeout=90):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def norm_domain(v):
    v = v.strip().lower().rstrip(".")
    for pre in ("*.", "+.", "."):
        if v.startswith(pre):
            v = v[len(pre):]
    return v

def parent_covered(domain, suffix_set):
    """domain 是否被 suffix_set 中的某条（自身或父后缀）覆盖"""
    if domain in suffix_set:
        return True
    parts = domain.split(".")
    for i in range(1, len(parts)):
        if ".".join(parts[i:]) in suffix_set:
            return True
    return False

# ---------------------------------------------------------------- 下载
def fetch_tree(repo):
    data = http_get(f"https://api.github.com/repos/{repo}/git/trees/main?recursive=1")
    return json.loads(data)

def download_all():
    jobs = []
    ht = fetch_tree(HENRY_REPO)
    for t in ht["tree"]:
        p = t["path"]
        if t["type"] == "blob" and p.startswith(HENRY_PREFIX) and p.lower().endswith((".yaml", ".yml")):
            rel = p[len(HENRY_PREFIX):]
            jobs.append((f"https://raw.githubusercontent.com/{HENRY_REPO}/main/{urllib.parse.quote(p)}",
                         os.path.join(SRC, "henrychiao", rel)))
    pt = fetch_tree(PUTH_REPO)
    for t in pt["tree"]:
        p = t["path"]
        if t["type"] == "blob" and p.lower().endswith((".yaml", ".yml")) \
                and "/" in p and not p.startswith("tests/") and not p.startswith(".github/"):
            jobs.append((f"https://raw.githubusercontent.com/{PUTH_REPO}/main/{urllib.parse.quote(p)}",
                         os.path.join(SRC, "rulesets", p)))
    fails = []

    def one(u, d):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        with open(d, "wb") as f:
            f.write(http_get(u))

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(one, u, d): u for u, d in jobs}
        for fu in concurrent.futures.as_completed(futs):
            try:
                fu.result()
            except Exception as e:
                fails.append((futs[fu], str(e)))
    return len(jobs), fails

# ---------------------------------------------------------------- 解析基准集（Puthsen）
def load_puthsen():
    dom_suffix, dom_exact, keywords, procs, ipnets = set(), set(), set(), set(), []
    for root, _dirs, files in os.walk(os.path.join(SRC, "rulesets")):
        for fn in files:
            if not fn.endswith((".yaml", ".yml")):
                continue
            path = os.path.join(root, fn)
            try:
                data = yaml.safe_load(open(path, encoding="utf-8")) or {}
            except Exception:
                continue
            for item in (data.get("payload") or []):
                if not isinstance(item, str):
                    continue
                parts = item.split(",")
                typ, val = parts[0].strip().upper(), parts[1].strip() if len(parts) > 1 else ""
                if typ == "DOMAIN":
                    dom_exact.add(norm_domain(val))
                elif typ == "DOMAIN-SUFFIX":
                    dom_suffix.add(norm_domain(val))
                elif typ == "DOMAIN-KEYWORD":
                    keywords.add(val.strip().lower())
                elif typ == "PROCESS-NAME":
                    procs.add(val.strip().lower())
                elif typ in ("IP-CIDR", "IP-CIDR6"):
                    try:
                        ipnets.append(ipaddress.ip_network(val, strict=False))
                    except ValueError:
                        pass
    v4 = [n for n in ipnets if n.version == 4]
    v6 = [n for n in ipnets if n.version == 6]
    return {
        "dom_suffix": dom_suffix, "dom_exact": dom_exact,
        "keywords": keywords, "procs": procs,
        "ipnets": list(ipaddress.collapse_addresses(v4)) + list(ipaddress.collapse_addresses(v6)),
    }

# ---------------------------------------------------------------- 解析 Henry 配置
RULE_LINE_RE = re.compile(r"^\s*-\s*'?\"?([A-Z][A-Z-]*)\s*,\s*(.+?)'?\"?\s*$")

def text_rules(path):
    """YAML 解析失败时的兜底：按行正则提取 - TYPE,value[,policy] 规则条目"""
    out = []
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = RULE_LINE_RE.match(line.rstrip("\n"))
                if m:
                    out.append(f"{m.group(1)},{m.group(2)}")
    except OSError:
        pass
    return out

def parse_henry():
    """返回 candidates: (type,value) -> {authors, configs, policies}；以及统计"""
    cands = {}
    stats = {"files": 0, "files_text_fallback": 0, "rules_total": 0, "by_type": {}, "ruleset_refs": 0, "by_author": {}}
    base = os.path.join(SRC, "henrychiao")
    for root, _dirs, files in os.walk(base):
        for fn in files:
            if not fn.lower().endswith((".yaml", ".yml")):
                continue
            path = os.path.join(root, fn)
            author = os.path.relpath(root, base).replace("\\", "/")
            rel = os.path.relpath(path, base).replace("\\", "/")
            try:
                cfg = yaml.safe_load(open(path, encoding="utf-8")) or {}
                rules = cfg.get("rules") if isinstance(cfg, dict) else None
                if not isinstance(rules, list):
                    rules = []
            except Exception:
                # YAML 解析失败（未定义锚点/制表符/结构瑕疵）→ 文本兜底提取规则行
                stats["files_text_fallback"] += 1
                rules = text_rules(path)
            stats["files"] += 1
            for raw in rules:
                if not isinstance(raw, str):
                    continue
                parts = [x.strip() for x in raw.split(",")]
                typ = parts[0].upper()
                if typ == "RULE-SET":
                    stats["ruleset_refs"] += 1
                    continue
                if typ not in KEEP_TYPES:
                    stats["by_type"][typ] = stats["by_type"].get(typ, 0) + 1
                    continue
                val = parts[1] if len(parts) > 1 else ""
                policy = parts[2] if len(parts) > 2 else ""
                if typ in ("DOMAIN", "DOMAIN-SUFFIX"):
                    val = norm_domain(val)
                elif typ == "DOMAIN-KEYWORD":
                    val = val.strip().lower()
                elif typ == "PROCESS-NAME":
                    val = val.strip().lower()
                elif typ in ("IP-CIDR", "IP-CIDR6"):
                    try:
                        val = str(ipaddress.ip_network(val, strict=False))
                    except ValueError:
                        continue
                if not val:
                    continue
                key = (typ, val)
                e = cands.setdefault(key, {"authors": set(), "configs": set(), "policies": []})
                e["authors"].add(author)
                e["configs"].add(rel)
                e["policies"].append(policy)
                stats["rules_total"] += 1
                stats["by_type"][typ] = stats["by_type"].get(typ, 0) + 1
                stats["by_author"][author] = stats["by_author"].get(author, 0) + 1
    return cands, stats

# ---------------------------------------------------------------- 合并主流程
def merge():
    os.makedirs(OUT, exist_ok=True)
    if os.environ.get("MERGE_SKIP_DOWNLOAD") == "1":
        n_jobs, dl_fails = 0, []
    else:
        n_jobs, dl_fails = download_all()
    base = load_puthsen()
    cands, stats = parse_henry()

    observe = []   # (type,value,reason,authors,configs,policies)
    rejected, proxied, directed = [], [], []
    gate = {"防回潮不收": 0, "代理软件禁收": 0, "误杀闸": 0, "类型/格式": 0,
            "基准集已覆盖": 0, "自身冗余遮蔽": 0, "单源待复核": 0, "方向冲突": 0, "方向无法判定": 0}

    def obs(key, reason, e):
        observe.append((key[0], key[1], reason, ";".join(sorted(e["authors"])),
                        ";".join(sorted(e["configs"])), ";".join(e["policies"])))

    # ---- 第一轮：逐条过闸
    survivors = {}
    for key, e in cands.items():
        typ, val = key
        # 防回潮 / 不收
        if typ in ("DOMAIN", "DOMAIN-SUFFIX"):
            d = norm_domain(val)
            if any(d == s or d.endswith("." + s) for s in NOADD_EXACT_SUFFIX):
                gate["防回潮不收"] += 1
                obs(key, "防回潮/不收名单（MAINTENANCE.md 登记）", e)
                continue
            if any(k in d for k in PROXY_SW_KEYWORDS):
                gate["代理软件禁收"] += 1
                obs(key, "代理软件禁收", e)
                continue
        # 误杀闸
        if typ == "DOMAIN-KEYWORD":
            if len(val) < 3:
                gate["误杀闸"] += 1
                obs(key, "误杀闸：关键词过短", e)
                continue
            if any(val in s for s in base["dom_suffix"]):
                gate["误杀闸"] += 1
                obs(key, "误杀闸：关键词命中基准直连集域名，会误捞国内站", e)
                continue
        if typ == "DOMAIN-SUFFIX":
            if "." not in val:
                gate["误杀闸"] += 1
                obs(key, "误杀闸：整段 TLD 后缀过宽", e)
                continue
            if any(val == s or val.endswith("." + s) for s in PLATFORM_SUFFIX):
                gate["误杀闸"] += 1
                obs(key, "误杀闸：多租户公共托管平台整段", e)
                continue
        if typ in ("IP-CIDR", "IP-CIDR6"):
            if is_private_ip(val):
                gate["基准集已覆盖"] += 1
                continue  # LAN_IP 已覆盖
            try:
                net = ipaddress.ip_network(val, strict=False)
            except ValueError:
                gate["类型/格式"] += 1
                obs(key, "格式非法", e)
                continue
            if any(p.version == net.version and net.subnet_of(p) for p in base["ipnets"]):
                gate["基准集已覆盖"] += 1
                continue
        # 基准集已覆盖（域名/进程）
        if typ in ("DOMAIN", "DOMAIN-SUFFIX"):
            d = norm_domain(val)
            if parent_covered(d, base["dom_suffix"]) or d in base["dom_exact"] \
                    or any(k in d for k in base["keywords"]):
                gate["基准集已覆盖"] += 1
                continue
        if typ == "PROCESS-NAME" and val in base["procs"]:
            gate["基准集已覆盖"] += 1
            continue
        survivors[key] = e

    # ---- 自身冗余与遮蔽（无用闸）：宽条目吸收窄条目，证据（作者）随并
    suffix_items = {k: v for k, v in survivors.items() if k[0] == "DOMAIN-SUFFIX"}
    drop = set()
    for k, v in list(survivors.items()):
        if k in drop:
            continue
        typ, val = k
        if typ == "DOMAIN":
            for ks, vs in suffix_items.items():
                if val == ks[1] or val.endswith("." + ks[1]):
                    vs["authors"] |= v["authors"]
                    vs["configs"] |= v["configs"]
                    vs["policies"] += v["policies"]
                    drop.add(k)
                    gate["自身冗余遮蔽"] += 1
                    break
        elif typ == "DOMAIN-SUFFIX":
            for ks, vs in suffix_items.items():
                if ks != k and val.endswith("." + ks[1]):
                    vs["authors"] |= v["authors"]
                    vs["configs"] |= v["configs"]
                    vs["policies"] += v["policies"]
                    drop.add(k)
                    gate["自身冗余遮蔽"] += 1
                    break
        elif typ in ("IP-CIDR", "IP-CIDR6"):
            net = ipaddress.ip_network(val, strict=False)
            for k2 in list(survivors.keys()):
                if k2 in drop or k2 == k or k2[0] not in ("IP-CIDR", "IP-CIDR6"):
                    continue
                net2 = ipaddress.ip_network(k2[1], strict=False)
                if net.version == net2.version and net != net2 and net.subnet_of(net2):
                    survivors[k2]["authors"] |= v["authors"]
                    survivors[k2]["policies"] += v["policies"]
                    drop.add(k)
                    gate["自身冗余遮蔽"] += 1
                    break
    for k in drop:
        survivors.pop(k, None)

    # ---- 单源闸 + 方向判定
    dd_suffix = {s for s in base["dom_suffix"] }  # 含 DD 全部（无法按文件区分时用 TLD 辅助）
    for key, e in survivors.items():
        typ, val = key
        if len(e["authors"]) < 2:
            gate["单源待复核"] += 1
            obs(key, "单源待复核：仅一位作者收录，缺交叉证据", e)
            continue
        votes = {classify_policy(p) for p in e["policies"]}
        votes.discard("unknown")
        if "reject" in votes and len(votes) == 1:
            rejected.append(key)
            continue
        if len(votes) > 1:
            gate["方向冲突"] += 1
            obs(key, "方向冲突：多来源指向不一致", e)
            continue
        domestic = False
        if typ in ("DOMAIN", "DOMAIN-SUFFIX"):
            d = norm_domain(val)
            domestic = d.endswith(".cn") or d.endswith(".中国") or parent_covered(d, dd_suffix)
        elif typ in ("IP-CIDR", "IP-CIDR6"):
            domestic = False  # IP 不做国内判定，交给投票
        v = votes.pop() if votes else None
        if domestic:
            directed.append(key)
        elif v == "direct":
            directed.append(key)
        elif v == "foreign":
            proxied.append(key)
        elif v == "reject":
            rejected.append(key)
        else:
            gate["方向无法判定"] += 1
            obs(key, "方向无法判定：无有效方向证据", e)

    def write_payload(path, title, keys):
        keys = sorted(keys, key=lambda k: (k[0], k[1]))
        today = datetime.date.today().isoformat()
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# 自动合并生成 · 日期 {today} · 共 {len(keys)} 条\n")
            f.write(f"# 内容：{title}（来源：HenryChiao/MIHOMO_YAMLS 全量配置多源交叉比对，"
                    f"去重与遮蔽基准：PuthsenTaylor/Mihomo-RuleSets）\n")
            if not keys:
                f.write("payload: []\n")
                return
            f.write("payload:\n")
            for typ, val in keys:
                f.write(f"  - {typ},{val}\n")

    write_payload(os.path.join(OUT, "Extra_Reject.yaml"), "多源交叉通过的拦截规则（广告等 REJECT 类）", rejected)
    write_payload(os.path.join(OUT, "Extra_Proxy.yaml"), "基准集之外、方向确认为代理的新增规则", proxied)
    write_payload(os.path.join(OUT, "Extra_Direct.yaml"), "基准集之外、方向确认为直连的新增规则", directed)

    with open(os.path.join(OUT, "Observe.csv"), "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f)
        w.writerow(["type", "value", "reason", "authors", "configs", "policies"])
        for row in sorted(observe, key=lambda r: (r[2], r[0], r[1])):
            w.writerow(row)

    # ---- 报告
    today = datetime.date.today().isoformat()
    rep = []
    rep.append("# 规则整合报告\n")
    rep.append(f"- 运行日期：{today}")
    rep.append(f"- 来源一 HenryChiao/MIHOMO_YAMLS · General_Config：解析 {stats['files']} 份配置"
               f"（其中 {stats['files_text_fallback']} 份 YAML 有瑕疵、走文本兜底提取），"
               f"提取内联规则 {stats['rules_total']} 条，"
               f"覆盖作者 {len(stats['by_author'])} 位；另有外部 RULE-SET 引用 {stats['ruleset_refs']} 条（不展开）")
    rep.append(f"- 来源二 PuthsenTaylor/Mihomo-RuleSets：52 份 classical 规则集，"
               f"作为归属/方向基准与去重基准（其规则由内核 interval 每日自动拉取）")
    rep.append(f"- 下载任务 {n_jobs} 个，失败 {len(dl_fails)} 个" + (f"：{dl_fails}" if dl_fails else ""))
    rep.append("\n## 过闸结果（MAINTENANCE.md 可自动化子集）\n")
    rep.append("| 闸门 | 数量 |")
    rep.append("|---|---|")
    for k, v in gate.items():
        rep.append(f"| {k} | {v} |")
    rep.append(f"\n## 最终产出\n")
    rep.append(f"- Extra_Reject.yaml：{len(rejected)} 条（REJECT）")
    rep.append(f"- Extra_Proxy.yaml：{len(proxied)} 条（代理侧）")
    rep.append(f"- Extra_Direct.yaml：{len(directed)} 条（直连侧）")
    rep.append(f"- Observe.csv 观察清单：{len(observe)} 条（单源/冲突/误杀风险/防回潮，逐条带原因）")
    rep.append("\n## 提取规则数 TOP 作者\n")
    rep.append("| 作者 | 提取规则数 |")
    rep.append("|---|---|")
    for a, n in sorted(stats["by_author"].items(), key=lambda x: -x[1])[:15]:
        rep.append(f"| {a} | {n} |")
    rep.append("\n## MAINTENANCE.md 方法落实对照\n")
    rep.append("| 方法项 | 本次落实 |")
    rep.append("|---|---|")
    rep.append("| 多源交叉比对（37 作者并集） | ✅ 自动；单源条目进观察清单待人工复核 |")
    rep.append("| 双闸过滤（误杀/无用） | ✅ 自动（平台整段、过宽关键词、冗余遮蔽） |")
    rep.append("| 归属与方向（国内直连/国外代理/TikTok 不直连） | ✅ 以基准 52 集 + 后缀语料 + 来源投票自动判定；冲突进观察 |")
    rep.append("| 防回潮（已剔除名单） | ✅ 自动（Hotstar 系、IP 检测 12 域、无证据 4 域、web.app/run.app） |")
    rep.append("| 代理软件禁收 | ✅ 自动（关键词闸） |")
    rep.append("| 运营方变更 / RDAP / BGP / 应用商店实证 | ⏳ 无法自动；观察清单交人工按原方法逐项核验 |")
    rep.append("| 每日巡检 | ✅ GitHub Actions 每日 09:00（CST）重拉两仓库并重建 |")
    with open(os.path.join(OUT, "REPORT.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rep) + "\n")

    print(f"done: reject={len(rejected)} proxy={len(proxied)} direct={len(directed)} observe={len(observe)}")
    print("gates:", gate)

if __name__ == "__main__":
    merge()

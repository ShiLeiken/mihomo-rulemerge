#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成完整 mihomo.yaml
骨架复刻自 PuthsenTaylor 配套覆写脚本 MihomoOverride.js v1.3.44 的
DNS / 嗅探 / 策略组 / 72 条规则骨架，并新增整合产出的三个规则集：
  Extra_Reject / Extra_Proxy / Extra_Direct（来自本仓库 merged/ 目录，内核每日自动拉取）
用法：python build_config.py [owner/repo]
"""
import datetime
import sys
import yaml

REPO = sys.argv[1] if len(sys.argv) > 1 else "__REPO__"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/merged"
PUTH_RAW = "https://raw.githubusercontent.com/PuthsenTaylor/Mihomo-RuleSets/main"

# 各公司集：文件夹 -> 规则集种类（与 MihomoOverride.js 的 37 个规则集一一对应）
SETS = {
    "LAN": ["Domain", "IP"],
    "Google": ["Process", "Domain", "IP"],
    "Apple": ["Process", "Domain", "IP"],
    "Netflix": ["Process", "Domain", "IP"],
    "Disney": ["Process", "Domain"],
    "Emby": ["Process", "Domain"],
    "TikTok": ["Process", "Domain"],
    "Spotify": ["Process", "Domain", "IP"],
    "Telegram": ["Process", "Domain", "IP"],
    "Meta": ["Process", "Domain", "IP"],
    "Twitter": ["Process", "Domain", "IP"],
    "Github": ["Process", "Domain"],
    "AI": ["Process", "Domain", "IP"],
    "Domestic-Direct": ["Process", "Domain", "IP"],
}

GROUP_ICONS = {
    "Google": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/Google.png",
    "Apple": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/Apple_2.png",
    "Netflix": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/Netflix_Letter.png",
    "Disney": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/Disney+.png",
    "Emby": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/Emby.png",
    "TikTok": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/TikTok_2.png",
    "Spotify": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/Spotify.png",
    "Telegram": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/Telegram.png",
    "Meta": "https://raw.githubusercontent.com/fmz200/wool_scripts/main/icons/apps/meta.png",
    "Twitter": "https://raw.githubusercontent.com/Koolson/Qure/master/IconSet/Color/X.png",
    "Github": "https://raw.githubusercontent.com/homarr-labs/dashboard-icons/main/png/github-light.png",
    "AI": "https://raw.githubusercontent.com/homarr-labs/dashboard-icons/main/png/anthropic-light.png",
}

DNS = {
    "enable": True,
    "listen": "127.0.0.1:1053",
    "ipv6": False,
    "enhanced-mode": "fake-ip",
    "fake-ip-range": "198.18.0.0/16",
    "respect-rules": True,
    "use-hosts": True,
    "use-system-hosts": False,
    "default-nameserver": ["223.5.5.5", "119.29.29.29"],
    "proxy-server-nameserver": ["https://dns.alidns.com/dns-query", "https://doh.pub/dns-query"],
    "direct-nameserver": ["https://dns.alidns.com/dns-query#DIRECT", "https://doh.pub/dns-query#DIRECT"],
    "direct-nameserver-follow-policy": True,
    "nameserver": ["https://dns.google/dns-query#Select", "https://cloudflare-dns.com/dns-query#Select"],
    "nameserver-policy": {
        "geosite:private": ["system"],
        "+.ntp.org": ["https://dns.alidns.com/dns-query#DIRECT", "https://doh.pub/dns-query#DIRECT"],
        "geosite:cn": ["https://dns.alidns.com/dns-query#DIRECT", "https://doh.pub/dns-query#DIRECT"],
        "geosite:geolocation-cn": ["https://dns.alidns.com/dns-query#DIRECT", "https://doh.pub/dns-query#DIRECT"],
        "geosite:geolocation-!cn": ["https://dns.google/dns-query#Select", "https://cloudflare-dns.com/dns-query#Select"],
    },
    "fake-ip-filter": [
        "localhost", "+.local", "+.lan", "+.home.arpa", "+.localdomain", "+.internal", "+.intranet",
        "geosite:private", "+.msftconnecttest.com", "+.msftncsi.com", "+.time.apple.com",
        "time-ios.apple.com", "time.windows.com", "+.ntp.org", "ntp.*.com", "time.*.com",
        "stun.l.google.com", "stun1.l.google.com", "stun2.l.google.com", "stun3.l.google.com",
        "stun4.l.google.com", "stun.cloudflare.com", "+.webrtc.org", "+.stun.*.*", "+.stun.*.*.*",
        "+.stun.*.*.*.*", "+.stun.*.*.*.*.*", "+.stun.twilio.com", "+.stun.playstation.net",
        "+.push.apple.com", "+.push-apple.com.akadns.net", "captive.apple.com", "+.srv.nintendo.net",
        "xbox.*.microsoft.com", "+.xboxlive.com", "+.mtalk.google.com", "localhost.ptlogin2.qq.com",
    ],
}

SNIFFER = {
    "enable": True,
    "parse-pure-ip": False,
    "force-dns-mapping": True,
    "override-destination": True,
    "sniff": {
        "HTTP": {"ports": [80, "8080-8880"], "override-destination": True},
        "TLS": {"ports": [443, 8443], "override-destination": True},
        "QUIC": {"ports": [443, 8443], "override-destination": True},
    },
    "skip-domain": [
        "localhost", "+.local", "+.lan", "+.home.arpa", "+.localdomain", "+.internal", "+.intranet",
        "+.msftconnecttest.com", "+.msftncsi.com", "+.time.apple.com", "time-ios.apple.com",
        "time.windows.com", "+.ntp.org", "ntp.*.com", "time.*.com", "stun.l.google.com",
        "stun1.l.google.com", "stun2.l.google.com", "stun3.l.google.com", "stun4.l.google.com",
        "stun.cloudflare.com", "+.webrtc.org", "+.push.apple.com", "+.push-apple.com.akadns.net",
        "captive.apple.com", "+.connectivitycheck.gstatic.com", "stun.*.*", "stun.*.*.*",
        "+.stun.twilio.com", "+.stun.playstation.net", "+.srv.nintendo.net", "xbox.*.microsoft.com",
        "+.xboxlive.com", "+.mtalk.google.com", "localhost.ptlogin2.qq.com",
    ],
    "skip-dst-address": [
        "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16",
        "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24", "192.168.0.0/16", "192.88.99.0/24",
        "198.18.0.0/15", "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4",
        "255.255.255.255/32", "::/127", "fc00::/7", "fe80::/10", "ff00::/8",
    ],
}

GEOX_URL = {
    "geosite": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/release/geosite.dat",
    "geoip": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/release/geoip.dat",
    "asn": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/release/GeoLite2-ASN.mmdb",
}

RULES = [
    "RULE-SET,LAN_Domain,DIRECT",
    "RULE-SET,LAN_IP,DIRECT",
    "GEOSITE,private,DIRECT",
    "GEOIP,private,DIRECT,no-resolve",
    "AND,((NETWORK,UDP),(DST-PORT,123)),DIRECT",
    "GEOSITE,category-ntp,DIRECT",
    "RULE-SET,Extra_Reject,REJECT",
    "RULE-SET,Spotify_Process,Spotify",
    "RULE-SET,Spotify_Domain,Spotify",
    "RULE-SET,Spotify_IP,Spotify",
    "GEOSITE,spotify,Spotify",
    "RULE-SET,Google_Process,Google",
    "RULE-SET,Google_Domain,Google",
    "RULE-SET,Google_IP,Google",
    "GEOSITE,google,Google",
    "GEOIP,google,Google,no-resolve",
    "RULE-SET,Apple_Process,Apple",
    "RULE-SET,Apple_Domain,Apple",
    "RULE-SET,Apple_IP,Apple",
    "GEOSITE,apple,Apple",
    "RULE-SET,Netflix_Process,Netflix",
    "RULE-SET,Netflix_Domain,Netflix",
    "RULE-SET,Netflix_IP,Netflix",
    "GEOSITE,netflix,Netflix",
    "GEOIP,netflix,Netflix,no-resolve",
    "RULE-SET,Disney_Process,Disney",
    "RULE-SET,Disney_Domain,Disney",
    "GEOSITE,disney,Disney",
    "RULE-SET,Emby_Process,Emby",
    "RULE-SET,Emby_Domain,Emby",
    "RULE-SET,TikTok_Process,TikTok",
    "RULE-SET,TikTok_Domain,TikTok",
    "IP-ASN,396986,TikTok,no-resolve",
    "IP-ASN,11983,TikTok,no-resolve",
    "IP-ASN,138699,TikTok,no-resolve",
    "IP-ASN,150436,TikTok,no-resolve",
    "GEOSITE,tiktok,TikTok",
    "RULE-SET,Telegram_Process,Telegram",
    "RULE-SET,Telegram_Domain,Telegram",
    "RULE-SET,Telegram_IP,Telegram",
    "IP-ASN,44907,Telegram,no-resolve",
    "IP-ASN,59930,Telegram,no-resolve",
    "IP-ASN,62014,Telegram,no-resolve",
    "IP-ASN,62041,Telegram,no-resolve",
    "IP-ASN,211157,Telegram,no-resolve",
    "GEOSITE,telegram,Telegram",
    "GEOIP,telegram,Telegram,no-resolve",
    "RULE-SET,Meta_Process,Meta",
    "RULE-SET,Meta_Domain,Meta",
    "RULE-SET,Meta_IP,Meta",
    "IP-ASN,32934,Meta,no-resolve",
    "GEOSITE,meta,Meta",
    "GEOIP,facebook,Meta,no-resolve",
    "RULE-SET,Twitter_Process,Twitter",
    "RULE-SET,Twitter_Domain,Twitter",
    "RULE-SET,Twitter_IP,Twitter",
    "GEOSITE,twitter,Twitter",
    "GEOSITE,xai,Twitter",
    "GEOIP,twitter,Twitter,no-resolve",
    "RULE-SET,AI_Process,AI",
    "RULE-SET,AI_Domain,AI",
    "RULE-SET,AI_IP,AI",
    "RULE-SET,Extra_Proxy,Extra",
    "RULE-SET,Domestic-Direct_Process,DIRECT",
    "RULE-SET,Domestic-Direct_Domain,DIRECT",
    "RULE-SET,Domestic-Direct_IP,DIRECT",
    "RULE-SET,Extra_Direct,DIRECT",
    "IP-ASN,132203,DIRECT,no-resolve",
    "GEOSITE,cn,DIRECT",
    "GEOIP,CN,DIRECT,no-resolve",
    "RULE-SET,Github_Process,Github",
    "RULE-SET,Github_Domain,Github",
    "GEOSITE,github,Github",
    "GEOSITE,category-ai-!cn,AI",
    "MATCH,Match",
]

def provider(url_base, folder, kind):
    key = f"{folder}_{kind}"
    return key, {
        "type": "http",
        "behavior": "classical",
        "format": "yaml",
        "url": f"{url_base}/{folder}/{key}.yaml",
        "path": f"./ruleset/{key.lower().replace('-', '_')}.yaml",
        "interval": 86400,
        "size-limit": 0,
        "proxy": "Github",
    }

def build():
    providers = {}
    for folder, kinds in SETS.items():
        for kind in kinds:
            k, v = provider(PUTH_RAW, folder, kind)
            providers[k] = v
    for name, fn in [("Extra_Reject", "Extra_Reject.yaml"),
                     ("Extra_Proxy", "Extra_Proxy.yaml"),
                     ("Extra_Direct", "Extra_Direct.yaml")]:
        providers[name] = {
            "type": "http",
            "behavior": "classical",
            "format": "yaml",
            "url": f"{RAW}/{fn}",
            "path": f"./ruleset/{name.lower()}.yaml",
            "interval": 86400,
            "size-limit": 0,
            "proxy": "Github",
        }

    groups = [{"name": "Select", "type": "select", "proxies": ["DIRECT", "REJECT"], "use": ["sub"]}]
    for name in ["Google", "Apple", "Netflix", "Disney", "Emby", "TikTok", "Spotify",
                 "Telegram", "Meta", "Twitter", "Github", "AI", "Extra", "Match"]:
        g = {"name": name, "type": "select", "proxies": ["Select", "DIRECT", "REJECT"], "use": ["sub"]}
        if name in GROUP_ICONS:
            g["icon"] = GROUP_ICONS[name]
        groups.append(g)

    cfg = {
        "mixed-port": 7897,
        "allow-lan": False,
        "bind-address": "*",
        "mode": "rule",
        "log-level": "info",
        "ipv6": False,
        "unified-delay": True,
        "tcp-concurrent": True,
        "find-process-mode": "strict",
        "keep-alive-interval": 15,
        "keep-alive-idle": 15,
        "disable-keep-alive": False,
        "geodata-mode": True,
        "geo-auto-update": True,
        "geo-update-interval": 24,
        "external-controller": "127.0.0.1:9090",
        "geox-url": GEOX_URL,
        "profile": {"store-selected": True, "store-fake-ip": True},
        "dns": DNS,
        "sniffer": SNIFFER,
        "proxy-providers": {
            "sub": {
                "type": "http",
                "url": "在此填入你的订阅链接",
                "interval": 86400,
                "path": "./proxy_providers/sub.yaml",
                "health-check": {"enable": True, "url": "https://www.gstatic.com/generate_204", "interval": 300},
            }
        },
        "proxy-groups": groups,
        "rule-providers": providers,
        "rules": RULES,
    }

    today = datetime.date.today().isoformat()
    head = (
        "# ============================================================\n"
        "# Mihomo 完整配置 · 双仓库规则整合版\n"
        f"# 生成日期：{today}\n"
        "# 骨架：PuthsenTaylor/Mihomo-RuleSets 配套覆写脚本 MihomoOverride.js v1.3.44\n"
        "#       （DNS/嗅探/14 策略组/37 规则集/72 条规则骨架）\n"
        "# 增量：HenryChiao/MIHOMO_YAMLS 全量 88 份配置多源交叉比对产出\n"
        "#       Extra_Reject / Extra_Proxy / Extra_Direct 三个规则集\n"
        "# 自动更新：全部 rule-providers interval=86400，内核每日自动拉取；\n"
        "#           Extra_* 由 GitHub Actions 每日 09:00(CST) 重新合并生成\n"
        "# 使用方法：\n"
        "#   1. 把 proxy-providers.sub.url 改成你的机场订阅链接（唯一必须修改处）\n"
        "#   2. 作为配置文件导入 Clash Verge / mihomo 内核使用\n"
        "#   3. 策略组 Select 选好节点后，各服务组默认跟随 Select，可单独改\n"
        "# 注意：find-process-mode=strict 为 _Process 进程规则所需，勿改 off\n"
        "# ============================================================\n"
    )
    body = yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=4096)
    out = sys.argv[2] if len(sys.argv) > 2 else "mihomo.yaml"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(head + body)
    print(f"written: {out}  providers={len(providers)} rules={len(RULES)} groups={len(groups)}")

if __name__ == "__main__":
    build()

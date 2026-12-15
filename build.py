#!/usr/bin/env python3
"""从上游 Surge 模块生成小火箭（Shadowrocket）专用模块 Siri.LLM.shadowrocket.sgmodule。

上游：https://github.com/githubdulong/Script/tree/master/BabyBackup/siri-llm
改动：
- 模块参数占位符 {{{X}}} 换成默认值写死（小火箭不一定支持 #!arguments），密钥留空，在网页设置面板里填；
- 去掉 Surge 专属的 [Panel]、generic 面板脚本、engine=webview；
- requires-body / binary-body-mode 改成 true 写法；
- 四个脚本都打小火箭补丁（见 sr_fix.js：读过请求正文后伪造的回答会被换成请求正文），放到 gist 上。

用法：
- python3 -I build.py            只在本地生成（模块里的脚本地址是 gist 上当前版本，可能不是刚生成的）
- python3 -I build.py --publish  生成并发布：先传脚本，拿到钉死版本的地址，再生成模块并上传
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

UPSTREAM = "https://raw.githubusercontent.com/githubdulong/Script/master/BabyBackup/siri-llm/Siri.LLM.sgmodule"
UPSTREAM_DIST = "https://raw.githubusercontent.com/githubdulong/Script/master/BabyBackup/siri-llm/dist"
SCRIPTS = ["request", "account", "web", "image"]
OUT = "Siri.LLM.shadowrocket.sgmodule"
# 本机私有覆盖（含密钥，已 gitignore）：存在时另出一份 LOCAL_OUT，绝不上传
LOCAL_CFG = "local.json"
LOCAL_OUT = "Siri.LLM.shadowrocket.local.sgmodule"
GIST_ID = "94732573c75b6287bd97e39bffa7c6e7"
GIST_RAW = f"https://gist.githubusercontent.com/githubbzxs/{GIST_ID}/raw"
# 上游 util 里小火箭的收尾分支，$done(e) 换成 $done(__srEcho(e))
SR_DONE = re.compile(r'(case"Shadowrocket":\w+\.log\("\\u\{1F6A9\} \\u6267\\u884C\\u7ED3\\u675F!"\),)\$done\(e\)(;break;)')
SR_FIX_FILE = "sr_fix.js"
PANEL_URL = "https://oauth2-open.qianwen.com/gateway/oauth/banned"


def patched_name(name: str) -> str:
    return f"SiriLLM.{name}.shadowrocket.js"


def patch_scripts() -> None:
    fix = open(SR_FIX_FILE, encoding="utf-8").read()
    for name in SCRIPTS:
        js = urllib.request.urlopen(f"{UPSTREAM_DIST}/SiriLLM.{name}.js", timeout=30).read().decode("utf-8")
        js, n = SR_DONE.subn(r"\1$done(__srEcho(e))\2", js)
        if n != 1 or not js.startswith('"use strict";'):
            sys.exit(f"上游 {name}.js 结构变了，补丁对不上")
        js = '"use strict";\n' + fix + js[len('"use strict";'):]
        with open(patched_name(name), "w", encoding="utf-8") as f:
            f.write(js)
    print("已生成补丁脚本：" + "、".join(patched_name(n) for n in SCRIPTS))


def gist_patch(files: dict) -> dict:
    """把 {文件名: 内容} 写进 gist，返回 {文件名: 钉死版本的 raw 地址}。"""
    payload = json.dumps({"files": {k: {"content": v} for k, v in files.items()}})
    res = subprocess.run(["gh", "api", "-X", "PATCH", f"gists/{GIST_ID}", "--input", "-"],
                         input=payload, capture_output=True, text=True, check=True)
    got = json.loads(res.stdout)["files"]
    return {k: got[k]["raw_url"] for k in files}


def current_urls() -> dict:
    res = subprocess.run(["gh", "api", f"gists/{GIST_ID}"], capture_output=True, text=True, check=True)
    got = json.loads(res.stdout)["files"]
    return {patched_name(n): got.get(patched_name(n), {}).get("raw_url", f"{GIST_RAW}/{patched_name(n)}") for n in SCRIPTS}


def build_module(urls: dict) -> tuple[str, dict]:
    src = urllib.request.urlopen(UPSTREAM, timeout=30).read().decode("utf-8")
    meta = dict(re.findall(r"^#!(\w[\w-]*) = (.*)$", src, re.M))
    defaults = dict(re.findall(r'(\w+):"([^"]*)"', meta["arguments"]))

    def fill(m: re.Match) -> str:
        return defaults.get(m.group(1), "")

    lines = [
        "#!name = Siri 大模型（小火箭）",
        "#!desc = 把 Siri 的通用问答和画图改成用你自己的大模型，写作工具和视觉智能也一并接管。"
        f"密钥、模型和开关在设置面板里改：Safari 打开 {PANEL_URL}（或 iOS 设置 > 千问 > 反馈与申诉）。"
        f"基于 baby 的 Siri 大模型 {meta.get('version', '')}。",
        f"#!author = {meta.get('author', 'baby')}",
        "#!category = AI",
        f"#!icon = {meta.get('icon', '')}",
        "",
        "[Script]",
    ]
    section = None
    for raw in src.splitlines():
        if raw.startswith("["):
            section = raw.strip()
            continue
        if section != "[Script]" or not raw.strip() or "type=generic" in raw:
            continue
        line = re.sub(r"\{\{\{(\w+)\}\}\}", fill, raw)
        line = line.replace(", engine=webview", "")
        line = re.sub(r"script-path=\S+/SiriLLM\.(\w+)\.js",
                      lambda m: f"script-path={urls[patched_name(m.group(1))]}", line)
        line = line.replace("requires-body=1", "requires-body=true")
        line = line.replace("binary-body-mode=1", "binary-body-mode=true")
        lines.append(line)
    mitm = re.search(r"^\[MITM\]\s*\n(hostname = .*)$", src, re.M)
    if not mitm:
        sys.exit("上游模块里没找到 [MITM]")
    lines += ["", "[MITM]", mitm.group(1), ""]
    out = "\n".join(lines)
    if "{{{" in out or "engine=" in out or "[Panel]" in out:
        sys.exit("转换不干净，检查上游格式是否变了")
    if out.count("type=http-request") != 4 or out.count(".shadowrocket.js") != 4:
        sys.exit("拦截脚本不是 4 条或没全换成补丁版，检查上游格式是否变了")
    print(f"已生成 {OUT}（上游 {meta.get('version')}）")
    return out, defaults


def main() -> None:
    publish = "--publish" in sys.argv
    patch_scripts()
    if publish:
        urls = gist_patch({patched_name(n): open(patched_name(n), encoding="utf-8").read() for n in SCRIPTS})
        print("脚本已上传 gist")
    else:
        urls = current_urls()
    out, defaults = build_module(urls)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)
    if publish:
        gist_patch({OUT: out})
        print(f"模块已上传：{GIST_RAW}/{OUT}")
    if os.path.exists(LOCAL_CFG):
        override = json.load(open(LOCAL_CFG, encoding="utf-8"))
        unknown = set(override) - set(defaults)
        if unknown:
            sys.exit(f"local.json 里有不认识的参数：{unknown}")
        local = out.replace("#!name = Siri 大模型（小火箭）", "#!name = Siri 大模型（小火箭·私有）")
        for key, value in override.items():
            local = re.sub(rf'(?<=[=&]){key}="[^"]*"', f'{key}="{value}"', local)
        with open(LOCAL_OUT, "w", encoding="utf-8") as f:
            f.write(local)
        os.chmod(LOCAL_OUT, 0o600)
        print(f"已生成 {LOCAL_OUT}（含密钥，别上传）")


if __name__ == "__main__":
    main()

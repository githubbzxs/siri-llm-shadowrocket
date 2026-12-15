#!/usr/bin/env python3
"""从上游 Surge 模块生成小火箭（Shadowrocket）专用模块 Siri.LLM.shadowrocket.sgmodule。

上游：https://github.com/githubdulong/Script/tree/master/BabyBackup/siri-llm
改动：
- 模块参数占位符 {{{X}}} 换成默认值写死（小火箭不一定支持 #!arguments），密钥留空，在网页设置面板里填；
- 去掉 Surge 专属的 [Panel]、generic 面板脚本、engine=webview；
- requires-body / binary-body-mode 改成 true 写法。
脚本仍从上游 raw 地址加载，作者更新后小火箭会自动跟上。
"""
import json
import os
import re
import sys
import urllib.request

UPSTREAM = "https://raw.githubusercontent.com/githubdulong/Script/master/BabyBackup/siri-llm/Siri.LLM.sgmodule"
OUT = "Siri.LLM.shadowrocket.sgmodule"
# 本机私有覆盖（含密钥，已 gitignore）：存在时另出一份 LOCAL_OUT，只走 iCloud 传手机，绝不上传
LOCAL_CFG = "local.json"
LOCAL_OUT = "Siri.LLM.shadowrocket.local.sgmodule"


def main() -> None:
    src = urllib.request.urlopen(UPSTREAM, timeout=30).read().decode("utf-8")
    meta = dict(re.findall(r"^#!(\w[\w-]*) = (.*)$", src, re.M))
    defaults = dict(re.findall(r'(\w+):"([^"]*)"', meta["arguments"]))

    def fill(m: re.Match) -> str:
        return defaults.get(m.group(1), "")

    lines = [
        "#!name = Siri 大模型（小火箭）",
        "#!desc = 把 Siri 的通用问答和画图改成用你自己的大模型，写作工具和视觉智能也一并接管。"
        "密钥、模型和开关都在设置面板里改：iOS 设置 > 千问 > 反馈与申诉。"
        f"基于 baby 的 Siri 大模型 {meta.get('version', '')}，脚本随上游自动更新。",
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
    if out.count("type=http-request") != 4:
        sys.exit("拦截脚本不是 4 条，检查上游格式是否变了")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"已生成 {OUT}（上游 {meta.get('version')}）")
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
        print(f"已生成 {LOCAL_OUT}（含密钥，别上传）")


if __name__ == "__main__":
    main()

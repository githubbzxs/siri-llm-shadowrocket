# Siri 大模型 · 小火箭版

把 baby 的 [Siri 大模型](https://github.com/githubdulong/Script/tree/master/BabyBackup/siri-llm) Surge 模块转成小火箭能用的模块。脚本仍从上游加载，只改模块外壳。

- 重新生成：`python3 -I build.py`，然后把 `Siri.LLM.shadowrocket.sgmodule` 同步到 gist（`gh gist edit 94732573c75b6287bd97e39bffa7c6e7 Siri.LLM.shadowrocket.sgmodule`）。
- 公开版不含密钥；`local.json`（gitignore）存在时额外生成含密钥的 `*.local.sgmodule`，只经 iCloud Drive「小火箭」目录传手机，不上传。
- 安装地址：https://gist.githubusercontent.com/githubbzxs/94732573c75b6287bd97e39bffa7c6e7/raw/Siri.LLM.shadowrocket.sgmodule

# Siri 大模型 · 小火箭版

把 baby 的 [Siri 大模型](https://github.com/githubdulong/Script/tree/master/BabyBackup/siri-llm) Surge 模块转成小火箭（Shadowrocket）能用的模块：模块外壳按小火箭写法改写，四个脚本打一个小补丁后放在 gist 上。

## 安装与更新

- 小火箭 → 配置 → 模块 → 右上角 + → 填：
  `https://gist.githubusercontent.com/githubbzxs/94732573c75b6287bd97e39bffa7c6e7/raw/Siri.LLM.shadowrocket.sgmodule`
- 需要小火箭开着 MITM 并信任证书。
- 更新：在小火箭里下拉刷新模块。模块里的脚本地址钉死到具体版本，换版本就是换地址，小火箭不会用旧缓存。
- 密钥、模型在设置面板里改：Safari 打开 `https://oauth2-open.qianwen.com/gateway/oauth/banned`（有的手机在 iOS 设置 > 千问 里有「反馈与申诉」入口，也能进；没有就用这个网址）。面板保存在小火箭本地存储（`SiriLLMSettings`），优先于模块参数，换模块不会丢。

## 发布

- `python3 -I build.py --publish`：拉上游最新脚本打补丁 → 传 gist 拿到钉死版本的地址 → 生成模块并上传。
- 不带 `--publish` 只在本地生成。
- 公开版不含密钥。`local.json`（gitignore）存在时额外生成含密钥的 `*.local.sgmodule`，绝不上传。

## 补丁做了什么（sr_fix.js）

小火箭的坑（iOS 27.3、iPhone 真机抓系统日志确认）：http-request 脚本只要读过 `$request.body`（哪怕只读一下），用 `$done({response})` 伪造的回答交给客户端时，正文会被换成请求自己的正文。Siri 收到的字节数正好等于请求正文的字节数，解析不出回答，就报「抱歉，我无法从千问获取回答」。

只读请求头和网址、写本地存储、等待、调中转，都不会触发这个问题。Surge 和 Loon 没有这个问题。

补丁在上游 util 的小火箭收尾分支里把 `$done(e)` 换成 `$done(__srEcho(e))`：有 `response` 时，在顶层同时放一份 `body` / `bodyBytes`（等于回答正文），小火箭拿去顶替的正是这份。四个脚本（对话、账号名、设置面板、图片）都打了补丁，因为它们都会读请求正文。

之前怀疑过中文长度、响应头大小写、回答字段格式，都不是原因，补丁已经撤掉。

## 许可与致谢

- 功能全部来自 baby（Yu9191）的 [Siri 大模型](https://github.com/githubdulong/Script/tree/master/BabyBackup/siri-llm)，MIT 许可，原版权声明保留在 [LICENSE](LICENSE)。本仓库只做小火箭适配，同样按 MIT 发布。
- 脚本里打包的 [@nsnanocat/util](https://github.com/NSNanoCat/util) 是 Apache-2.0，全文见 [licenses/NSNanoCat-util.txt](licenses/NSNanoCat-util.txt)，改动说明见 [NOTICE](NOTICE)。
- 本仓库只是脚本，不提供任何大模型服务，也不带任何密钥或中转地址：用哪家模型、用谁的密钥由使用者自己在设置面板里填，并自行遵守所用模型服务和所在地的规定。

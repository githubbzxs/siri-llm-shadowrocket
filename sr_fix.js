// 本文件是 baby「Siri 大模型」上游脚本（MIT，https://github.com/githubdulong/Script/tree/master/BabyBackup/siri-llm）的修改版，
// 内含 @nsnanocat/util（Apache-2.0，https://github.com/NSNanoCat/util）。
// 改动：开头插入下面这段补丁；util 里小火箭收尾分支的 $done(e) 换成 $done(__srEcho(e))。其余与上游一致。
//
// 小火箭补丁：在上游脚本交出结果（$done）之前，把回答正文在顶层再放一份。
// 小火箭的坑（iOS 27.3 真机抓日志确认）：http-request 脚本只要读过 $request.body（哪怕只是读一下），
// 用 $done({response}) 伪造的回答交到客户端时，正文会被换成请求自己的正文（客户端收到的字节数 = 请求正文字节数）。
// Siri 收到的是自己发出去的那段 JSON，解析不出回答，就报「抱歉，我无法从千问获取回答」。
// 顶层同时给 body / bodyBytes（= 回答正文）就能绕过：小火箭拿去顶替的正是这份。
// 没有 response（放行或改写请求）时原样不动。
var __srEcho = function (e) {
	try {
		var r = e && e.response;
		if (!r || typeof r !== "object") return e;
		if (r.body !== undefined && e.body === undefined) e.body = r.body;
		if (r.bodyBytes !== undefined && e.bodyBytes === undefined) e.bodyBytes = r.bodyBytes;
	} catch (x) {}
	return e;
};

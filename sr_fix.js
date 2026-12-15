// 小火箭补丁：在上游脚本交出响应（$done）之前做两件事。
// 1) 按 Siri 请求里的 response_format.json_schema 重写回答 JSON 的字段。
//    上游固定输出 {"content","suggestions","summary"}，但「写一段…」这类请求的格式要求是
//    content / summary / isRequestingUserInput 三个必填、不许多字段（strict），不符合时 Siri 一个字都不认，
//    报「千问不可用」。真机抓包确认（iOS 27.3）。
// 2) SSE / JSON 响应体的非 ASCII 字符转成 \uXXXX（JSON 里等价），字节数=字符数，避免长度相关的问题。
var __srSchema = function () {
	try {
		var b = globalThis.$request && $request.body;
		if (typeof b !== "string") return null;
		var f = JSON.parse(b).response_format, s = f && f.json_schema;
		return s && s.schema && s.schema.properties ? s : null;
	} catch (x) {
		return null;
	}
};
// 生成内容字段之后的其余成员（以逗号开头、以 } 结尾），字段和顺序按格式要求来
var __srRest = function (s, summary) {
	var sc = s.schema, cp = s.content_property || "content", p = sc.properties;
	var ord = sc["x-order"] || sc.required || Object.keys(p), out = "";
	for (var i = 0; i < ord.length; i++) {
		var k = ord[i];
		if (k === cp || !p[k]) continue;
		var ts = [].concat(p[k].type || []), v;
		if (k === "summary") v = summary;
		else if (ts.indexOf("array") >= 0) v = k === "suggestions" ? ["", "", ""] : [];
		else if (ts.indexOf("boolean") >= 0) v = false;
		else if (ts.indexOf("string") >= 0) v = "";
		else if (ts.indexOf("null") >= 0) v = null;
		else v = "";
		out += ", " + JSON.stringify(k) + ": " + JSON.stringify(v);
	}
	return out + "}";
};
var __srTail = /, "suggestions":\["", "", ""\], "summary": ("(?:[^"\\]|\\.)*")\}/;
var __srFixStr = function (str, s) {
	var m = str.match(__srTail);
	if (m) return str.replace(__srTail, function () { return __srRest(s, JSON.parse(m[1])); });
	// 画图的说明文字是一整段 JSON：{"content":…,"suggestions":…,"summary":…}
	var cp = s.content_property || "content";
	if (str.charAt(0) === "{" && str.indexOf('"suggestions"') > 0) {
		try {
			var o = JSON.parse(str);
			if (o && typeof o[cp] === "string") return "{" + JSON.stringify(cp) + ":" + JSON.stringify(o[cp]) + __srRest(s, o.summary || "");
		} catch (x) {}
	}
	return str;
};
var __srWalk = function (o, s) {
	if (typeof o === "string") return __srFixStr(o, s);
	if (Array.isArray(o)) return o.map(function (v) { return __srWalk(v, s); });
	if (o && typeof o === "object") { for (var k in o) o[k] = __srWalk(o[k], s); }
	return o;
};
var __srFix = function (e) {
	try {
		var r = e && e.response;
		if (!r || typeof r.body !== "string") return e;
		var s = __srSchema();
		if (!s) return e;
		r.body = r.body.split("\n\n").map(function (fr) {
			return fr.split("\n").map(function (ln) {
				if (ln.indexOf("data: ") !== 0) return ln;
				try { return "data: " + JSON.stringify(__srWalk(JSON.parse(ln.slice(6)), s)); } catch (x) { return ln; }
			}).join("\n");
		}).join("\n\n");
	} catch (x) {}
	return e;
};
var __srAscii = function (e) {
	try {
		var r = e && e.response;
		if (!r) return e;
		var h = r.headers || {}, n = {}, t = "";
		for (var k in h) { var l = k.toLowerCase(); n[l] = String(h[k]); if (l === "content-type") t = n[l]; }
		r.headers = n;
		if (typeof r.body === "string" && /event-stream|json/i.test(t))
			r.body = r.body.replace(/[\u0080-\uffff]/g, function (c) { return "\\u" + ("000" + c.charCodeAt(0).toString(16)).slice(-4); });
	} catch (x) {}
	return e;
};

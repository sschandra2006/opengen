use _native::{humanize_prose_impl, scan_ai_tells_impl};
use serde_json::{json, Value};
use std::env;
use std::fs;
use std::io::{self, BufRead, BufReader, BufWriter, Write};
use std::path::Path;
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};

const NATIVE_FAST_TOOLS: &[&str] = &[
    "audit_prose_native",
    "humanize_prose_native",
    "query_codebase_graph_native",
];

struct PythonWorker {
    _child: Child,
    stdin: BufWriter<ChildStdin>,
    stdout: BufReader<ChildStdout>,
}

impl PythonWorker {
    fn spawn() -> io::Result<Self> {
        let python_bin = env::var("OPENGEN_PYTHON").unwrap_or_else(|_| "python".to_string());
        let mut child = Command::new(python_bin)
            .args(["-m", "opengen.mcp.server"])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit())
            .spawn()?;
        let stdin = BufWriter::new(child.stdin.take().expect("piped stdin"));
        let stdout = BufReader::new(child.stdout.take().expect("piped stdout"));
        Ok(Self { _child: child, stdin, stdout })
    }

    fn forward(&mut self, line: &str) -> io::Result<Option<String>> {
        self.stdin.write_all(line.as_bytes())?;
        self.stdin.write_all(b"\n")?;
        self.stdin.flush()?;
        let mut resp = String::new();
        let bytes = self.stdout.read_line(&mut resp)?;
        if bytes == 0 {
            return Ok(None);
        }
        Ok(Some(resp.trim_end_matches(['\r', '\n']).to_string()))
    }
}

fn handle_native_tool(name: &str, args: &Value) -> Value {
    match name {
        "humanize_prose_native" => {
            let text = args.get("text").and_then(|v| v.as_str()).unwrap_or("");
            json!({ "clean_text": humanize_prose_impl(text), "backend": "rust_aho_corasick" })
        }
        "audit_prose_native" => {
            let text = args.get("text").and_then(|v| v.as_str()).unwrap_or("");
            let (tells, count) = scan_ai_tells_impl(text);
            json!({ "passed": count == 0, "tells": tells, "count": count, "backend": "rust_aho_corasick" })
        }
        "query_codebase_graph_native" => {
            let term = args.get("term").and_then(|v| v.as_str()).unwrap_or("").to_lowercase();
            let graph_path = Path::new(".planning/graphs/codebase_graph.json");
            let raw = fs::read_to_string(graph_path).unwrap_or_else(|_| "{}".to_string());
            let parsed: Value = serde_json::from_str(&raw).unwrap_or_else(|_| json!({}));
            let nodes = parsed.get("nodes").and_then(|v| v.as_object());
            let matches: Vec<String> = nodes
                .map(|map| map.keys().filter(|k| k.to_lowercase().contains(&term)).take(20).cloned().collect())
                .unwrap_or_default();
            json!({ "term": term, "matches": matches, "backend": "rust_native_graph" })
        }
        _ => json!({ "error": "unknown native tool" }),
    }
}

pub fn handle_jsonrpc_local_or_native(req: &Value) -> Option<Value> {
    let req_id = req.get("id")?;
    let method = req.get("method").and_then(|v| v.as_str()).unwrap_or("");
    match method {
        "initialize" => Some(json!({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": { "tools": { "listChanged": false } },
                "serverInfo": { "name": "opengen-mcp-rust", "version": "1.1.0" }
            }
        })),
        "ping" => Some(json!({ "jsonrpc": "2.0", "id": req_id, "result": {} })),
        "tools/call" => {
            let params = req.get("params")?;
            let t_name = params.get("name").and_then(|v| v.as_str()).unwrap_or("");
            if NATIVE_FAST_TOOLS.contains(&t_name) {
                let args = params.get("arguments").cloned().unwrap_or_else(|| json!({}));
                let out = handle_native_tool(t_name, &args);
                Some(json!({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": { "content": [{ "type": "text", "text": out.to_string() }] }
                }))
            } else {
                None
            }
        }
        _ => None,
    }
}

const MINIMAL_TOOLS: &[&str] = &[
    "generate_document", "generate_presentation", "generate_image",
    "generate_diagram", "generate_audio", "generate_ui",
    "generate_spreadsheet", "generate_code", "audit_prose_native",
];
const DOCS_TOOLS: &[&str] = &[
    "generate_document", "generate_presentation", "generate_spreadsheet",
    "generate_diagram", "generate_handwriting", "audit_prose_native", "humanize_prose_native",
];
const MEDIA_TOOLS: &[&str] = &[
    "generate_image", "edit_image", "generate_diagram", "generate_audio",
    "generate_video", "generate_reels", "create_carousel", "create_thumbnail", "create_meme",
];
const CODE_TOOLS: &[&str] = &[
    "generate_code", "generate_ui", "generate_diagram", "query_codebase_graph_native",
    "audit_prose_native",
];

pub fn filter_tools_list(resp: &Value, profile: &str) -> Value {
    let prof = profile.trim().to_lowercase();
    let allow: Option<&[&str]> = match prof.as_str() {
        "minimal" => Some(MINIMAL_TOOLS),
        "docs" => Some(DOCS_TOOLS),
        "media" => Some(MEDIA_TOOLS),
        "code" => Some(CODE_TOOLS),
        _ => None,
    };
    let Some(allowed) = allow else {
        return resp.clone();
    };
    let mut out = resp.clone();
    if let Some(tools) = out.pointer_mut("/result/tools").and_then(|v| v.as_array_mut()) {
        tools.retain(|t| {
            t.get("name")
                .and_then(|n| n.as_str())
                .map(|name| allowed.contains(&name))
                .unwrap_or(false)
        });
    }
    out
}

fn main() {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out = BufWriter::new(stdout.lock());
    let mut worker: Option<PythonWorker> = None;

    for line_res in stdin.lock().lines() {
        let Ok(line) = line_res else { break };
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let Ok(req) = serde_json::from_str::<Value>(trimmed) else {
            let err = json!({ "jsonrpc": "2.0", "error": { "code": -32700, "message": "Parse error" } });
            let _ = writeln!(out, "{err}");
            let _ = out.flush();
            continue;
        };

        if let Some(resp) = handle_jsonrpc_local_or_native(&req) {
            let _ = writeln!(out, "{resp}");
            let _ = out.flush();
            continue;
        }

        if worker.is_none() {
            match PythonWorker::spawn() {
                Ok(w) => worker = Some(w),
                Err(e) => {
                    let id = req.get("id").cloned().unwrap_or(Value::Null);
                    let err = json!({ "jsonrpc": "2.0", "id": id, "error": { "code": -32001, "message": format!("Python worker failed: {e}") } });
                    let _ = writeln!(out, "{err}");
                    let _ = out.flush();
                    continue;
                }
            }
        }

        if let Some(w) = worker.as_mut() {
            if let Ok(Some(resp_line)) = w.forward(trimmed) {
                let is_tools_list = req.get("method").and_then(|v| v.as_str()) == Some("tools/list");
                let final_line = if is_tools_list {
                    let profile = env::var("OPENGEN_MCP_PROFILE").unwrap_or_else(|_| "full".to_string());
                    serde_json::from_str::<Value>(&resp_line)
                        .map(|v| filter_tools_list(&v, &profile).to_string())
                        .unwrap_or(resp_line)
                } else {
                    resp_line
                };
                let _ = writeln!(out, "{final_line}");
                let _ = out.flush();
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_initialize_and_native_tools_without_python() {
        let init_req = json!({ "jsonrpc": "2.0", "id": 1, "method": "initialize" });
        let init_resp = handle_jsonrpc_local_or_native(&init_req).expect("handled locally");
        assert_eq!(init_resp["result"]["serverInfo"]["name"], "opengen-mcp-rust");

        let hum_req = json!({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": { "name": "humanize_prose_native", "arguments": { "text": "Delve into synergy!" } }
        });
        let hum_resp = handle_jsonrpc_local_or_native(&hum_req).expect("native fast path");
        let txt = hum_resp["result"]["content"][0]["text"].as_str().unwrap();
        assert!(!txt.to_lowercase().contains("delve"));
    }

    #[test]
    fn test_filter_tools_list_minimal_vs_full() {
        let mut tools = Vec::new();
        for name in [
            "generate_document", "generate_presentation", "generate_image",
            "generate_diagram", "generate_audio", "generate_ui",
            "generate_spreadsheet", "generate_code", "generate_3d",
            "create_meme", "create_carousel", "create_thumbnail",
            "generate_handwriting", "generate_video", "generate_reels",
            "audit_prose_native",
        ] {
            tools.push(json!({ "name": name, "description": "tool" }));
        }
        let resp = json!({ "jsonrpc": "2.0", "id": 3, "result": { "tools": tools } });
        let minimal = filter_tools_list(&resp, "minimal");
        let min_len = minimal["result"]["tools"].as_array().unwrap().len();
        assert!(min_len > 0 && min_len <= 10, "minimal profile must expose <=10 tools, got {min_len}");

        let full = filter_tools_list(&resp, "full");
        assert_eq!(full["result"]["tools"].as_array().unwrap().len(), 16);
    }
}

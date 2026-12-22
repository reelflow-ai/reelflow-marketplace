"""Optional read-only QA via the locally authorized Codex app-server. No model turn."""
import json
import signal
import subprocess
import sys
from contextlib import contextmanager

SERVER = "reelflow-test"
ORIGIN = "https://mcp-test.reelflow.ai"
ALLOWED = {"list_models", "list_projects", "list_canvases", "get_canvas"}


@contextmanager
def client():
    process = subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, text=True)

    def send(message):
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()

    def rpc(method, **params):
        send(dict(id=1, method=method, params=params))
        for line in process.stdout:
            reply = json.loads(line)
            if "method" in reply:
                if "id" in reply:
                    send(dict(id=reply["id"], error=dict(code=-32601, message="unsupported")))
                continue
            if "error" in reply:
                raise RuntimeError(f"RPC failed: {method}")
            return reply["result"]
        raise RuntimeError("Codex app-server closed")

    try:
        rpc("initialize", clientInfo=dict(name="reelflow_qa", title="ReelFlow QA", version="0.4.0"),
            capabilities=dict(experimentalApi=True))
        send(dict(method="initialized"))
        yield rpc
    finally:
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def probe(rpc):
    tid = rpc("thread/start", ephemeral=True, sandbox="read-only")["thread"]["id"]
    servers = rpc("mcpServerStatus/list", threadId=tid, serverName=SERVER)["data"]
    if len(servers) != 1 or servers[0]["name"] != SERVER or servers[0]["httpOrigin"] != ORIGIN:
        raise RuntimeError("Unexpected registration")
    server = servers[0]
    if not ALLOWED.issubset(server["tools"]):
        error = str(server.get("toolsError"))
        if "OAuth" in error:
            raise RuntimeError("OAuth failed" + (" (invalid_request)" if "invalid_request" in error else ""))
        raise RuntimeError("Read tools unavailable")

    def read(name, **args):
        if name not in ALLOWED:
            raise RuntimeError("Read-only scope")
        reply = rpc("mcpServer/tool/call", threadId=tid, server=SERVER, tool=name, arguments=args)
        if reply.get("isError") or not isinstance(reply.get("structuredContent"), dict):
            raise RuntimeError(f"Unable to verify {name}")
        return reply["structuredContent"]

    models = read("list_models")["items"]
    projects = read("list_projects")["items"]
    result = dict(models=len(models), projects=len(projects), canvas_checked=False,
                  run_node_exposed="run_node" in server["tools"])
    if projects:
        canvases = read("list_canvases", project_id=projects[0]["project_id"])["items"]
        if canvases:
            scope = {k: canvases[0][k] for k in ("workspace_id", "canvas_id")}
            snapshot = read("get_canvas", **scope)
            if any(snapshot[k] != v for k, v in scope.items()) or not snapshot.get("document_revision"):
                raise RuntimeError("Unexpected scope or missing version")
            result.update(canvas_checked=True, prompt_visible=any(
                "prompt" in (node.get("config") or {}) for node in snapshot["nodes"]))
    return result


if __name__ == "__main__":
    def timeout(*_):
        raise TimeoutError
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(60)
    try:
        with client() as rpc:
            print(json.dumps(probe(rpc)))
    except RuntimeError as exc:
        sys.exit(str(exc))
    except (OSError, KeyError, ValueError, TypeError, IndexError):
        sys.exit("Read-only probe unavailable or incompatible response")

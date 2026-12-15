#!/usr/bin/env python3
"""Local bridge: gnokey JSON-RPC POST (localhost) -> Onyx RPC GET endpoints.

Why: gnokey's TLS breaks through this VM's egress proxy, and POSTs to the
RPC root hang ~60s in the proxy, while GETs are fast. Tendermint2 RPC
supports GET /abci_query and GET /broadcast_tx_commit, so this bridge
translates gnokey's JSON-RPC POSTs into those GETs and wraps the reply.
"""
import base64, json, os, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = os.environ.get("RPC_UPSTREAM", "https://rpc.onyx.testnets.gno.land:443")
PORT = int(os.environ.get("RPC_BRIDGE_PORT", "26658"))

def upstream_get(path, params):
    url = UPSTREAM + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=55) as r:
        return json.loads(r.read())

def translate(method, params):
    if method == "abci_query":
        q = {"path": json.dumps(params.get("path", ""))}
        data = params.get("data") or ""
        if data:
            # gnokey sends data base64-encoded; GET wants 0x-hex
            try:
                raw = base64.b64decode(data)
                q["data"] = "0x" + raw.hex()
            except Exception:
                q["data"] = data
        if params.get("height"):
            q["height"] = str(params["height"])
        if params.get("prove"):
            q["prove"] = "true"
        return upstream_get("/abci_query", q)
    if method in ("broadcast_tx_commit", "broadcast_tx_sync", "broadcast_tx_async"):
        tx = params.get("tx", "")
        raw = base64.b64decode(tx) if tx else b""
        return upstream_get("/" + method, {"tx": "0x" + raw.hex()})
    if method == "status":
        return upstream_get("/status", {})
    raise ValueError(f"unsupported method {method}")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_GET(self):
        try:
            out = upstream_get(self.path, {})
            body = json.dumps(out).encode()
            code = 200
        except Exception as e:
            body, code = str(e).encode(), 502
        self._reply(code, body)
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        # Passthrough POST upstream (fast again); GET-translate as fallback
        # for small query methods if the POST path stalls.
        try:
            req = urllib.request.Request(UPSTREAM + self.path, data=raw, method="POST",
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=50) as r:
                body, code = r.read(), r.status
        except Exception:
            try:
                parsed = json.loads(raw)
                out = translate(parsed.get("method", ""), parsed.get("params") or {})
                out["id"] = parsed.get("id", "")
                body, code = json.dumps(out).encode(), 200
            except Exception as e:
                body = json.dumps({"jsonrpc": "2.0", "id": "",
                                    "error": {"code": -32000, "message": str(e)}}).encode()
                code = 200
        self._reply(code, body)
    def _reply(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    print(f"bridge 127.0.0.1:{PORT} -> {UPSTREAM} (POST->GET translate)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()

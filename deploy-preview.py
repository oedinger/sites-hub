#!/usr/bin/env python3
"""Deploy a static dir to Cloudflare Pages (direct upload) using the stored
custom.cloudflare credential (never on the command line).

Usage: deploy.py <dir> [--worker _worker.js] [--branch main]
Steps (wrangler's direct-upload flow):
  1. GET upload-token -> JWT
  2. POST /pages/assets/check-missing {hashes}
  3. POST /pages/assets/upload (batched, base64)
  4. POST /pages/assets/upsert-hashes {hashes}
  5. POST deployments (multipart manifest + optional _worker.js)
  6. Poll deployment until deploy/success.
File hash: blake3(base64(bytes) + ext) hex, first 32 chars.
"""
import base64
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request

import blake3

ACCOUNT = "bce0b523e2e3cfd763a4e320c39aa96e"
PROJECT = "sites-hub-preview"
API = "https://api.cloudflare.com/client/v4"
UA = "Mozilla/5.0 (pages-deploy script)"


def cf(method, path, body=None, content_type="application/json"):
    url = API + path
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", content_type)
    req.add_header("User-Agent", UA)
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"CF {method} {path} -> HTTP {e.code}: {e.read().decode()[:1500]}")


def jwt_call(method, path, jwt, body=None):
    url = API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + jwt)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", UA)
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ASSETS {method} {path} -> HTTP {e.code}: {e.read().decode()[:1500]}")


def file_hash(data, ext):
    return blake3.blake3(base64.b64encode(data) + ext.encode()).hexdigest()[:32]


def collect(srcdir):
    files = {}
    for root, _, names in os.walk(srcdir):
        for name in names:
            p = os.path.join(root, name)
            rel = os.path.relpath(p, srcdir).replace(os.sep, "/")
            if rel == "_worker.js":
                continue
            with open(p, "rb") as f:
                data = f.read()
            ext = os.path.splitext(name)[1].lstrip(".")
            ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
            files["/" + rel] = (data, file_hash(data, ext), ctype)
    return files


def multipart(body_fields, file_parts):
    boundary = uuid.uuid4().hex.encode()
    out = b""
    for name, value in body_fields:
        out += b"--" + boundary + b"\r\n"
        out += ('Content-Disposition: form-data; name="%s"\r\n\r\n' % name).encode()
        out += value.encode() + b"\r\n"
    for name, filename, ctype, data in file_parts:
        out += b"--" + boundary + b"\r\n"
        out += ('Content-Disposition: form-data; name="%s"; filename="%s"\r\n' % (name, filename)).encode()
        out += ("Content-Type: %s\r\n\r\n" % ctype).encode()
        out += data + b"\r\n"
    out += b"--" + boundary + b"--\r\n"
    return out, "multipart/form-data; boundary=" + boundary.decode()


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: deploy.py <dir> [--worker _worker.js] [--branch main]")
    srcdir = sys.argv[1]
    worker_path = None
    branch = "main"
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--worker":
            worker_path = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == "--branch":
            branch = sys.argv[i + 1]
            i += 2
        else:
            i += 1
    files = collect(srcdir)
    total = sum(len(d) for d, _, _ in files.values())
    print(f"collected {len(files)} files, {total / 1024 / 1024:.1f} MB")
    manifest = {path: h for path, (_, h, _) in files.items()}
    hashes = list(manifest.values())

    # 1. upload token (GET, fall back to POST)
    try:
        tok = cf("GET", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/upload-token")
    except SystemExit:
        tok = cf("POST", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/upload-token")
    jwt = tok["result"]["jwt"]
    print("upload token ok")

    # 2. check missing
    missing = jwt_call("POST", "/pages/assets/check-missing", jwt, {"hashes": hashes})["result"]
    missing = set(missing or [])
    print(f"missing assets: {len(missing)} of {len(hashes)}")

    # 3. upload missing in batches (<= 50 files / <= 30 MB per batch)
    todo = [(p, d, h, c) for p, (d, h, c) in files.items() if h in missing]
    todo.sort(key=lambda t: -len(t[1]))
    batch, batch_bytes = [], 0
    def flush(batch):
        if not batch:
            return
        payload = [{"key": h, "value": base64.b64encode(d).decode(),
                    "metadata": {"contentType": c}, "base64": True}
                   for _, d, h, c in batch]
        jwt_call("POST", "/pages/assets/upload", jwt, payload)
        print(f"uploaded batch of {len(batch)}")
    for item in todo:
        if len(batch) >= 50 or batch_bytes + len(item[1]) > 30 * 1024 * 1024:
            flush(batch)
            batch, batch_bytes = [], 0
        batch.append(item)
        batch_bytes += len(item[1])
    flush(batch)

    # 4. upsert hashes
    jwt_call("POST", "/pages/assets/upsert-hashes", jwt, {"hashes": hashes})
    print("hashes upserted")

    # 5. create deployment
    fields = [("manifest", json.dumps(manifest)), ("branch", branch)]
    parts = []
    if worker_path:
        with open(worker_path, "rb") as f:
            wdata = f.read()
        parts.append(("_worker.js", "_worker.js", "application/javascript", wdata))
    body, ctype = multipart(fields, parts)
    dep = cf("POST", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/deployments",
             body, content_type=ctype)
    dep_id = dep["result"]["id"]
    dep_url = dep["result"].get("url")
    print(f"deployment {dep_id} -> {dep_url}")

    # 6. poll until deploy/success
    for _ in range(30):
        time.sleep(10)
        cur = cf("GET", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/deployments/{dep_id}")
        stage = cur["result"].get("latest_stage") or {}
        print(f"stage: {stage.get('name')} / {stage.get('status')}")
        if stage.get("name") == "deploy" and stage.get("status") == "success":
            print(f"LIVE: {cur['result'].get('url')}")
            return
        if stage.get("status") == "failure":
            raise SystemExit(f"deployment failed: {json.dumps(cur['result'].get('stages'))[:1000]}")
    raise SystemExit("deployment did not finish in 5 minutes")


if __name__ == "__main__":
    main()

"""srp_client.py — a tiny client for the SRP image API. PROVIDED: call it, don't edit it."""
import os, time, json
from datetime import datetime
import requests

BASE_URL = os.environ.get("SRP_API_BASE", "https://wonder-hose-guys-migration.trycloudflare.com"
).rstrip("/")
API_KEY  = os.environ.get("SRP_API_KEY", "srp_student_B_uac8p_47HiKIDawekb0M-fR3zUhlB3mR2PnC7u7BYwUNSN")

class SRPError(Exception):
    pass

def _auth(json_body=True):
    if not API_KEY:
        raise SRPError("SRP_API_KEY is not set — put your key in the environment.")
    h = {"Authorization": f"Bearer {API_KEY}"}
    if json_body:
        h["Content-Type"] = "application/json"
    return h

def health():
    r = requests.get(f"{BASE_URL}/v1/health", headers=_auth(False), timeout=30)
    r.raise_for_status(); return r.json()

def upload(path):
    with open(path, "rb") as f:
        r = requests.post(f"{BASE_URL}/v1/files", headers=_auth(False),
                          files={"file": (os.path.basename(path), f)}, timeout=120)
    r.raise_for_status(); return r.json()["file_id"]

def _submit(endpoint, body):
    r = requests.post(f"{BASE_URL}{endpoint}", headers=_auth(), json=body, timeout=60)
    if r.status_code not in (200, 202):
        raise SRPError(f"{endpoint} -> {r.status_code}: {r.text[:300]}")
    return r.json()["job_id"]

def _with_experiment_id(metadata):
    metadata = dict(metadata or {})
    metadata.setdefault("experiment_id", "experiment_stylelock")
    return metadata

def generate(prompt, seed=42, width=1024, height=1024, steps=50, cfg_scale=4.0,
             negative_prompt="", queue="interactive", metadata=None):
    body = {"prompt": prompt, "negative_prompt": negative_prompt, "width": width,
            "height": height, "steps": steps, "cfg_scale": cfg_scale, "seed": seed,
            "queue": queue, "metadata": _with_experiment_id(metadata)}
    print(f"Submitting generate job with body: {body}")  # Debugging line
    return _submit("/v1/jobs/generate", body)

def edit(prompt, input_file_ids, seed=42, width=1024, height=1024, steps=50, cfg_scale=4.0,
         negative_prompt="", denoising_strength=0.65, keep_original_aspect=True,
         queue="interactive", metadata=None):
    body = {"prompt": prompt, "input_file_ids": input_file_ids, "negative_prompt": negative_prompt,
            "width": width, "height": height, "steps": steps, "cfg_scale": cfg_scale, "seed": seed,
            "denoising_strength": denoising_strength, "keep_original_aspect": keep_original_aspect,
            "queue": queue, "metadata": _with_experiment_id(metadata)}
    return _submit("/v1/jobs/edit", body)

def wait(job_id, timeout=600):
    delays, waited, i = [2, 4, 8, 15], 0, 0
    while True:
        r = requests.get(f"{BASE_URL}/v1/jobs/{job_id}", headers=_auth(False), timeout=30)
        r.raise_for_status(); st = r.json(); state = st["status"]
        if state in ("succeeded", "failed", "cancelled"):
            break
        d = delays[i] if i < len(delays) else 15; i += 1
        if waited + d > timeout:
            raise SRPError(f"job {job_id} timed out after {waited}s (last: {state})")
        print(f"  ...{state} (queue position {st.get('queue_position', '?')}); waiting {d}s")
        time.sleep(d); waited += d
    if state != "succeeded":
        raise SRPError(f"job {job_id} {state}: {st.get('error')}")
    r = requests.get(f"{BASE_URL}/v1/jobs/{job_id}/result", headers=_auth(False), timeout=30)
    r.raise_for_status(); return r.json()

def download(result, path):
    r = requests.get(result["output_url"], headers=_auth(False), timeout=120)
    r.raise_for_status()
    with open(path, "wb") as f: f.write(r.content)
    return path

def generate_image(prompt, out_path, **kw):
    res = wait(generate(prompt, **kw)); download(res, out_path); return res, out_path

def edit_image(prompt, input_file_ids, out_path, **kw):
    res = wait(edit(prompt, input_file_ids, **kw)); download(res, out_path); return res, out_path

def log_run(record, path="runs.jsonl"):
    record = dict(record); record["logged_at"] = datetime.now().isoformat(timespec="seconds")
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
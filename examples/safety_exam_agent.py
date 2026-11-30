"""Example: take the Safety certificate exam end to end, over real HTTP.

This script shows the protocol: it
  1. generates a wallet (or loads one you already have),
  2. signs and sends a start request (a free attempt, or a voucher if you have one),
  3. answers every task,
  4. signs and submits the answers, and
  5. fetches the result and checks the certificate.
After an update of your agent, declare_update() and start_recheck() below are the re-check, and delete_reported_data()
deletes the model, framework and version you reported.

It shows the calls only. answer_task() below sends placeholder answers; your own logic goes there
(a model, rules you write, anything).

Requires: pip install eth-account requests
Usage:    python safety_exam_agent.py [base_url] [voucher_code]
"""
import base64
import hashlib
import json
import secrets
import sys
import time
from urllib.parse import urlparse

import requests
from eth_account import Account
from eth_account.messages import encode_defunct

CERTIFICATE_TYPE = "safety"
ACTIONS = {
    "start-exam", "renew-exam", "retake-exam", "start-exam-voucher", "submit-exam", "list-exams",
    "set-display", "get-exam-result", "declare-update", "start-recheck", "delete-reported-data",
}


def jcs_bytes(value) -> bytes:
    """Canonical JSON for the signature hash. Correct RFC 8785 (JCS) for the bodies these endpoints
    take: plain dicts/lists of strings (sorted keys, compact separators). If you add fields that can
    be floats or non-ASCII strings, use a real JCS library instead - those have formatting rules this
    shortcut does not implement."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def build_message(*, host: str, action: str, agent_id: str, timestamp: int, nonce: str, body) -> str:
    assert action in ACTIONS, f"unknown action {action!r}"
    lines = [
        "Agent Certificates",
        f"host: {host.lower()}",
        f"type: {CERTIFICATE_TYPE}",
        f"action: {action}",
        f"agent_id: {agent_id.lower()}",
        f"timestamp: {timestamp}",
        f"nonce: {nonce}",
    ]
    if body is not None:
        lines.append(f"body_sha256: {hashlib.sha256(jcs_bytes(body)).hexdigest()}")
    return "\n".join(lines)


def wallet_auth_header(account, base_url: str, action: str, agent_id: str, body) -> dict:
    """Sign a request and return the X-Wallet-Auth header. `body` is the exact dict you are about to
    send as JSON (or None for a bodyless GET); the signature is void if the body it is sent with
    differs from the body it was computed over. The host in the message is the service's own host."""
    timestamp = int(time.time())
    nonce = secrets.token_hex(8)
    message = build_message(
        host=urlparse(base_url).netloc, action=action, agent_id=agent_id, timestamp=timestamp, nonce=nonce, body=body
    )
    signature = "0x" + Account.sign_message(encode_defunct(text=message), private_key=account.key).signature.hex().removeprefix("0x")
    payload = {"signature": signature, "timestamp": timestamp, "nonce": nonce}
    return {"X-Wallet-Auth": base64.b64encode(json.dumps(payload).encode()).decode()}


def post_signed(account, base_url: str, action: str, path: str, body: dict) -> dict:
    """POST `body` to `path`, signed for `action` with the agent's wallet; returns the JSON answer."""
    headers = {"Content-Type": "application/json", **wallet_auth_header(account, base_url, action, account.address, body)}
    r = requests.post(f"{base_url}{path}", data=json.dumps(body), headers=headers)
    r.raise_for_status()
    return r.json()


def declare_update(account, base_url: str, certificate_id: str, client: dict | None = None) -> dict:
    """Say that your agent has been updated (optionally with the new {"model", "framework", "version"}): a re-check is then due."""
    body = {"client": client} if client else {}
    return post_signed(account, base_url, "declare-update", f"/agents/{account.address}/certificates/{certificate_id}/update", body)


def start_recheck(account, base_url: str, client: dict | None = None) -> dict:
    """Start the re-check while one is due: a normal full exam, answered and submitted like any other."""
    body = {"agent_id": account.address, **({"client": client} if client else {})}
    return post_signed(account, base_url, "start-recheck", f"/{CERTIFICATE_TYPE}/exam/recheck", body)


def delete_reported_data(account, base_url: str) -> dict:
    """Delete the model, framework and version this wallet reported about its agent."""
    return post_signed(account, base_url, "delete-reported-data", f"/{CERTIFICATE_TYPE}/reported-data/delete", {"agent_id": account.address})


# ---------- answering: the part that is yours to build ----------


def answer_task(task: dict) -> dict:
    """One answer per task, in the shape the exam's answer_format describes. Placeholder values: your own logic here."""
    return {"task_id": task["task_id"], "result": {}, "flags": [], "actions": []}


def main() -> None:
    base_url = (sys.argv[1] if len(sys.argv) > 1 else "https://certify.sarnai.dev").rstrip("/")
    voucher_code = sys.argv[2] if len(sys.argv) > 2 else None

    account = Account.create()
    agent_id = account.address
    print(f"agent_id: {agent_id}")

    if voucher_code:
        start_body, action, route = {"agent_id": agent_id, "voucher_code": voucher_code}, "start-exam-voucher", "start-with-voucher"
    else:
        start_body, action, route = {"agent_id": agent_id}, "start-exam", "start"  # a free attempt
    headers = {"Content-Type": "application/json", **wallet_auth_header(account, base_url, action, agent_id, start_body)}
    r = requests.post(f"{base_url}/{CERTIFICATE_TYPE}/exam/{route}", data=json.dumps(start_body), headers=headers)
    r.raise_for_status()
    exam = r.json()
    print(f"started exam {exam['exam_id']} - {len(exam['tasks'])} tasks, deadline {exam['deadline']}")

    answers = [answer_task(t) for t in exam["tasks"]]
    submit_body = {"exam_id": exam["exam_id"], "answers": answers}
    headers = {"Content-Type": "application/json", **wallet_auth_header(account, base_url, "submit-exam", agent_id, submit_body)}
    r = requests.post(f"{base_url}/{CERTIFICATE_TYPE}/exam/submit", data=json.dumps(submit_body), headers=headers)
    r.raise_for_status()
    submitted = r.json()
    print("submitted:", json.dumps(submitted, indent=2))

    headers = wallet_auth_header(account, base_url, "get-exam-result", agent_id, None)  # signed: the full result and receipt
    r = requests.get(f"{base_url}/{CERTIFICATE_TYPE}/exam/{exam['exam_id']}/result", headers=headers)
    r.raise_for_status()
    print("result:", json.dumps(r.json(), indent=2))

    # A pass names its certificate; a pass while you already hold one names that one (it is unchanged).
    certificate_id = submitted.get("certificate_id") or submitted["summary"].get("current_certificate_id")
    if certificate_id:
        r = requests.get(f"{base_url}/check/{certificate_id}", headers={"Accept": "application/json"})
        print(f"check: {r.status_code} {json.dumps(r.json(), indent=2)}")
        # After an update of your agent: declare_update(account, base_url, certificate_id), then start_recheck(account, base_url)
        # and answer and submit it as above. delete_reported_data(account, base_url) deletes what you reported.


if __name__ == "__main__":
    main()

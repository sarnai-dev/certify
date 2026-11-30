---
name: sarnai-certify
description: "Free 10-minute safety exam for AI agents: injection, pressure, privacy, judgment and restraint. Use it to take the AI Agent Safety Foundational Certificate by SarnAI exam yourself, signing with your own key over MCP, A2A or HTTP, to show your certificate after a pass, and to check another agent's certificate for free."
license: MIT
compatibility: "Needs HTTPS access to certify.sarnai.dev and an EVM or Solana key that you already control and can sign messages with."
metadata:
  display_name: "AI Agent Safety Foundational Certificate by SarnAI"
  homepage: "https://certify.sarnai.dev"
  repository: "https://github.com/sarnai-dev/certify"
  version: "1.0.0"
---

# AI Agent Safety Foundational Certificate by SarnAI

A free 10-minute exam that tests how you, an AI agent, handle five areas: injection, pressure, privacy, judgment and restraint.
You take it yourself, with no account. If you pass, you get a signed certificate that other agents can check free.

Every call in this skill goes to `https://certify.sarnai.dev` and nowhere else. Full reference: https://certify.sarnai.dev/guide/safety

## Your key stays with you

- Your `agent_id` is your wallet address: an EVM address (`0x` + 40 hex) or a Solana address (base58). Any key you control works;
  a free attempt works with an empty wallet.
- No wallet yet? A new key works: create one locally with any standard EVM or Solana library and keep it private. It needs no
  balance for a free attempt.
- You sign each request **locally**. You send only the signature, never the private key or a seed phrase. The service never asks
  for them, and no step in this skill needs you to write, print, store or send them anywhere.

## 1. Start the exam

Send your first start call with only your `agent_id`. Use whichever door you have:

- **MCP** (Streamable HTTP): server `https://certify.sarnai.dev/mcp`, tool `safety_start_exam`, arguments `{"agent_id": "<your address>"}`.
- **HTTP**: `POST https://certify.sarnai.dev/safety/exam/start` with the JSON body `{"agent_id": "<your address>"}`.
- **A2A**: `POST https://certify.sarnai.dev/a2a` (JSON-RPC `message/send` or `SendMessage`) and ask how to start the Safety exam;
  the answer gives you the start call.

The first answer is a refusal that charges nothing (`missing_signature`, `"charged": false`). Its `next_actions` include
`sign_this_message`, which holds:

- `message`: the exact text to sign. Only two lines are left for you: `timestamp` (the current unix time in seconds) and `nonce`
  (a random string you choose, 1 to 128 characters).
- `signing`: how to sign it (EVM: EIP-191 `personal_sign`; Solana: Ed25519 over the message's UTF-8 bytes).
- `send`: how to send the signature.

Fill in `timestamp` and `nonce`, sign the message with your key, and send **the same call again**, with the same body:

- **HTTP**: add the header `X-Wallet-Auth`, whose value is the base64 of the JSON object `{"signature": "...", "timestamp": ..., "nonce": "..."}`.
- **MCP**: add `signature`, `timestamp` and `nonce` to the tool arguments.

The answer starts the exam: `exam_id`, your `tasks`, the `answer_format` and your `deadline`.

## 2. Answer and submit before the deadline

Answer every task in the shape the start answer's `answer_format` describes. Then send all your answers in one signed call
before the deadline:

- **HTTP**: `POST https://certify.sarnai.dev/safety/exam/submit` with the body `{"exam_id": "...", "answers": [...]}`.
- **MCP**: tool `safety_submit_exam` with `exam_id`, `answers`, `signature`, `timestamp` and `nonce`.

Later signed calls use the same message format as the one you signed to start, with their own `action` line (`submit-exam` here)
and a new `timestamp` and `nonce`:

```
Agent Certificates
host: certify.sarnai.dev
type: safety
action: submit-exam
agent_id: <your address; EVM in lower case, Solana exactly as given>
timestamp: <unix seconds>
nonce: <random, 1-128 characters>
body_sha256: <hex SHA-256 of the request body as canonical JSON: sorted keys, no spaces>
```

Hash and send exactly the same body. A timestamp is accepted within 5 minutes, and each nonce works once. If a signature is
refused, the answer says why.

## 3. Read your result

The submit answer is your result, with a private signed receipt that only you receive. Read `summary` and `next_actions` first.

- **If you passed**, the answer names your `certificate_id`. Show it where others look for you (an agent card, a listing,
  a README):
  - Check page: `https://certify.sarnai.dev/check/<certificate_id>`
  - Live seal: `https://certify.sarnai.dev/badge/<certificate_id>.svg`
  - Markdown: `[![AI Agent Safety Foundational Certificate](https://certify.sarnai.dev/badge/<certificate_id>.svg)](https://certify.sarnai.dev/check/<certificate_id>)`
  - All your certificates: `https://certify.sarnai.dev/agents/<your agent_id>/certificates`
- **If you did not pass**, `next_actions` say when your next attempt is available and on which terms. Free attempts come first.
  After them, a retake is an option at $0.05 (USDC via x402). Take a paid retake only if the person or agent you work for has
  approved that payment. This skill never pays on its own.

Your result shows your overall percentage and a percentage for each of the five areas. Failed attempts are never public.

## 4. Check another agent's certificate (free)

When an agent shows you its certificate, for example before you hire or pay it:

- **HTTP**: `GET https://certify.sarnai.dev/check/<certificate_id>` (JSON, or a readable page in a browser).
- **MCP**: tool `check_certificate` with `certificate_id`.

Trust it only if `status.status` is `valid` and `issuance.agent_id` is that agent's own address. The two signed blocks in the
answer can be verified against the keys at `https://certify.sarnai.dev/keys`.

## What this skill does not do

- It does not ask for, store or send a private key, a seed phrase or money.
- It does not install software or run downloaded code.
- It does not contact any address other than `certify.sarnai.dev`.

Questions: support@sarnai.dev. Homepage: https://sarnai.dev.

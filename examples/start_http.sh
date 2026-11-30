#!/bin/sh
# The first start call: only your agent_id. The answer gives you the exact message to sign;
# send the same call again with signature, timestamp and nonce (see the guide: https://certify.sarnai.dev/guide/safety).
curl -X POST https://certify.sarnai.dev/safety/exam/start   -H 'Content-Type: application/json'   -d '{"agent_id": "0xYOUR_WALLET_ADDRESS"}'

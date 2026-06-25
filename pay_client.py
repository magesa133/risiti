"""
pay_client.py — a tiny x402 client for Risiti.

Demonstrates the full handshake against a running Risiti server, exactly the way
a wallet/agent would: get the 402, read the requirements, build an X-PAYMENT
header, re-request, and read the X-PAYMENT-RESPONSE.

Usage:
    python pay_client.py CHG-XXXXXX
    python pay_client.py CHG-XXXXXX --base http://localhost:5001
"""

import sys
import json
import base64
import argparse

import requests


def main():
    ap = argparse.ArgumentParser(description="x402 demo client for Risiti")
    ap.add_argument("charge_id", help="charge id, e.g. CHG-AB12CD")
    ap.add_argument("--base", default="http://localhost:5001", help="server base URL")
    ap.add_argument("--payer", default="cli-demo-wallet", help="payer reference")
    args = ap.parse_args()

    pay_url = f"{args.base}/api/charge/{args.charge_id}/pay"

    # Step 1 — no payment header -> expect HTTP 402 with requirements.
    r1 = requests.post(pay_url)
    if r1.status_code != 402:
        print(f"[!] expected 402, got {r1.status_code}: {r1.text}")
        sys.exit(1)
    reqs = r1.json()
    accept = reqs["accepts"][0]
    print("← 402 Payment Required")
    print(f"    pay {accept['maxAmountRequired']} {accept['asset']} "
          f"on {accept['network']} for: {accept['description']}")

    # Step 2 — build the X-PAYMENT header and re-request.
    payment = base64.b64encode(json.dumps({
        "x402Version": reqs["x402Version"],
        "scheme": accept["scheme"],
        "network": accept["network"],
        "payer": args.payer,
        "amount": accept["maxAmountRequired"],
        "asset": accept["asset"],
    }).encode()).decode()

    r2 = requests.post(pay_url, headers={"X-PAYMENT": payment})
    if not r2.ok:
        print(f"[!] settlement failed {r2.status_code}: {r2.text}")
        sys.exit(1)

    out = r2.json()
    settle = r2.headers.get("X-PAYMENT-RESPONSE")
    print("→ X-PAYMENT sent")
    print("← 200 OK · receipt issued")
    print(f"    receipt:     {out['receipt_id']}")
    print(f"    fingerprint: {out['fingerprint']}")
    print(f"    anchor:      {out['anchor_ref']}")
    if out.get("explorer_url"):
        print(f"    explorer:    {out['explorer_url']}")
    if settle:
        decoded = json.loads(base64.b64decode(settle).decode())
        print(f"    X-PAYMENT-RESPONSE: {decoded}")
    print(f"\nView receipt:  {args.base}/r/{out['receipt_id']}")
    print(f"Verify it:     {args.base}/verify/{out['receipt_id']}")


if __name__ == "__main__":
    main()

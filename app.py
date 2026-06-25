"""
Risiti — verifiable receipts for every sale.
Built for the Avalanche Student Hackathon (Tanzania edition).

The idea: a small vendor (mama lishe, duka, bodaboda, market trader) asks a
customer to pay. The customer pays through an x402-style flow, and BOTH sides
get a tamper-proof receipt that anyone can verify later. Over time the vendor
collects a real, verifiable record of sales — the seed of a credit history.

Two modes (set with the X402_MODE environment variable):

  - "demo" (default): runs offline, no wallet, no testnet. Receipts are
    fingerprinted with a real cryptographic hash and anchored locally so you
    can present immediately on a laptop.

  - "live": REAL money. The customer pays real USDC to the vendor's wallet on
    Avalanche Fuji from MetaMask/Core. The server VERIFIES that transfer
    on-chain (correct token, recipient, amount, confirmed, not reused) before
    issuing the receipt, and links the receipt to the real transaction on
    Snowtrace. If a ReceiptRegistry contract is configured, the receipt's
    fingerprint is also anchored on-chain.

The x402 flow is modelled faithfully: a payment-required resource returns
HTTP 402 with the payment requirements; the client re-requests with an
X-PAYMENT header (carrying the on-chain payment proof); the server verifies,
settles, and returns X-PAYMENT-RESPONSE.
"""

import os
import math
import json
import time
import base64
import hashlib
import secrets
import sqlite3
from datetime import datetime, timezone

from flask import (
    Flask, request, render_template, redirect, url_for,
    jsonify, g, abort, Response
)

import qrcode
import qrcode.image.svg
import io

# --- Configuration -----------------------------------------------------------

MODE = os.environ.get("X402_MODE", "demo").lower()      # "demo" or "live"
NETWORK = "avalanche-fuji"
CHAIN_ID = int(os.environ.get("CHAIN_ID", "43113"))     # Avalanche Fuji C-Chain
SETTLEMENT_ASSET = "USDC"

# Public Fuji RPC works for read/verify with no key. Override for your own node.
WEB3_RPC_URL = os.environ.get("WEB3_RPC_URL", "https://api.avax-test.network/ext/bc/C/rpc")

# Circle test USDC on Avalanche Fuji (6 decimals). Faucet: https://faucet.circle.com
USDC_ADDRESS = os.environ.get("USDC_ADDRESS", "0x5425890298aed601595a70AB815c96711a31Bc65")
USDC_DECIMALS = int(os.environ.get("USDC_DECIMALS", "6"))

DB_PATH = os.environ.get("RISITI_DB", os.path.join(os.path.dirname(__file__), "risiti.db"))

# Display rate so judges see a real-world price (TZS) mapped to the stablecoin
# amount that settles. 1 USDC ~= 2,600 TZS (adjust freely).
TZS_PER_USDC = float(os.environ.get("TZS_PER_USDC", "2600"))

# Standard ERC-20 Transfer(address,address,uint256) event topic.
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

EXPLORER_TX = "https://testnet.snowtrace.io/tx/"

app = Flask(__name__)


# --- Database ----------------------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS charges (
            id             TEXT PRIMARY KEY,
            vendor_name    TEXT NOT NULL,
            vendor_address TEXT,
            item           TEXT NOT NULL,
            amount_tzs     INTEGER NOT NULL,
            status         TEXT NOT NULL DEFAULT 'pending',
            created_at     TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS receipts (
            id           TEXT PRIMARY KEY,
            charge_id    TEXT NOT NULL,
            vendor_name  TEXT NOT NULL,
            item         TEXT NOT NULL,
            amount_tzs   INTEGER NOT NULL,
            amount_usdc  TEXT NOT NULL,
            payer_ref    TEXT NOT NULL,
            paid_at      TEXT NOT NULL,
            fingerprint  TEXT NOT NULL,
            payment_tx   TEXT NOT NULL DEFAULT '',
            anchor_ref   TEXT NOT NULL,
            network      TEXT NOT NULL,
            mode         TEXT NOT NULL,
            settle_method TEXT NOT NULL DEFAULT 'crypto',
            provider     TEXT NOT NULL DEFAULT ''
        );
        """
    )

    # Lightweight migration: add any columns missing from an older risiti.db,
    # so upgrading never throws "no such column".
    def columns(table):
        return {row[1] for row in db.execute("PRAGMA table_info(%s)" % table)}

    receipt_cols = columns("receipts")
    for col, ddl in [
        ("payment_tx", "TEXT NOT NULL DEFAULT ''"),
        ("settle_method", "TEXT NOT NULL DEFAULT 'crypto'"),
        ("provider", "TEXT NOT NULL DEFAULT ''"),
    ]:
        if col not in receipt_cols:
            db.execute("ALTER TABLE receipts ADD COLUMN %s %s" % (col, ddl))
    if "vendor_address" not in columns("charges"):
        db.execute("ALTER TABLE charges ADD COLUMN vendor_address TEXT")

    db.commit()
    db.close()


# Initialise the schema at import time too, so the tables always exist no matter
# how the app is launched (python app.py, flask run, gunicorn, IDE run button…).
init_db()


# --- Helpers -----------------------------------------------------------------

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def short_id(prefix):
    return f"{prefix}-{secrets.token_hex(3).upper()}"


def required_units(amount_tzs):
    """The exact USDC atomic amount (integer, 6dp) the customer must transfer."""
    return int(round(amount_tzs / TZS_PER_USDC * (10 ** USDC_DECIMALS)))


def units_to_usdc(units):
    """Format atomic USDC units as a human string."""
    s = f"{units / (10 ** USDC_DECIMALS):.{USDC_DECIMALS}f}".rstrip("0").rstrip(".")
    return s or "0"


def tzs_to_usdc(amount_tzs):
    return units_to_usdc(required_units(amount_tzs))


def receipt_fingerprint(fields):
    """A deterministic fingerprint of the receipt's core facts.

    Canonical JSON -> SHA-256. Recomputing this from the stored receipt and
    comparing is how verification proves the record was not altered. In live
    mode this same fingerprint is what gets anchored on-chain.
    """
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"))
    return "0x" + hashlib.sha256(canonical.encode()).hexdigest()


def explorer_url_for(ref):
    if ref and ref.startswith("0x") and len(ref) == 66:
        return EXPLORER_TX + ref
    return None


def qr_svg_for(data):
    """Return an inline SVG QR code (no internet / no image files needed)."""
    factory = qrcode.image.svg.SvgPathImage
    img = qrcode.make(data, image_factory=factory, box_size=11, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode()


# --- On-chain: verify a real USDC payment ------------------------------------

def _w3():
    from web3 import Web3                                   # imported lazily
    return Web3(Web3.HTTPProvider(WEB3_RPC_URL))


def verify_usdc_payment(tx_hash, vendor_address, need_units):
    """Confirm a real USDC transfer happened on Fuji.

    Checks: the tx is mined & successful; it emitted an ERC-20 Transfer from the
    USDC contract; the recipient is the vendor; the value is at least the amount
    required. Returns {"ok": True, "payer": "0x..", "value": int} or
    {"ok": False, "reason": "..."}.
    """
    from web3 import Web3
    w3 = _w3()

    try:
        vendor = Web3.to_checksum_address(vendor_address)
        usdc = Web3.to_checksum_address(USDC_ADDRESS)
    except Exception:
        return {"ok": False, "reason": "vendor or token address is invalid"}

    # The customer just awaited the tx; give the RPC node a few tries to see it.
    rcpt = None
    for _ in range(6):
        try:
            rcpt = w3.eth.get_transaction_receipt(tx_hash)
            break
        except Exception:
            time.sleep(2)
    if rcpt is None:
        return {"ok": False, "reason": "transaction not found yet — try again"}

    if rcpt.get("status") != 1:
        return {"ok": False, "reason": "transaction failed on-chain"}

    for log in rcpt["logs"]:
        if Web3.to_checksum_address(log["address"]) != usdc:
            continue
        topics = log["topics"]
        if len(topics) != 3 or topics[0].hex().lower().lstrip("0x") != TRANSFER_TOPIC.lstrip("0x"):
            continue
        to_addr = Web3.to_checksum_address("0x" + topics[2].hex()[-40:])
        from_addr = Web3.to_checksum_address("0x" + topics[1].hex()[-40:])
        value = int(log["data"].hex(), 16) if hasattr(log["data"], "hex") else int(log["data"], 16)
        if to_addr == vendor and value >= need_units:
            return {"ok": True, "payer": from_addr, "value": value}

    return {"ok": False,
            "reason": "no USDC transfer of the required amount to the vendor was found in this tx"}


def anchor_fingerprint(fingerprint, fallback_ref):
    """Anchor the receipt fingerprint on-chain when a registry is configured.

    LIVE + ReceiptRegistry set: writes anchor(fingerprint) and returns the tx.
    LIVE without a registry: the real payment tx (fallback_ref) IS the on-chain
                             proof, so we reference that.
    DEMO: returns a local reference so the app runs with zero setup.
    """
    contract_addr = os.environ.get("CONTRACT_ADDRESS")
    pk = os.environ.get("PRIVATE_KEY")

    if MODE == "live" and contract_addr and pk:
        from web3 import Web3
        w3 = _w3()
        acct = w3.eth.account.from_key(pk)
        abi = json.loads(
            '[{"inputs":[{"internalType":"bytes32","name":"fingerprint","type":"bytes32"}],'
            '"name":"anchor","outputs":[],"stateMutability":"nonpayable","type":"function"}]'
        )
        contract = w3.eth.contract(address=Web3.to_checksum_address(contract_addr), abi=abi)
        fp_bytes = bytes.fromhex(fingerprint[2:])
        tx = contract.functions.anchor(fp_bytes).build_transaction({
            "from": acct.address,
            "nonce": w3.eth.get_transaction_count(acct.address),
            "chainId": CHAIN_ID,
        })
        signed = acct.sign_transaction(tx)
        raw = getattr(signed, "raw_transaction", None) or signed.rawTransaction
        tx_hash = w3.eth.send_raw_transaction(raw).hex()
        if not tx_hash.startswith("0x"):
            tx_hash = "0x" + tx_hash
        return {"ref": tx_hash, "kind": "registry"}

    if MODE == "live":
        # No registry configured: the payment transaction itself is the anchor.
        return {"ref": fallback_ref, "kind": "payment"}

    local_ref = "local:" + hashlib.sha256(
        (fingerprint + str(time.time())).encode()
    ).hexdigest()[:24]
    return {"ref": local_ref, "kind": "demo"}


def registry_anchored(fingerprint):
    """Independently check whether a fingerprint is anchored in the on-chain
    ReceiptRegistry — verification that does NOT trust this server's database.

    Returns {"configured": False} if no registry is set, else
    {"configured": True, "anchored": bool, "at": unix_ts}.
    Read-only — needs only the RPC, no private key.
    """
    addr = os.environ.get("CONTRACT_ADDRESS")
    if not addr:
        return {"configured": False}
    try:
        from web3 import Web3
        w3 = _w3()
        abi = json.loads(
            '[{"inputs":[{"internalType":"bytes32","name":"","type":"bytes32"}],'
            '"name":"anchoredAt","outputs":[{"internalType":"uint256","name":"","type":"uint256"}],'
            '"stateMutability":"view","type":"function"}]'
        )
        c = w3.eth.contract(address=Web3.to_checksum_address(addr), abi=abi)
        ts = c.functions.anchoredAt(bytes.fromhex(fingerprint[2:])).call()
        return {"configured": True, "anchored": ts > 0, "at": int(ts)}
    except Exception as e:
        return {"configured": True, "anchored": False, "error": str(e)}


# --- Shared receipt creation -------------------------------------------------

def create_receipt(charge, payer_ref, payment_tx="", settle_method="crypto", provider=""):
    """Mint a receipt: fingerprint its core facts, anchor it, store it, mark the
    charge paid. Kept as one helper so every receipt is identical and equally
    verifiable.
    """
    rid = short_id("RST")
    paid_at = now_iso()
    amount_usdc = tzs_to_usdc(charge["amount_tzs"])

    core = {
        "id": rid,
        "charge_id": charge["id"],
        "vendor_name": charge["vendor_name"],
        "item": charge["item"],
        "amount_tzs": charge["amount_tzs"],
        "amount_usdc": amount_usdc,
        "payer_ref": payer_ref,
        "paid_at": paid_at,
    }
    fingerprint = receipt_fingerprint(core)
    anchor = anchor_fingerprint(fingerprint, payment_tx)

    db = get_db()
    db.execute(
        "INSERT INTO receipts (id, charge_id, vendor_name, item, amount_tzs, amount_usdc, "
        "payer_ref, paid_at, fingerprint, payment_tx, anchor_ref, network, mode, "
        "settle_method, provider) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (rid, charge["id"], charge["vendor_name"], charge["item"], charge["amount_tzs"],
         amount_usdc, payer_ref, paid_at, fingerprint, payment_tx, anchor["ref"], NETWORK,
         MODE, settle_method, provider),
    )
    db.execute("UPDATE charges SET status = 'paid' WHERE id = ?", (charge["id"],))
    db.commit()
    return {"id": rid, "fingerprint": fingerprint, "payment_tx": payment_tx,
            "anchor_ref": anchor["ref"], "amount_usdc": amount_usdc}


# --- Credit profile (turning receipts into creditworthiness) -----------------

def credit_profile(rows):
    """Derive a simple, explainable credit profile from a vendor's verified
    receipts. This is the real-world payoff: a record a lender/SACCO can trust.
    """
    count = len(rows)
    total = sum(r["amount_tzs"] for r in rows)
    avg = (total // count) if count else 0
    active_days = len({r["paid_at"][:10] for r in rows})

    # Three explainable components, each scaled 0..1.
    volume = min(1.0, math.log10(total + 1) / 6.0)        # ~1,000,000 TZS -> full
    frequency = min(1.0, count / 50.0)                    # 50 sales -> full
    consistency = min(1.0, active_days / 30.0)            # 30 active days -> full
    score = round(100 * (0.40 * volume + 0.35 * frequency + 0.25 * consistency))

    band = ("Strong" if score >= 70 else
            "Good" if score >= 45 else
            "Building" if score >= 20 else "New")
    return {
        "count": count, "total": total, "avg": avg, "active_days": active_days,
        "total_usdc": units_to_usdc(sum(required_units(r["amount_tzs"]) for r in rows)) if rows else "0",
        "first": rows[-1]["paid_at"] if rows else None,
        "last": rows[0]["paid_at"] if rows else None,
        "score": score, "band": band,
        "parts": {"volume": round(volume * 100), "frequency": round(frequency * 100),
                  "consistency": round(consistency * 100)},
    }


def daily_trend(rows, days=14):
    """Per-day totals (most recent `days`), for the report's bar chart."""
    by_day = {}
    for r in rows:
        by_day[r["paid_at"][:10]] = by_day.get(r["paid_at"][:10], 0) + r["amount_tzs"]
    ordered = sorted(by_day.items())[-days:]
    peak = max((v for _, v in ordered), default=1) or 1
    return [{"day": d, "total": v, "pct": round(100 * v / peak)} for d, v in ordered]


# --- x402 payment requirements -----------------------------------------------

def payment_requirements(charge):
    """The body returned with HTTP 402 — the x402 'accepts' object.

    Tells a client exactly how to pay: chain, token contract, atomic amount, and
    the vendor address to pay. A wallet (or our pay page) reads this and sends a
    real USDC transfer.
    """
    units = required_units(charge["amount_tzs"])
    return {
        "x402Version": 1,
        "accepts": [
            {
                "scheme": "exact",
                "network": NETWORK,
                "chainId": CHAIN_ID,
                "asset": USDC_ADDRESS,
                "assetSymbol": SETTLEMENT_ASSET,
                "maxAmountRequired": str(units),          # atomic units (6dp)
                "humanAmount": units_to_usdc(units),
                "payTo": charge["vendor_address"] or "",
                "resource": url_for("api_pay", charge_id=charge["id"], _external=True),
                "description": charge["item"],
                "mimeType": "application/json",
                "extra": {"name": "USD Coin", "decimals": USDC_DECIMALS},
            }
        ],
    }


# --- Routes: pages -----------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html", mode=MODE)


@app.route("/charge", methods=["POST"])
def create_charge():
    vendor = request.form.get("vendor_name", "").strip()
    address = request.form.get("vendor_address", "").strip()
    item = request.form.get("item", "").strip()
    amount = request.form.get("amount_tzs", "").strip()

    if not vendor or not item or not amount.isdigit() or int(amount) <= 0:
        return render_template("index.html", mode=MODE,
                               error="Enter a vendor name, what was sold, and an amount in TZS.")

    # In live mode a real payout address is required.
    if MODE == "live":
        if not (address.startswith("0x") and len(address) == 42):
            return render_template("index.html", mode=MODE,
                                   error="Live mode: enter the vendor's Avalanche wallet address (0x…40 hex).")

    cid = short_id("CHG")
    db = get_db()
    db.execute(
        "INSERT INTO charges (id, vendor_name, vendor_address, item, amount_tzs, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, 'pending', ?)",
        (cid, vendor, address, item, int(amount), now_iso()),
    )
    db.commit()
    return redirect(url_for("show_charge", charge_id=cid))


@app.route("/c/<charge_id>")
def show_charge(charge_id):
    """The link/QR a vendor shows a customer. Opens the pay screen."""
    charge = get_db().execute("SELECT * FROM charges WHERE id = ?", (charge_id,)).fetchone()
    if charge is None:
        abort(404)
    units = required_units(charge["amount_tzs"])
    pay_url = url_for("show_charge", charge_id=charge_id, _external=True)
    return render_template("pay.html", charge=charge, mode=MODE,
                           amount_usdc=units_to_usdc(units), amount_units=str(units),
                           usdc_address=USDC_ADDRESS, chain_id=CHAIN_ID,
                           rpc_url=WEB3_RPC_URL,
                           pay_url=pay_url, qr_svg=qr_svg_for(pay_url))


@app.route("/r/<receipt_id>")
def show_receipt(receipt_id):
    receipt = get_db().execute("SELECT * FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
    if receipt is None:
        abort(404)
    verify_url = url_for("verify_receipt", receipt_id=receipt_id, _external=True)
    return render_template("receipt.html", r=receipt, mode=MODE,
                           anchor_url=explorer_url_for(receipt["anchor_ref"]),
                           payment_url=explorer_url_for(receipt["payment_tx"]),
                           onchain=registry_anchored(receipt["fingerprint"]),
                           verify_url=verify_url, qr_svg=qr_svg_for(verify_url))


@app.route("/verify", methods=["GET"])
def verify_home():
    rid = request.args.get("id", "").strip()
    if rid:
        return redirect(url_for("verify_receipt", receipt_id=rid))
    return render_template("verify.html", result=None)


@app.route("/verify/<receipt_id>")
def verify_receipt(receipt_id):
    receipt = get_db().execute("SELECT * FROM receipts WHERE id = ?", (receipt_id,)).fetchone()
    if receipt is None:
        return render_template("verify.html", result={"found": False, "id": receipt_id})

    recomputed = receipt_fingerprint({
        "id": receipt["id"],
        "charge_id": receipt["charge_id"],
        "vendor_name": receipt["vendor_name"],
        "item": receipt["item"],
        "amount_tzs": receipt["amount_tzs"],
        "amount_usdc": receipt["amount_usdc"],
        "payer_ref": receipt["payer_ref"],
        "paid_at": receipt["paid_at"],
    })
    valid = (recomputed == receipt["fingerprint"])
    onchain = registry_anchored(receipt["fingerprint"]) if valid else {"configured": False}
    return render_template("verify.html", result={
        "found": True,
        "valid": valid,
        "receipt": receipt,
        "recomputed": recomputed,
        "payment_url": explorer_url_for(receipt["payment_tx"]),
        "anchor_url": explorer_url_for(receipt["anchor_ref"]),
        "onchain": onchain,
    })


@app.route("/dashboard")
def dashboard():
    rows = get_db().execute("SELECT * FROM receipts ORDER BY paid_at DESC").fetchall()
    total = sum(r["amount_tzs"] for r in rows)
    total_usdc = units_to_usdc(sum(required_units(r["amount_tzs"]) for r in rows)) if rows else "0"
    return render_template("dashboard.html", receipts=rows, total=total,
                           total_usdc=total_usdc, count=len(rows), mode=MODE)


@app.route("/vendors")
def vendors():
    rows = get_db().execute(
        "SELECT vendor_name, COUNT(*) AS c, SUM(amount_tzs) AS t, MAX(paid_at) AS last "
        "FROM receipts GROUP BY vendor_name ORDER BY t DESC"
    ).fetchall()
    vlist = []
    for r in rows:
        recs = get_db().execute("SELECT * FROM receipts WHERE vendor_name = ?",
                                (r["vendor_name"],)).fetchall()
        p = credit_profile(recs)
        vlist.append({"name": r["vendor_name"], "count": r["c"], "total": r["t"],
                      "last": r["last"], "score": p["score"], "band": p["band"]})
    return render_template("vendors.html", vendors=vlist, mode=MODE)


@app.route("/vendor/<path:vendor_name>")
def vendor_report(vendor_name):
    rows = get_db().execute(
        "SELECT * FROM receipts WHERE vendor_name = ? ORDER BY paid_at DESC", (vendor_name,)
    ).fetchall()
    profile = credit_profile(rows)
    trend = daily_trend(rows)
    report_url = url_for("vendor_report", vendor_name=vendor_name, _external=True)
    return render_template("vendor_report.html", vendor=vendor_name, receipts=rows,
                           profile=profile, trend=trend, mode=MODE,
                           qr_svg=qr_svg_for(report_url), report_url=report_url)


# --- Routes: the x402 resource -----------------------------------------------

@app.route("/api/charge/<charge_id>/pay", methods=["POST"])
def api_pay(charge_id):
    """x402 resource endpoint.

    Step 1: no X-PAYMENT header  -> respond 402 with payment requirements.
    Step 2: X-PAYMENT header set -> verify the payment (on-chain in live mode),
            settle, mint receipt, return it with an X-PAYMENT-RESPONSE header.
    """
    charge = get_db().execute("SELECT * FROM charges WHERE id = ?", (charge_id,)).fetchone()
    if charge is None:
        abort(404)

    x_payment = request.headers.get("X-PAYMENT")

    # Step 1 — payment required
    if not x_payment:
        return Response(
            json.dumps(payment_requirements(charge)),
            status=402,
            mimetype="application/json",
        )

    # Already settled? Return the existing receipt (idempotent).
    if charge["status"] == "paid":
        existing = get_db().execute(
            "SELECT id FROM receipts WHERE charge_id = ?", (charge_id,)
        ).fetchone()
        return jsonify({"receipt_id": existing["id"], "already_paid": True})

    # Decode the X-PAYMENT proof.
    try:
        payload = json.loads(base64.b64decode(x_payment).decode())
    except Exception:
        return Response(json.dumps({"error": "invalid X-PAYMENT payload"}),
                        status=400, mimetype="application/json")

    # Step 2 — verify + settle
    if MODE == "live":
        tx_hash = (payload.get("txHash") or "").strip()
        if not (tx_hash.startswith("0x") and len(tx_hash) == 66):
            return Response(json.dumps({"error": "missing on-chain payment txHash"}),
                            status=400, mimetype="application/json")

        # Prevent reusing one payment for multiple receipts.
        used = get_db().execute(
            "SELECT id FROM receipts WHERE payment_tx = ?", (tx_hash,)
        ).fetchone()
        if used:
            return Response(json.dumps({"error": "this payment has already been used"}),
                            status=409, mimetype="application/json")

        result = verify_usdc_payment(tx_hash, charge["vendor_address"],
                                     required_units(charge["amount_tzs"]))
        if not result["ok"]:
            return Response(json.dumps({"error": result["reason"], "verified": False}),
                            status=402, mimetype="application/json")
        payer_ref = result["payer"]
        payment_tx = tx_hash
        settle_method = "crypto"
    else:
        # demo mode: accept any well-formed payload, no real settlement.
        payer_ref = payload.get("payer", "anonymous-wallet")
        payment_tx = ""
        settle_method = "crypto"

    rec = create_receipt(charge, payer_ref, payment_tx, settle_method, "")

    settlement_response = base64.b64encode(json.dumps({
        "success": True,
        "network": NETWORK,
        "transaction": payment_tx or rec["anchor_ref"],
    }).encode()).decode()

    resp = jsonify({
        "receipt_id": rec["id"],
        "fingerprint": rec["fingerprint"],
        "payment_tx": payment_tx,
        "anchor_ref": rec["anchor_ref"],
        "explorer_url": explorer_url_for(payment_tx) or explorer_url_for(rec["anchor_ref"]),
    })
    resp.headers["X-PAYMENT-RESPONSE"] = settlement_response
    return resp


if __name__ == "__main__":
    import sys
    # Allow `python app.py live` / `python app.py demo` to set the mode directly,
    # so you don't have to juggle environment variables.
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("live", "demo"):
        MODE = sys.argv[1].lower()
    init_db()
    port = int(os.environ.get("PORT", "5001"))   # 5000 is often taken; override with PORT
    print("=" * 52)
    print(f"  Risiti is running in  {MODE.upper()}  mode")
    print(f"  Open  http://localhost:{port}")
    print("=" * 52)
    app.run(host="0.0.0.0", port=port, debug=True)

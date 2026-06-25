# Risiti — verifiable receipts for every sale

*Risiti* (Swahili for "receipt") gives small Tanzanian vendors — mama lishe, duka
owners, bodaboda riders, market traders — a **tamper-proof receipt for every
sale**, settled in **USDC on Avalanche** through an [x402](https://x402.org)
payment flow. Over time those receipts become a real, verifiable sales history:
the seed of a credit profile for people the formal system can't see today.

> Built for the **Avalanche Student Hackathon — Tanzania edition**.

| | |
|---|---|
| **Track** | Financial Inclusion & Payments |
| **Network** | Avalanche Fuji (C-Chain, testnet) |
| **Wallet** | Core (Avalanche's native wallet) |
| **Smart contract** | `ReceiptRegistry` — deployed at `<ADD_YOUR_CONTRACT_ADDRESS>` ([Snowtrace](https://testnet.snowtrace.io)) |
| **Team** | `<your names here>` |

---

## Problem statement

A vendor selling lunch every day has **no paper trail** a bank, SACCO, or lender
will trust. Cash leaves no record; paper receipts are easily faked. So millions of
hard-working, creditworthy traders stay **invisible to formal finance** — they
can't prove their income, so they can't access credit to grow.

## Solution overview

Risiti turns each payment into a cryptographically signed record that **anyone**
can verify — and that the vendor owns. The customer pays in USDC on Avalanche; the
server verifies the transfer on-chain and issues a receipt fingerprinted with
SHA-256. Change a single character and the fingerprint no longer matches. Those
verified receipts accumulate into a **credit report** a lender can trust.

## What's in the box

| Path | What it is |
|------|------------|
| `app.py` | The Flask app: vendor UI, x402 endpoint, verification, **credit reports** |
| `templates/` | The full UI (charge, pay, receipt, verify, dashboard, **vendors + credit report**) |
| `pay_client.py` | A CLI x402 client that performs the real 402 → X-PAYMENT handshake |
| `contracts/ReceiptRegistry.sol` | The on-chain anchor (trustless receipt verification) |
| `requirements.txt` | Python deps |

## How it solves the real problem

1. **Crypto payment on Avalanche.** Customers pay with **USDC** via Core/MetaMask through the
   **x402** flow; the server verifies the transfer **on-chain** before issuing a receipt.
2. **Vendor credit reports.** `/vendors` and `/vendor/<name>` turn a vendor's verified sales
   into an explainable **credit score** (volume + frequency + consistency), a trend chart, and a
   printable/shareable report a lender or SACCO can independently verify.
3. **Trustless receipts.** With a deployed `ReceiptRegistry`, verification reads **Avalanche
   directly** (`anchoredAt`) to confirm a fingerprint — proof that doesn't depend on this server.

## Two modes

- **`demo` (default)** — runs fully offline. No wallet, no testnet, no setup.
  Receipts are fingerprinted with real SHA-256 and anchored locally. Perfect for
  presenting on a laptop with no internet.
- **`live`** — writes each receipt's fingerprint on-chain to **Avalanche Fuji**
  via `web3.py` + the `ReceiptRegistry` contract. Receipts then link to a real
  transaction on [Snowtrace](https://testnet.snowtrace.io).

## Quick start (demo mode)

```bash
pip install -r requirements.txt
python app.py
# open http://localhost:5001   (set PORT=xxxx to change; 5000 is often taken)
```

1. **Create a charge** — vendor name, item, amount in TZS.
2. **Show the QR / pay screen** to the customer.
3. Press **Pay now (x402)** — the browser performs the real two-step handshake.
4. A **receipt** is minted, fingerprinted, and anchored.
5. Open **Verify** and paste the receipt ID — it recomputes the fingerprint and
   confirms the record is authentic.
6. **Dashboard** shows the growing sales history.

### Pay from the command line instead

```bash
python pay_client.py CHG-XXXXXX        # use the id from the charge URL
```

## The x402 flow (faithfully modelled)

```
POST /api/charge/<id>/pay                      (no header)
   ← 402 Payment Required  { x402Version, accepts:[{ scheme, network, asset, maxAmountRequired, payTo … }] }

POST /api/charge/<id>/pay   X-PAYMENT: <base64 signed payment>
   → server verifies + settles + mints receipt
   ← 200 OK   + header  X-PAYMENT-RESPONSE: <base64 settlement>
```

- **Verify step** — demo mode accepts any well-formed payment payload. In live
  mode this is where you'd call an x402 facilitator to verify the signed payment.
- **Settle step** — `anchor_on_chain()` records the fingerprint. Local in demo,
  a real Fuji transaction in live mode.

## How verification works

Each receipt's core facts (id, charge, vendor, item, amounts, payer, time) are
serialized to **canonical JSON** and hashed with **SHA-256** → the *fingerprint*.
`/verify/<id>` recomputes it from the stored row and compares. Any tampering
changes the hash, so a mismatch = a forged or altered receipt. In live mode the
same fingerprint lives on-chain, so verification doesn't even need to trust this
server.

## Going live — real USDC on Avalanche Fuji

In **live** mode the customer pays **real USDC** to the vendor's wallet on
Avalanche Fuji, and the server **verifies that transfer on-chain** before issuing
the receipt. Verification needs only a public RPC — **no private key required.**

### One-time wallet setup (≈10 min)

We recommend **Core** — Avalanche's own wallet by Ava Labs (<https://core.app>).
MetaMask also works; the pay page auto-detects whichever is installed and prefers
Core.

1. Install the **Core** browser extension (or MetaMask).
2. Turn on test networks: in Core, **Settings → Advanced → Testnet Mode** (this
   reveals **Avalanche Fuji**). Core already knows Fuji, so no manual RPC entry is
   needed. *(MetaMask: the pay page offers to add Fuji automatically — RPC
   `https://api.avax-test.network/ext/bc/C/rpc`, chainId `43113`, symbol `AVAX`,
   explorer `https://testnet.snowtrace.io`.)*
3. Get a little **test AVAX** for gas: <https://faucet.avax.network> (select Fuji),
   or use Core's built-in testnet faucet.
4. Get **test USDC** to spend: <https://faucet.circle.com> (select *Avalanche Fuji*).
   This is the token at `0x5425890298aed601595a70AB815c96711a31Bc65` (6 decimals).
5. Note **two addresses** so you can pay yourself in the demo: a *vendor* address
   (gets paid) and a *customer* address (holds the test USDC and pays). Two
   accounts in the same Core wallet is enough.

### Run it

```powershell
# Windows PowerShell
$env:X402_MODE = "live"
python app.py
# open http://localhost:5001
```

Then: create a charge **with the vendor address**, open the pay page on the
device holding the customer wallet, press **Pay … USDC with Core**, confirm the
USDC transfer, and the receipt will link to the **real transaction** on Snowtrace.

### Demo with Core — click-by-click

1. **Core → Settings → Advanced → Testnet Mode = ON** (shows Avalanche Fuji). ✅
2. Copy your **C-Chain address** (`0x…`) from Core.
3. **Fund it:** test AVAX for gas (Core's faucet or <https://faucet.avax.network>,
   Fuji) **and** test USDC (<https://faucet.circle.com>, Avalanche Fuji). Confirm
   you can see the USDC balance in Core.
4. Start the app in **live** mode (above) and open <http://localhost:5001>.
5. **New sale:** vendor name + paste your Core address as the wallet + item +
   **2600** TZS (= exactly 1.000000 USDC).
6. On the pay page click **Pay 1 USDC with Core** → confirm in the Core popup →
   wait ~2s for Fuji to finalize.
7. The **receipt** opens — click the **USDC payment** link to see the real tx on
   **Snowtrace**, then open **Verify** to see **Authentic ✓**.

> Tip: you can pay yourself (vendor = customer) for a quick test — it's still a
> real on-chain transfer the server verifies. Use two Core accounts for a
> cleaner story. No test AVAX = the transfer can't pay gas and will fail, so
> fund gas first.

> **Tip:** `TZS_PER_USDC` controls the price. For a clean demo, `2600` makes
> `2600 TZS = 1.000000 USDC`.

### Optional — also anchor the fingerprint on-chain

By default the **payment transaction itself** is the receipt's on-chain proof.
To *additionally* write each receipt's SHA-256 fingerprint to a registry:

1. Deploy `contracts/ReceiptRegistry.sol` to Fuji — see
   [`contracts/README.md`](contracts/README.md) (Remix + MetaMask, ~2 min).
2. Add a funded key + the contract address (this key pays the small AVAX gas to
   anchor):

   ```powershell
   $env:CONTRACT_ADDRESS = "0x..."   # deployed registry
   $env:PRIVATE_KEY      = "0x..."   # funded Fuji key — NEVER commit it
   ```

(See `.env.example`. On macOS/Linux use `export X402_MODE=live` etc.)

## Tech stack

| Layer | Technology |
|---|---|
| **Blockchain** | Avalanche Fuji C-Chain (EVM), USDC (ERC-20), `ReceiptRegistry` (Solidity) |
| **Wallet** | Core (Avalanche-native) / MetaMask via EIP-1193 |
| **Backend** | Python · Flask · SQLite |
| **Chain client** | web3.py (verify USDC transfers + anchor fingerprints) |
| **Frontend** | Server-rendered HTML/CSS (Jinja2) · vanilla JS · ethers.js |
| **Crypto** | SHA-256 fingerprint over canonical JSON |
| **Payment protocol** | x402 (HTTP 402 Payment Required) |
| **Hosting** | GitHub (source) · runs locally for the demo |

## Features

- Create a charge → QR/pay link for the customer
- Pay in **USDC on Avalanche** via Core wallet (x402 flow)
- **On-chain payment verification** (token, recipient, amount, success, no reuse)
- Tamper-proof **SHA-256 receipts**, verifiable by anyone
- **Trustless verification** against the on-chain `ReceiptRegistry`
- **Vendor credit reports** — score, trend, printable/shareable report
- Dashboard of all sales

## Screenshots / demo

> Add your images to a `docs/` folder and link them here, plus a short demo video.

| New sale | Pay with Core | Receipt | Credit report |
|---|---|---|---|
| `docs/new-sale.png` | `docs/pay.png` | `docs/receipt.png` | `docs/credit-report.png` |

- **Demo video:** `<add YouTube/Drive link>`

## Team

| Name | Role | GitHub |
|---|---|---|
| `<name>` | `<role>` | `<@handle>` |
| `<name>` | `<role>` | `<@handle>` |

## Roadmap

- Deploy `ReceiptRegistry` to mainnet; anchor every receipt by default.
- **Mobile-money on-ramp** (M-Pesa/Tigo/Airtel → USDC) so customers pay in TZS.
- Vendor accounts + persistent identity; exportable credit report for lenders/SACCOs.
- Offline queue for patchy connectivity; SMS/USSD for feature phones.
- Hosted deployment with HTTPS so customers pay from their own phones.

## Privacy & integrity notes

- Only fingerprints + payment references touch the chain — never customer or
  business data (privacy by design).
- The server verifies the on-chain transfer (token, recipient, amount, success)
  and rejects reused payments, so a receipt can't be forged without a real tx.

## License

MIT.

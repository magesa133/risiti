# Risiti — Pitch Deck

> 10 slides for the Avalanche Student Hackathon (Tanzania edition).
> Copy each slide into Google Slides / Canva / PowerPoint. Keep ~6 lines per slide
> and let the **demo** do the talking. Speaker notes are in _italics_.

---

## Slide 1 — Title
**Risiti** — verifiable receipts for every sale.
Tamper-proof receipts settled in USDC on **Avalanche**, building a credit history
for Tanzania's invisible vendors.

- Track: **Financial Inclusion & Payments**
- Team: `<names>`

_“Risiti means ‘receipt’ in Swahili. We give every small vendor a receipt the bank will believe.”_

---

## Slide 2 — The problem
- Millions of Tanzanian vendors (mama lishe, duka, bodaboda) trade in **cash**.
- Cash leaves **no record**; paper receipts are **easily faked**.
- No record → **no proof of income** → **no access to credit**.
- They are creditworthy, but **invisible to formal finance**.

_“A mama lishe sells lunch every day for years and still can’t get a loan — because she can’t prove a single shilling of it.”_

---

## Slide 3 — Why it matters in Africa
- Tanzania: huge informal economy; most micro-traders are **unbanked/underbanked**.
- Credit unlocks growth — stock, equipment, a second stall.
- The missing piece isn’t money, it’s a **trustworthy, ownable record**.

_Ground it in a real person the judges can picture._

---

## Slide 4 — Target users
- **Primary:** micro-vendors who need to prove income.
- **Secondary:** lenders / SACCOs / microfinance who need trustworthy records.
- **Customer:** anyone buying from the vendor (pays, gets a receipt too).

---

## Slide 5 — The solution
**Risiti turns each sale into a receipt that anyone can verify — forever.**
1. Vendor creates a charge.
2. Customer pays **USDC on Avalanche** (Core wallet, x402 flow).
3. Server **verifies the transfer on-chain** → issues a SHA-256 receipt.
4. Verified sales build a **credit report** a lender can trust.

---

## Slide 6 — Demo flow (show, don't tell)
1. **New sale** → vendor address + 2,600 TZS.
2. **Pay with Core** → confirm USDC transfer on Fuji (~2s finality).
3. **Receipt** → open the real transaction on **Snowtrace**.
4. **Verify** → “Authentic ✓”; edit one byte → “Tampered ✗”.
5. **Vendor credit report** → score, trend, printable & shareable.

_Have this running live. A working demo beats any slide._

---

## Slide 7 — Avalanche / blockchain implementation
- **Payment:** real **USDC** (ERC-20) transferred on **Avalanche Fuji C-Chain**.
- **Wallet:** **Core**, Avalanche’s native wallet (EIP-1193).
- **Verification:** server reads the chain (web3.py) — token, recipient, amount, success, no reuse.
- **Smart contract:** `ReceiptRegistry` anchors each receipt fingerprint on-chain
  (`anchor`, `anchoredAt`, `isAnchored`) → trustless verification.
- **Why Avalanche:** ~1–2s finality, near-zero fees, native USDC, EVM tooling.

_“We didn’t bolt blockchain on — the payment, the proof, and the verification all live on Avalanche.”_

---

## Slide 8 — Impact
- Each vendor gets an **ownable, tamper-proof sales history**.
- Lenders get **verifiable income data** → can extend credit safely.
- Receipts are **public & verifiable** — fraud is caught by a hash mismatch.
- A path from **informal cash** to **formal creditworthiness**.

---

## Slide 9 — Roadmap
- **Mobile-money on-ramp** (M-Pesa/Tigo/Airtel → USDC) — pay in TZS.
- Vendor accounts + exportable credit report for SACCOs.
- Offline queue + SMS/USSD for feature phones.
- Hosted deployment so customers pay from their own phones; mainnet.

---

## Slide 10 — Closing ask
**Risiti: every sale becomes proof. Every vendor becomes bankable.**
- Built on Avalanche, for Africa.
- We’re looking for: pilot vendors, a microfinance partner, and mentorship.

- Repo: `https://github.com/magesa133/risiti`
- Contract (Fuji): `<ADD_ADDRESS>` · Demo: `<link>`

_Thank you — “Risiti: verifiable receipts, real credit.”_

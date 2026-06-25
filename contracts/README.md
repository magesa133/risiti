# ReceiptRegistry contract

A minimal anchor: it stores a `bytes32` fingerprint (the SHA-256 of a receipt's
core facts) with the time and address that recorded it. No business data ever
touches the chain — only the fingerprint.

## Deploy to Avalanche Fuji (Remix — fastest for a hackathon)

1. Open <https://remix.ethereum.org> and paste `ReceiptRegistry.sol`.
2. Compile with Solidity `0.8.19+`.
3. In **Deploy & Run**, set environment to **Injected Provider — MetaMask**
   with MetaMask on the **Avalanche Fuji** network
   (RPC `https://api.avax-test.network/ext/bc/C/rpc`, chainId `43113`).
4. Get test AVAX from <https://faucet.avax.network> (select Fuji).
5. Click **Deploy**, then copy the deployed contract address.

## Wire it into the app (live mode)

```bash
export X402_MODE=live
export WEB3_RPC_URL=https://api.avax-test.network/ext/bc/C/rpc
export PRIVATE_KEY=0xyour_funded_fuji_key      # never commit this
export CONTRACT_ADDRESS=0xdeployed_address
python app.py
```

Now every receipt calls `anchor(fingerprint)` and the receipt page links to the
real transaction on [Snowtrace](https://testnet.snowtrace.io).

## ABI

The app only needs the `anchor(bytes32)` function and embeds its ABI inline in
[`app.py`](../app.py). `isAnchored` / `anchoredAt` are extra read helpers a
verifier UI can call to independently confirm a fingerprint on-chain.

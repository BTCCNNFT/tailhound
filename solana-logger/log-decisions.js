// TailHound Solana devnet decision logger.
//
// Every paper-trading decision (OPEN / CLOSE) is written to Solana devnet as
// a memo transaction from the agent's own devnet wallet — a tamper-evident,
// publicly verifiable decision log. Devnet only: no real funds, ever.
//
// Usage: node log-decisions.js
// Reads ../data/decisions.jsonl, posts memos for actions not yet on-chain,
// records signatures in ../data/onchain-log.json.
const fs = require("fs");
const path = require("path");
const {
  Connection, Keypair, PublicKey, Transaction, TransactionInstruction,
  sendAndConfirmTransaction, LAMPORTS_PER_SOL,
} = require("@solana/web3.js");

const MEMO_PROGRAM_ID = new PublicKey("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr");
const DATA = path.join(__dirname, "..", "data");
const WALLET_FILE = path.join(DATA, "devnet-wallet.json"); // devnet-only, gitignored
const DECISIONS = path.join(DATA, "decisions.jsonl");
const ONCHAIN_LOG = path.join(DATA, "onchain-log.json");
const RPC = process.env.SOLANA_DEVNET_RPC || "https://api.devnet.solana.com";

function loadWallet() {
  if (fs.existsSync(WALLET_FILE)) {
    return Keypair.fromSecretKey(Uint8Array.from(JSON.parse(fs.readFileSync(WALLET_FILE))));
  }
  const kp = Keypair.generate();
  fs.mkdirSync(DATA, { recursive: true });
  fs.writeFileSync(WALLET_FILE, JSON.stringify(Array.from(kp.secretKey)));
  console.log("created devnet wallet:", kp.publicKey.toBase58());
  return kp;
}

async function ensureFunded(conn, wallet) {
  const bal = await conn.getBalance(wallet.publicKey);
  console.log(`devnet balance: ${bal / LAMPORTS_PER_SOL} SOL`);
  if (bal >= 0.05 * LAMPORTS_PER_SOL) return true;
  try {
    console.log("requesting devnet airdrop (1 SOL)...");
    const sig = await conn.requestAirdrop(wallet.publicKey, LAMPORTS_PER_SOL);
    const bh = await conn.getLatestBlockhash();
    await conn.confirmTransaction({ signature: sig, ...bh }, "confirmed");
    console.log("airdrop confirmed:", sig);
    return true;
  } catch (e) {
    console.error("airdrop failed (rate limit is common):", e.message);
    console.error("fund manually: https://faucet.solana.com ->", wallet.publicKey.toBase58());
    return false;
  }
}

function pendingActions() {
  if (!fs.existsSync(DECISIONS)) return [];
  const done = fs.existsSync(ONCHAIN_LOG)
    ? JSON.parse(fs.readFileSync(ONCHAIN_LOG)) : {};
  const pending = [];
  for (const line of fs.readFileSync(DECISIONS, "utf8").split("\n")) {
    if (!line.trim()) continue;
    const entry = JSON.parse(line);
    for (const a of entry.actions || []) {
      const id = `${entry.cycle_at}:${a.action}:${a.mint}`;
      if (!done[id]) pending.push({ id, cycle_at: entry.cycle_at, ...a });
    }
  }
  return { pending, done };
}

async function main() {
  const conn = new Connection(RPC, "confirmed");
  const wallet = loadWallet();
  console.log("agent devnet wallet:", wallet.publicKey.toBase58());
  const { pending, done } = pendingActions();
  console.log(`pending decisions to log on-chain: ${pending.length}`);
  if (!pending.length) return;
  if (!(await ensureFunded(conn, wallet))) {
    console.log("not funded; decisions remain pending (no state changed)");
    return;
  }
  for (const a of pending) {
    const price = a.action === "OPEN" ? a.entry_price : a.exit_price;
    const score = a.entry_score ?? a.last_score ?? "";
    const memo = `TailHound ${a.action} ${a.name} mint=${a.mint} score=${score} ` +
      `price_usd=${price} at=${a.cycle_at} paper-trade Data by CoinGecko API`;
    const ix = new TransactionInstruction({
      keys: [{ pubkey: wallet.publicKey, isSigner: true, isWritable: true }],
      programId: MEMO_PROGRAM_ID,
      data: Buffer.from(memo, "utf8"),
    });
    const tx = new Transaction().add(ix);
    tx.feePayer = wallet.publicKey;
    tx.recentBlockhash = (await conn.getLatestBlockhash()).blockhash;
    tx.sign(wallet);
    const sig = await conn.sendRawTransaction(tx.serialize());
    // Confirm via HTTPS polling (websocket subscriptions fail behind some proxies)
    for (let i = 0; i < 60; i++) {
      const st = await conn.getSignatureStatuses([sig]);
      const v = st.value[0];
      if (v && (v.confirmationStatus === "confirmed" || v.confirmationStatus === "finalized")) {
        if (v.err) throw new Error("tx failed: " + JSON.stringify(v.err));
        break;
      }
      if (i === 59) throw new Error("confirm timeout: " + sig);
      await new Promise(r => setTimeout(r, 2000));
    }
    done[a.id] = { signature: sig, memo, logged_at: new Date().toISOString(),
                   explorer: `https://explorer.solana.com/tx/${sig}?cluster=devnet` };
    fs.writeFileSync(ONCHAIN_LOG, JSON.stringify(done, null, 2));
    console.log(`logged ${a.action} ${a.name}: ${done[a.id].explorer}`);
  }
}

main().catch(e => { console.error(e); process.exit(1); });

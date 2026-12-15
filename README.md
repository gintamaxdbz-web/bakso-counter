# 🍜 Bakso Counter — Slamet's Warung on Gno.land

A complete Indonesian meatball-soup stall (*warung bakso*) running as a
single realm on Gno.land. No frontend, no backend, no database — the menu
board, order queue, escrow, loyalty stamps, ratings and leaderboard are
all on-chain state, rendered by the realm itself.

**Live on Onyx testnet (`onyx-1`):**
https://onyx.testnets.gno.land/r/g1lkuxp0cqqskfzqwnars9ga088lj63ng8d7zztd/baksocounter

Realm path: `gno.land/r/g1lkuxp0cqqskfzqwnars9ga088lj63ng8d7zztd/baksocounter`
Deployed at height 1870917, tx `YlaHYgMjGoyHXuY7/YLWYEBFWxMmxMFAvr5I2ExRGLs=`.

Built for the **Gnome Tavern Hackathon** (DoraHacks, Gno.land):
$40,000 in GNOT, upfront $10,000 across 16 projects
(1st $2,000 · 2nd $1,000 · 14× Builder Award $500), deadline
18 Dec 2026 01:00 UTC. Judging: technical 40% · user appeal 20% ·
creativity 20% · documentation & demo 20%.

## Why a bakso stall?

Every hackathon has a bounty board and an expense splitter. A warung is a
real small business with real state transitions — menu, queue, escrow,
refunds, loyalty, reputation — that map cleanly onto a realm and that
anyone can understand in ten seconds. It is also the actual business the
builder's character Slamet runs in his anime series: customers come to
one locked counter, one bowl at a time.

## How it works

| Step | Call | Money |
|---|---|---|
| Order a bowl | `Order(itemID, qty, note)` + `-send <total>ugnot` | coins locked in **escrow** in the realm; overpayment refunded instantly |
| Cook starts | `StartCooking(orderID)` (cook/owner) | — |
| Bowl served | `Serve(orderID)` (cook/owner) | escrow **released to owner**, customer earns 1 stamp per bowl |
| Change of mind | `CancelOrder(orderID)` (customer while queued, owner anytime unserved) | **full refund**; free bowls return their stamps |
| Loyalty | `RedeemFreeBowl(itemID, note)` | 10 stamps → 1 free bowl, same queue |
| Reputation | `Rate(orderID, stars, comment)` | customer-only, once, after serving |
| Tip jar | `TipCook(note)` + `-send <amount>ugnot` | forwarded to the cook in the same tx |

Owner admin: `AddMenuItem`, `SetPrice`, `SetAvailable`, `SetStallOpen`,
`SetCook`, `Sweep` (stray coins above escrow obligations only — customer
escrow can never be swept).

Pages rendered by the realm: home/menu board, `queue`, `regulars`
(loyalty leaderboard), `reviews`, `order/<id>`.

## Try it (Onyx testnet)

Get test GNOT from https://faucet.gno.land (Onyx), then:

```bash
# Order Bakso Urat (item 2, 0.8 GNOT), extra sambal
gnokey maketx call \
  -pkgpath gno.land/r/g1lkuxp0cqqskfzqwnars9ga088lj63ng8d7zztd/baksocounter \
  -func Order -args 2 -args 1 -args "extra sambal" -send 800000ugnot \
  -gas-fee 10000ugnot -gas-wanted 10000000 \
  -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 <your-key>

# Rate it after serving, tip the cook, check your stamps
gnokey maketx call -pkgpath <path> -func Rate -args <orderID> -args 5 \
  -args "broth is rich, meatballs bouncy" ... <your-key>
gnokey query vm/qeval -data "<path>.StampsOf(\"<your-g1-address>\")" \
  -remote https://rpc.onyx.testnets.gno.land:443
```

## Security notes

- **Payable entry points** (`Order`, `TipCook`) require
  `cur.Previous().IsUserCall()` *before* reading `unsafe.OriginSend()`,
  per official Gno guidance: the origin-send envelope only provably
  landed at this realm for a direct EOA call; a `maketx run` ephemeral
  realm or intermediary could otherwise fake payment.
- Envelope must be exactly one coin, `ugnot` denom; underpayment panics
  (tx reverts, coins return); overpayment is refunded in the same tx.
- **Balance cross-check** before accepting escrow/tips, and before every
  payout (`RealmSend` banker, `GetCoin` check).
- **Checks-effects-interactions**: status/stamps/escrow accounting update
  before any `SendCoins`.
- `escrowHeld` accounting means `Sweep` can only take coins *above*
  customer obligations.
- Input caps everywhere (qty, note/comment/name length, price bounds,
  menu size); all user text is markdown-escaped in `Render` (no heading/
  link/form injection into the realm page).
- Integer `ugnot` math only; no floats anywhere.
- Menu edits never rewrite history: orders snapshot item name and total.

## Develop

Toolchain: Gno **v1.8.1** (`gno`, `gnokey`).

```bash
cd baksocounter
gno fmt -w .
gno lint ./...
gno test -v ./...
```

6 unit tests cover the seeded menu, GNOT formatting, markdown escaping,
free-bowl redeem/cancel stamp accounting, one-time ratings, and all
Render pages. Payable paths need a direct EOA call (`IsUserCall`), which
the unit-test realm cannot impersonate, so they are proven live on Onyx
instead — see the demo video and the queue/reviews pages.

Deploy (own namespace, Onyx):

```bash
gnokey maketx addpkg \
  -pkgpath gno.land/r/<your-g1-address>/baksocounter -pkgdir . \
  -gas-fee 50000ugnot -gas-wanted 40000000 \
  -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 <your-key>
```

Note: Onyx runs an inert code-submission policy — a new package parks
until a chain approver enables it (`vm/qpkgmeta_json` shows status).

`rpc-bridge.py` in this repo is a small dev helper used to deploy from a
VM whose egress proxy breaks gnokey's TLS: it bridges localhost JSON-RPC
to the Onyx RPC. It is not part of the realm.

## Roadmap (retention)

- Mainnet deploy + monthly menu specials voted by regulars
- `p/` package extraction of pricing/loyalty logic for other food stalls
- Adena-friendly order forms via gnoweb Actions
- Multi-stall franchise registry: any warung can open its own counter

## License

MIT. The soup is fictional; the escrow is real (testnet).

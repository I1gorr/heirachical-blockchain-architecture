# Hierarchical Blockchain Consensus Simulator (FastAPI + Ethereum)

A beginner-friendly backend demonstrating hierarchical consensus across multiple levels and automatic persistence of final results to an Ethereum smart contract (Hardhat local or any RPC node).

## 1) Project Overview

- Simulates a hierarchy of nodes where probabilities/decisions propagate upward using selectable consensus algorithms.
- The backend exposes APIs to run simulations and to read/write results on-chain.
- Integration path: Frontend (simulation UI) → FastAPI backend → Ethereum smart contract (Hardhat node).

## 2) Architecture Explanation

- `backend/consensus.py`: Implements consensus algorithms (Average, Majority, Weighted, Probabilistic Threshold) and propagation helpers.
- `backend/simulation.py`: Builds the hierarchy and runs the end-to-end simulation using the chosen algorithm.
- `backend/blockchain.py`: Simple in-memory block list for local auditability of results.
- `backend/ethereum_utils.py`: Web3.py utilities to connect to RPC, load ABI, sign and send EIP-1559 transactions, and read on-chain results.
- `backend/main.py`: FastAPI app. Handles `/simulate`, Ethereum endpoints, startup env loading, and logging.

Flow (high level):

```mermaid
flowchart LR
  A[Frontend] --> B[FastAPI Backend]
  B --> C[Consensus Algorithms]
  C --> D[Final Result]
  B --> E[(Ethereum Smart Contract)]
  D -->|storeConsensus| E
  E -->|getTotalRecords/getNodeIdByIndex|get B
```

## 3) Setup & Run Instructions

Prerequisites
- Python 3.11+
- Node.js + Hardhat (`npx hardhat` available)

Start Hardhat
```bash
cd "./hardhat"
npx hardhat node
```

Install backend and run API
```bash
cd "./backend"
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Example `.env` in `backend/`
```ini
# RPC for local Hardhat
INFURA_URL=http://127.0.0.1:8545

# Deployed contract (Hardhat default address after deploy)
CONTRACT_ADDRESS=0x5fbdb2315678afecb367f032d93f642f64180aa3

# Wallet used to sign txs (Hardhat first account)
PRIVATE_KEY=<first_hardhat_account_private_key>
ACCOUNT_ADDRESS=<matching_address>

# Optional if ABI is not at default artifact path
# CONTRACT_ABI_PATH=/absolute/path/to/ConsensusStorage.json
```

On startup you should see:
```
✅ Ethereum connected to Hardhat local node
```

## 4) Endpoints

- `GET /ethereum/status` → shows connection and network name.
- `POST /simulate` → runs consensus, auto-stores on-chain, returns `tx_hash`.
- `POST /ethereum/store` → manual test write to the contract.
- `GET /ethereum/results` → lists stored on-chain consensus entries.

### Realtime events

- `WS /ws/simulations` → WebSocket that broadcasts a message whenever `/simulate` completes.
- Message shape:
```json
{
  "type": "simulation_result",
  "simulation_id": "...",
  "final_decision": 1,
  "blockchain_hash": "<local block hash>",
  "tx_hash": "0x..." // optional when on-chain write succeeds
}
```

## 5) Example Commands

Status
```bash
curl -s http://127.0.0.1:8000/ethereum/status
```

Run simulation
```bash
curl -s -X POST http://127.0.0.1:8000/simulate \
  -H "Content-Type: application/json" \
  -d '{"hierarchy_levels":3,"nodes_per_level":[4,2,1],"consensus_algorithm":"average_consensus"}'
```

Manual store
```bash
curl -s -X POST http://127.0.0.1:8000/ethereum/store \
  -H "Content-Type: application/json" \
  -d '{"node_id":"node-123","decision":1,"probability":0.73,"timestamp":1730612345}'
```

Read all results
```bash
curl -s http://127.0.0.1:8000/ethereum/results
```

WebSocket (view in browser devtools or via `wscat`):
```bash
npx wscat -c ws://127.0.0.1:8000/ws/simulations
```

## 6) Console Output Expectations

- On startup: `✅ Ethereum connected to Hardhat local node`
- On simulate success: `✅ Auto-store on-chain success: tx_hash=0x...`

Backend also broadcasts a WebSocket message consumed by the frontend to update the live card automatically (no manual refresh needed).

## 7) Troubleshooting

- Port already in use (8000): Change `--port` or stop the other process.
- RPC connection failure: Ensure Hardhat is running at `http://127.0.0.1:8545`, check `.env` RPC and firewall.
- Missing ABI or contract address: Provide `CONTRACT_ADDRESS` and (optionally) `CONTRACT_ABI_PATH`. Confirm your artifact exists.

## 8) Notes on Scalability and Real-World Usage

- Batch writes to reduce on-chain overhead; consider off-chain aggregation.
- Index on-chain events with The Graph or a simple indexer for fast queries.
- Deploy to L2 (OP, Arbitrum, Base) for lower fees and faster confirmation.
- Add access control/roles in the contract and secure secrets in production.


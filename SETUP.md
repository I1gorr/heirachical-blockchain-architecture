# Setup Guide

## Quick Start

### 1. Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Optional: Configure Ethereum
cp .env.example .env
# Edit .env with your Ethereum settings

# Run server
python main.py
```

The backend will run on `http://localhost:8000`

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will run on `http://localhost:3000`

### 3. Hardhat Setup (Optional - for Ethereum integration)

```bash
cd hardhat
npm install

# Compile contracts
npm run compile

# In Terminal 1: Start local Hardhat node
npm run node

# In Terminal 2: Deploy contract
npm run deploy:local
```

After deployment, copy the contract address to `backend/.env`:
```
CONTRACT_ADDRESS=<deployed_address>
ETHEREUM_RPC_URL=http://localhost:8545
ETHEREUM_ACCOUNT_ADDRESS=<your_account_address>
ETHEREUM_PRIVATE_KEY=<your_private_key>
```

## Testing Without Ethereum

The system works completely without Ethereum. Just skip the Hardhat setup. The backend will:
- Store consensus results in a local blockchain (in-memory)
- Generate blockchain hashes
- Not require any Ethereum configuration

## Example Simulation

1. Open frontend at `http://localhost:3000`
2. Configure:
   - Hierarchy Levels: 3
   - Nodes per Level: [4, 2, 1] (4 bottom nodes, 2 middle, 1 top)
   - Consensus Algorithm: Average Consensus
3. Click "Run Simulation"
4. Watch the visualization show decisions propagating up the hierarchy
5. View blockchain blocks in the right panel

## Troubleshooting

### Backend won't start
- Ensure Python 3.9+ is installed
- Check all dependencies are installed: `pip install -r requirements.txt`
- Verify port 8000 is available

### Frontend won't start
- Ensure Node.js 18+ is installed
- Run `npm install` in the frontend directory
- Check port 3000 is available

### Ethereum connection fails
- This is normal if Ethereum is not configured
- The system works without Ethereum
- If you want Ethereum:
  - Start Hardhat node: `cd hardhat && npm run node`
  - Deploy contract: `npm run deploy:local`
  - Update `backend/.env` with contract address and account details

### CORS errors
- Backend CORS is configured to allow all origins in development
- Ensure backend is running before starting frontend

## Production Deployment

For production:
1. Set specific CORS origins in `backend/main.py`
2. Use environment variables for all sensitive data
3. Deploy smart contract to a real network (Sepolia testnet or mainnet)
4. Use secure key management for private keys
5. Set up proper authentication if exposing APIs


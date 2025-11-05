from fastapi import FastAPI, HTTPException
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import time
from models import (
    SimulationRequest, SimulationResponse, ConsensusAlgorithm,
    ConsensusResult, BlockchainBlock
)
from simulation import run_simulation
from blockchain import BlockchainStorage
from pydantic import BaseModel
import ethereum_utils as eth
from dotenv import load_dotenv
import os
import asyncio
import json

# Ensure .env is loaded at startup (per spec)
load_dotenv()

app = FastAPI(title="Hierarchical Blockchain Decision System", version="1.0.0")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize blockchain storage
blockchain = BlockchainStorage()

# In-memory WebSocket connection pool for simulation events
ws_connections: set[WebSocket] = set()

async def broadcast_simulation_event(event: dict) -> None:
    if not ws_connections:
        return
    message = json.dumps(event)
    stale: list[WebSocket] = []
    for ws in list(ws_connections):
        try:
            await ws.send_text(message)
        except Exception:
            stale.append(ws)
    for ws in stale:
        ws_connections.discard(ws)
@app.on_event("startup")
def on_startup():
    try:
        status = eth.ethereum_status()
        if status.get("connected") and status.get("network") == "Hardhat":
            print("✅ Ethereum connected to Hardhat local node")
    except Exception:
        # Keep startup clean without stack traces
        pass



@app.get("/")
def root():
    return {"message": "Hierarchical Blockchain Decision System API"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "ethereum_connected": blockchain.ethereum_enabled,
        "blocks_stored": len(blockchain.blocks)
    }


@app.post("/simulate", response_model=SimulationResponse)
def simulate(request: SimulationRequest):
    """
    Run a hierarchical consensus simulation.
    """
    try:
        # Validate request
        if request.hierarchy_levels < 1:
            raise HTTPException(status_code=400, detail="Hierarchy must have at least 1 level")
        
        if len(request.nodes_per_level) != request.hierarchy_levels:
            raise HTTPException(
                status_code=400, 
                detail=f"nodes_per_level must have {request.hierarchy_levels} elements"
            )
        
        # Run simulation
        response = run_simulation(request)
        
        # Store result in blockchain
        consensus_result = ConsensusResult(
            node_id=response.final_node.id,
            algorithm=request.consensus_algorithm,
            result=response.final_node.probability,
            decision=response.final_decision,
            timestamp=time.time()
        )
        
        block = blockchain.create_block(consensus_result)
        response.blockchain_hash = block.hash

        # Also store on Ethereum via utility (independent of local in-memory chain)
        try:
            tx_hash = eth.store_result_on_chain(
                node_id=consensus_result.node_id,
                algorithm=consensus_result.algorithm,
                result=consensus_result.result,
                decision=consensus_result.decision,
                timestamp=consensus_result.timestamp,
            )
            if tx_hash:
                response.tx_hash = tx_hash
                print(f"✅ Auto-store on-chain success: tx_hash={tx_hash}")
        except Exception:
            # Non-fatal for the simulation API
            print("⚠️ Ethereum store failed: write during /simulate")
        
        # Broadcast simulation result to connected WebSocket clients
        try:
            print(f"📡 WebSocket broadcast: {response.simulation_id}")
            asyncio.create_task(
                broadcast_simulation_event(
                    {
                        "type": "simulation_result",
                        "simulation_id": response.simulation_id,
                        "final_decision": response.final_decision,
                        "blockchain_hash": response.blockchain_hash,
                        "tx_hash": getattr(response, "tx_hash", None),
                    }
                )
            )
        except Exception:
            pass

        return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/blockchain/blocks", response_model=List[BlockchainBlock])
def get_blocks():
    """Get all blockchain blocks."""
    return blockchain.get_all_blocks()


@app.get("/blockchain/blocks/{block_id}", response_model=BlockchainBlock)
def get_block(block_id: str):
    """Get a specific block by ID."""
    block = blockchain.get_block_by_id(block_id)
    if not block:
        raise HTTPException(status_code=404, detail="Block not found")
    return block


@app.get("/consensus/algorithms")
def get_algorithms():
    """Get available consensus algorithms."""
    return {
        "algorithms": [
            {
                "name": "average_consensus",
                "description": "Mean of child probabilities"
            },
            {
                "name": "majority_vote",
                "description": "Majority 1/0 decisions from children"
            },
            {
                "name": "weighted_consensus",
                "description": "Weights assigned to child nodes based on confidence"
            },
            {
                "name": "probabilistic_threshold",
                "description": "If average > 0.6, final = 1 else 0"
            }
        ]
    }


class EthereumStoreRequest(BaseModel):
    node_id: str | None = None
    decision: int | None = None
    probability: float | None = None
    timestamp: float | None = None


@app.get("/ethereum/results")
def ethereum_results():
    try:
        return {"results": eth.get_all_results()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ethereum/store")
def ethereum_store(payload: EthereumStoreRequest):
    try:
        node_id = payload.node_id or "manual-test"
        decision = int(payload.decision) if payload.decision is not None else 1
        probability = float(payload.probability) if payload.probability is not None else 0.5
        ts = payload.timestamp or time.time()
        tx_hash = eth.store_result_on_chain(
            node_id=node_id,
            algorithm=ConsensusAlgorithm.AVERAGE_CONSENSUS,
            result=probability,
            decision=decision,
            timestamp=ts,
        )
        if not tx_hash:
            raise HTTPException(status_code=500, detail="Failed to submit transaction")
        return {"tx_hash": tx_hash}
    except HTTPException:
        raise
    except Exception as e:
        print("⚠️ Ethereum store failed: POST /ethereum/store")
        raise HTTPException(status_code=500, detail="Ethereum write failed")


@app.get("/ethereum/status")
def ethereum_status():
    try:
        st = eth.ethereum_status()
        # Return the minimal shape requested, include network name
        return {"connected": bool(st.get("connected")), "network": st.get("network", "unknown")}
    except Exception as e:
        return {"connected": False, "network": "unknown"}


@app.websocket("/ws/simulations")
async def websocket_simulations(ws: WebSocket):
    await ws.accept()
    ws_connections.add(ws)
    try:
        while True:
            # Keep the connection alive; ignore client messages
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_connections.discard(ws)
    except Exception:
        ws_connections.discard(ws)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


import os
import json
import time
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from web3 import Web3
from web3.contract.contract import Contract


# Load .env if present
load_dotenv()


HARDHAT_DEFAULT_RPC = "http://127.0.0.1:8545"
# Fallback to a commonly used local-dev private key if none provided (Hardhat first account)
# It is strongly recommended to set ETHEREUM_PRIVATE_KEY in your .env when possible.
HARDHAT_FALLBACK_PRIVKEY = os.getenv(
    "HARDHAT_FALLBACK_PRIVKEY",
    "0x59c6995e998f97a5a0044976f8e5b5bafe6e9b0a9975e3f5b1c3c6d5b9d4c8f7",
)


# Project-specific defaults provided by the user
CONTRACT_ADDRESS_DEFAULT = os.getenv(
    "CONTRACT_ADDRESS",
    "0x5fbdb2315678afecb367f032d93f642f64180aa3",
)
ARTIFACT_PATH_DEFAULT = os.getenv(
    "CONTRACT_ABI_PATH",
    os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "hardhat/artifacts/contracts/ConsensusStorage.sol/ConsensusStorage.json",
    ),
)


def get_web3() -> Web3:
    # Prefer INFURA_URL (per spec), fallback to local Hardhat
    rpc_url = os.getenv("INFURA_URL") or os.getenv("ETHEREUM_RPC_URL") or HARDHAT_DEFAULT_RPC
    w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 10}))
    if not w3.is_connected():
        raise RuntimeError(f"Failed to connect to Ethereum node at {rpc_url}")
    try:
        chain_id = w3.eth.chain_id
        if chain_id == 31337 or "127.0.0.1" in rpc_url:
            print("✅ Ethereum connected to Hardhat local node")
    except Exception:
        # Keep quiet if chain id not available
        pass
    return w3
def _normalize_address(addr: str) -> str:
    if not isinstance(addr, str):
        raise ValueError("Address must be string")
    addr = addr.strip().lower()
    if not addr.startswith("0x"):
        raise ValueError("Address must start with 0x")
    if len(addr) != 42:
        raise ValueError("Address length invalid")
    return Web3.to_checksum_address(addr)


def _normalize_privkey(pk: str) -> str:
    if not isinstance(pk, str):
        raise ValueError("Private key must be string")
    s = pk.strip().lower()
    if s.startswith("<") and s.endswith(">"):
        # Prevent placeholders like <Hardhat account 0 address>
        raise ValueError("Private key placeholder detected; set a real PRIVATE_KEY")
    if not s.startswith("0x"):
        s = "0x" + s
    # 32 bytes => 64 hex chars + 2 for 0x
    hex_part = s[2:]
    int(hex_part, 16)  # validate hex
    if len(hex_part) != 64:
        raise ValueError("Private key length invalid; expected 32 bytes")
    return s



def load_abi(artifact_path: Optional[str] = None) -> List[Dict[str, Any]]:
    # Try explicit arg, env path, local contract_abi.json, then Hardhat artifact
    candidate_paths: List[str] = []
    if artifact_path:
        candidate_paths.append(artifact_path)
    env_path = os.getenv("CONTRACT_ABI_PATH")
    if env_path:
        candidate_paths.append(env_path)
    # backend/contract_abi.json
    candidate_paths.append(os.path.join(os.path.dirname(__file__), "contract_abi.json"))
    # repo hardhat artifact
    candidate_paths.append(ARTIFACT_PATH_DEFAULT)

    last_error: Optional[Exception] = None
    for path in candidate_paths:
        try:
            if path and os.path.exists(path):
                with open(path, "r") as f:
                    data = json.load(f)
                if isinstance(data, dict) and "abi" in data:
                    return data["abi"]
                return data  # type: ignore[return-value]
        except Exception as e:
            last_error = e
            continue
    # If nothing worked, raise
    if last_error:
        raise last_error
    raise FileNotFoundError("Contract ABI not found. Provide CONTRACT_ABI_PATH or contract_abi.json")


def get_contract(
    w3: Optional[Web3] = None,
    contract_address: Optional[str] = None,
    artifact_path: Optional[str] = None,
) -> Contract:
    w3_inst = w3 or get_web3()
    abi = load_abi(artifact_path)
    address = Web3.to_checksum_address(contract_address or CONTRACT_ADDRESS_DEFAULT)
    return w3_inst.eth.contract(address=address, abi=abi)


def _resolve_signer(w3: Web3) -> Dict[str, str | bool]:
    """
    Determine sending mode and addresses.
    - If PRIVATE_KEY provided: sign locally and send_raw_transaction.
    - Else if node has unlocked accounts (e.g., Hardhat): use first account and send via transact().
    Returns dict: { private_key?, address, use_signing }
    """
    privkey = os.getenv("PRIVATE_KEY") or os.getenv("ETHEREUM_PRIVATE_KEY")
    account_env = os.getenv("ACCOUNT_ADDRESS") or os.getenv("ETHEREUM_ACCOUNT_ADDRESS")

    # Try env address first
    from_address: Optional[str] = None
    if account_env:
        try:
            from_address = _normalize_address(account_env)
        except Exception:
            from_address = None

    # If no env address, try node accounts (Hardhat exposes unlocked accounts)
    if from_address is None:
        try:
            node_accounts = getattr(w3.eth, "accounts", [])
            if node_accounts:
                from_address = _normalize_address(node_accounts[0])
        except Exception:
            pass

    # If still no address but we have a privkey, derive address
    if from_address is None and privkey:
        try:
            norm_pk = _normalize_privkey(privkey)
            from_address = w3.eth.account.from_key(norm_pk).address
            privkey = norm_pk
        except Exception:
            pass

    if not from_address:
        raise RuntimeError("No sender address available. Set ACCOUNT_ADDRESS or use Hardhat node with unlocked accounts.")

    # Decide mode
    # Normalize private key if present
    norm_pk_out = ""
    use_signing = False
    if privkey:
        norm_pk_out = _normalize_privkey(privkey)
        use_signing = True
    return {"private_key": norm_pk_out, "address": from_address, "use_signing": use_signing}


def store_result_on_chain(node_id: str, algorithm: Any, result: float, decision: int, timestamp: Optional[float] = None) -> Optional[str]:
    """
    Store on-chain using EIP-1559 tx. Result scaled by 1e4.
    Returns tx hash string or None.
    """
    try:
        w3 = get_web3()
        contract = get_contract(w3)
        signer = _resolve_signer(w3)
        probability_scaled = int(round(float(result) * 10000))
        ts = int(timestamp or time.time())

        # Prepare common call
        fn = contract.functions.storeConsensus(
            str(node_id), int(decision), int(probability_scaled), int(ts)
        )
        from_addr = _normalize_address(signer["address"])  # type: ignore[index]

        if signer["use_signing"]:  # type: ignore[index]
            nonce = w3.eth.get_transaction_count(from_addr)
            tx = contract.functions.storeConsensus(
                str(node_id), int(decision), int(probability_scaled), int(ts)
            ).build_transaction(
                {
                    "from": from_addr,
                    "nonce": nonce,
                    "chainId": w3.eth.chain_id,
                    "maxFeePerGas": w3.to_wei("2", "gwei"),
                    "maxPriorityFeePerGas": w3.to_wei("1", "gwei"),
                    "gas": 200000,
                }
            )
            print(
                f"Sending signed tx from={from_addr} to={contract.address} nonce={tx['nonce']} gas={tx['gas']} fee={tx.get('maxFeePerGas')} pfee={tx.get('maxPriorityFeePerGas')}"
            )
            signed = w3.eth.account.sign_transaction(tx, signer["private_key"])  # type: ignore[index]
            tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
        else:
            # Use unlocked Hardhat account path
            tx_params = {
                "from": from_addr,
                "maxFeePerGas": w3.to_wei("2", "gwei"),
                "maxPriorityFeePerGas": w3.to_wei("1", "gwei"),
                "gas": 200000,
            }
            print(
                f"Transacting (unlocked) from={from_addr} to={contract.address} gas={tx_params['gas']} fee={tx_params['maxFeePerGas']} pfee={tx_params['maxPriorityFeePerGas']}"
            )
            tx_hash = fn.transact(
                {
                    **tx_params
                }
            )
        print(f"✅ Stored consensus on Ethereum: {tx_hash.hex()}")
        return tx_hash.hex()
    except Exception as e:
        print(f"⚠️ Ethereum store failed: {e}")
        return None


def store_result_from_model(consensus_result: Any) -> Optional[str]:
    """Convenience wrapper for existing code paths that pass a model instance."""
    return store_result_on_chain(
        node_id=str(getattr(consensus_result, "node_id")),
        algorithm=getattr(consensus_result, "algorithm", None),
        result=float(getattr(consensus_result, "result")),
        decision=int(getattr(consensus_result, "decision")),
        timestamp=float(getattr(consensus_result, "timestamp", time.time())),
    )


def get_all_results() -> List[Dict[str, Any]]:
    """
    Read all stored results by iterating totalRecords and resolving nodeIds.
    Returns a list of dicts with nodeId, decision, probability (float), timestamp, blockIndex.
    """
    w3 = get_web3()
    contract = get_contract(w3)

    total_raw = contract.functions.getTotalRecords().call()
    total = int(total_raw)
    results: List[Dict[str, Any]] = []
    for i in range(total):
        node_id_raw = contract.functions.getNodeIdByIndex(i).call()
        node_id = str(node_id_raw)
        decision, probability_uint, ts, exists = contract.functions.getConsensus(node_id).call()
        results.append(
            {
                "nodeId": str(node_id),
                "decision": int(decision),
                "probability": float(int(probability_uint)) / 10000.0,
                "timestamp": int(ts),
                "blockIndex": int(i),
                "exists": bool(exists),
            }
        )
    return results


def ethereum_status() -> Dict[str, Any]:
    try:
        w3 = get_web3()
        chain_id = w3.eth.chain_id
        client = w3.client_version if hasattr(w3, "client_version") else ""
        network = "Hardhat" if chain_id == 31337 or "hardhat" in str(client).lower() else str(chain_id)
        return {"connected": True, "network": network, "chainId": chain_id}
    except Exception as e:
        return {"connected": False, "network": "unknown", "error": str(e)}



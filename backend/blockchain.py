import hashlib
import time
from typing import Optional
from models import ConsensusResult, BlockchainBlock
from web3 import Web3
import os
from dotenv import load_dotenv

load_dotenv()

class BlockchainStorage:
    def __init__(self):
        self.blocks = []
        self.ethereum_enabled = False
        self.web3 = None
        self.contract = None
        self.contract_address = os.getenv("CONTRACT_ADDRESS")
        
        # Try to initialize Ethereum connection
        try:
            rpc_url = os.getenv("ETHEREUM_RPC_URL", "http://localhost:8545")
            self.web3 = Web3(Web3.HTTPProvider(rpc_url))
            if self.web3.is_connected() and self.contract_address:
                # Load contract ABI (will be set from Hardhat compilation)
                # Try multiple possible paths
                possible_paths = [
                    os.getenv("CONTRACT_ABI_PATH"),
                    "../hardhat/artifacts/contracts/ConsensusStorage.sol/ConsensusStorage.json",
                    "hardhat/artifacts/contracts/ConsensusStorage.sol/ConsensusStorage.json",
                    os.path.join(os.path.dirname(__file__), "../hardhat/artifacts/contracts/ConsensusStorage.sol/ConsensusStorage.json")
                ]
                
                abi = None
                for abi_path in possible_paths:
                    if abi_path and os.path.exists(abi_path):
                        import json
                        with open(abi_path, 'r') as f:
                            contract_data = json.load(f)
                            # Handle both direct ABI and artifact structure
                            if isinstance(contract_data, dict):
                                abi = contract_data.get('abi', contract_data)
                            else:
                                abi = contract_data
                            break
                
                if abi:
                    self.contract = self.web3.eth.contract(
                        address=self.contract_address,
                        abi=abi
                    )
                    self.ethereum_enabled = True
                    print(f"Ethereum connection enabled. Contract: {self.contract_address}")
        except Exception as e:
            print(f"Ethereum connection not available: {e}")
    
    def create_block(self, consensus_result: ConsensusResult, previous_hash: Optional[str] = None) -> BlockchainBlock:
        """
        Create a new blockchain block storing the consensus result.
        """
        block_id = f"block_{len(self.blocks)}"
        timestamp = time.time()
        
        # Calculate previous hash
        if previous_hash is None:
            previous_hash = self.get_last_hash()
        
        # Create block data for hashing
        block_data = f"{block_id}{consensus_result.node_id}{consensus_result.result}{consensus_result.decision}{timestamp}{previous_hash}"
        block_hash = hashlib.sha256(block_data.encode()).hexdigest()
        
        block = BlockchainBlock(
            block_id=block_id,
            consensus_result=consensus_result,
            previous_hash=previous_hash,
            hash=block_hash,
            timestamp=timestamp
        )
        
        self.blocks.append(block)
        return block
    
    def get_last_hash(self) -> str:
        """Get the hash of the last block, or genesis hash if empty."""
        if not self.blocks:
            return "0" * 64  # Genesis hash
        return self.blocks[-1].hash
    
    def store_on_ethereum(self, block: BlockchainBlock) -> Optional[str]:
        """
        Store the consensus result on Ethereum smart contract.
        Returns transaction hash if successful, None otherwise.
        """
        if not self.ethereum_enabled or not self.contract:
            return None
        
        try:
            # Get account from environment
            account_address = os.getenv("ETHEREUM_ACCOUNT_ADDRESS")
            private_key = os.getenv("ETHEREUM_PRIVATE_KEY")
            
            if not account_address or not private_key:
                return None
            
            # Prepare transaction
            nonce = self.web3.eth.get_transaction_count(account_address)
            
            # Build transaction
            tx = self.contract.functions.storeConsensus(
                block.consensus_result.node_id,
                block.consensus_result.decision,
                int(block.consensus_result.result * 10000),  # Convert to int (scale by 10000)
                int(block.timestamp)
            ).build_transaction({
                'from': account_address,
                'nonce': nonce,
                'gas': 100000,
                'gasPrice': self.web3.eth.gas_price,
            })
            
            # Sign transaction
            signed_tx = self.web3.eth.account.sign_transaction(tx, private_key)
            
            # Send transaction
            tx_hash = self.web3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            # Wait for receipt (optional, can be async)
            # receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash)
            
            return tx_hash.hex()
        except Exception as e:
            print(f"Error storing on Ethereum: {e}")
            return None
    
    def get_all_blocks(self) -> list:
        """Get all stored blocks."""
        return self.blocks
    
    def get_block_by_id(self, block_id: str) -> Optional[BlockchainBlock]:
        """Get a specific block by ID."""
        for block in self.blocks:
            if block.block_id == block_id:
                return block
        return None


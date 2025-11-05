from pydantic import BaseModel
from typing import List, Optional, Dict
from enum import Enum


class ConsensusAlgorithm(str, Enum):
    AVERAGE_CONSENSUS = "average_consensus"
    MAJORITY_VOTE = "majority_vote"
    WEIGHTED_CONSENSUS = "weighted_consensus"
    PROBABILISTIC_THRESHOLD = "probabilistic_threshold"


class Node(BaseModel):
    id: str
    level: int
    parent_id: Optional[str] = None
    children_ids: List[str] = []
    probability: Optional[float] = 0.5  # default value
    decision: Optional[int] = None
    confidence: Optional[float] = None



class HierarchyLevel(BaseModel):
    level: int
    nodes: List[Node]


class ConsensusResult(BaseModel):
    node_id: str
    algorithm: ConsensusAlgorithm
    result: float
    decision: int
    timestamp: float


class BlockchainBlock(BaseModel):
    block_id: str
    consensus_result: ConsensusResult
    previous_hash: Optional[str] = None
    hash: str
    timestamp: float


class SimulationRequest(BaseModel):
    hierarchy_levels: int  # Number of hierarchy levels
    nodes_per_level: List[int]  # Nodes at each level [bottom to top]
    consensus_algorithm: ConsensusAlgorithm
    ml_probabilities: Optional[Dict[str, float]] = None  # Optional: specific probabilities per node


class SimulationResponse(BaseModel):
    simulation_id: str
    hierarchy: Dict[int, HierarchyLevel]
    final_decision: int
    final_node: Node
    blockchain_hash: Optional[str] = None
    tx_hash: Optional[str] = None


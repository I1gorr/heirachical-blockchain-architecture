import numpy as np
from typing import List, Dict
from models import Node, ConsensusAlgorithm


def average_consensus(children: List[Node]) -> float:
    """
    Calculate average consensus: mean of child probabilities.
    """
    if not children:
        return 0.0
    probabilities = [child.probability for child in children]
    return float(np.mean(probabilities))


def majority_vote(children: List[Node]) -> float:
    """
    Calculate majority vote: majority 1/0 decisions from children.
    Converts probabilities to binary decisions first.
    """
    if not children:
        return 0.0
    
    # Convert probabilities to binary decisions (threshold 0.5)
    decisions = [1 if child.probability >= 0.5 else 0 for child in children]
    majority = 1 if sum(decisions) > len(decisions) / 2 else 0
    return float(majority)


def weighted_consensus(children: List[Node]) -> float:
    """
    Calculate weighted consensus: weights assigned to child nodes based on confidence.
    Uses confidence if available, otherwise uses probability as confidence proxy.
    """
    if not children:
        return 0.0
    
    total_weight = 0.0
    weighted_sum = 0.0
    
    for child in children:
        # Use confidence if available, otherwise use probability as confidence proxy
        weight = child.confidence if child.confidence is not None else child.probability
        weighted_sum += child.probability * weight
        total_weight += weight
    
    if total_weight == 0:
        return 0.0
    
    return float(weighted_sum / total_weight)


def probabilistic_threshold(children: List[Node]) -> float:
    """
    Calculate probabilistic threshold: if average > 0.6, final = 1 else 0.
    """
    if not children:
        return 0.0
    
    avg = average_consensus(children)
    return 1.0 if avg > 0.6 else 0.0


def apply_consensus(children: List[Node], algorithm: ConsensusAlgorithm) -> float:
    """
    Apply the specified consensus algorithm to children nodes.
    """
    if algorithm == ConsensusAlgorithm.AVERAGE_CONSENSUS:
        return average_consensus(children)
    elif algorithm == ConsensusAlgorithm.MAJORITY_VOTE:
        return majority_vote(children)
    elif algorithm == ConsensusAlgorithm.WEIGHTED_CONSENSUS:
        return weighted_consensus(children)
    elif algorithm == ConsensusAlgorithm.PROBABILISTIC_THRESHOLD:
        return probabilistic_threshold(children)
    else:
        raise ValueError(f"Unknown consensus algorithm: {algorithm}")


def propagate_consensus_up(
    hierarchy: Dict[int, List[Node]],
    algorithm: ConsensusAlgorithm,
    max_level: int
) -> Dict[str, Node]:
    """
    Propagate consensus decisions up the hierarchy from bottom to top.
    Returns a dictionary of updated nodes by ID.
    """
    updated_nodes = {}
    
    # Process from bottom level (max_level) to top level (0)
    for level in range(max_level, -1, -1):
        if level not in hierarchy:
            continue
        
        for node in hierarchy[level]:
            # If node has children, calculate consensus from them
            if node.children_ids:
                children = [
                    updated_nodes.get(child_id) or 
                    next((n for n in hierarchy.get(level + 1, []) if n.id == child_id), None)
                    for child_id in node.children_ids
                ]
                children = [c for c in children if c is not None]
                
                if children:
                    # Calculate consensus result
                    consensus_value = apply_consensus(children, algorithm)
                    node.probability = consensus_value
                    node.decision = 1 if consensus_value >= 0.5 else 0
            
            # Set confidence for weighted consensus (use probability as proxy if not set)
            if node.confidence is None:
                node.confidence = abs(node.probability - 0.5) * 2  # Higher confidence when closer to 0 or 1
            
            updated_nodes[node.id] = node
    
    return updated_nodes


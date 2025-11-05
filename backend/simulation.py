import uuid
import random
from typing import Dict, List
from models import (
    Node, HierarchyLevel, ConsensusAlgorithm, 
    SimulationRequest, SimulationResponse, ConsensusResult
)
from consensus import propagate_consensus_up


def generate_ml_probabilities(node_ids: List[str], custom_probabilities: Dict[str, float] = None) -> Dict[str, float]:
    """
    Generate ML-predicted probabilities for nodes.
    In a real system, this would come from an ML model.
    For simulation, we use random values or custom probabilities if provided.
    """
    probabilities = {}
    for node_id in node_ids:
        if custom_probabilities and node_id in custom_probabilities:
            probabilities[node_id] = custom_probabilities[node_id]
        else:
            # Generate random probability between 0.0 and 1.0
            probabilities[node_id] = random.uniform(0.0, 1.0)
    return probabilities


def build_hierarchy(request: SimulationRequest) -> Dict[int, List[Node]]:
    """
    Build the hierarchical structure of nodes based on the simulation request.
    Level 0 is the top (final decision), higher levels go down.
    """
    hierarchy = {}
    
    # First pass: Create all nodes from top (level 0) to bottom
    for level in range(request.hierarchy_levels):
        nodes = []
        num_nodes = request.nodes_per_level[level] if level < len(request.nodes_per_level) else 1
        
        for i in range(num_nodes):
            node_id = f"node_{level}_{i}"
            
            node = Node(
                id=node_id,
                level=level,
                parent_id=None,
                children_ids=[]
            )
            nodes.append(node)
        
        hierarchy[level] = nodes
    
    # Second pass: Assign parent-child relationships
    # Each node at level N has children from level N+1
    for level in range(request.hierarchy_levels - 1):
        parent_nodes = hierarchy[level]
        child_nodes = hierarchy[level + 1]
        
        # Distribute children evenly among parents
        children_per_parent = len(child_nodes) // len(parent_nodes)
        remainder = len(child_nodes) % len(parent_nodes)
        
        child_idx = 0
        for parent_idx, parent in enumerate(parent_nodes):
            # Calculate how many children this parent gets
            num_children = children_per_parent + (1 if parent_idx < remainder else 0)
            
            # Assign children
            for _ in range(num_children):
                if child_idx < len(child_nodes):
                    child = child_nodes[child_idx]
                    parent.children_ids.append(child.id)
                    child.parent_id = parent.id
                    child_idx += 1
    
    return hierarchy


def run_simulation(request: SimulationRequest) -> SimulationResponse:
    """
    Run a complete simulation of hierarchical consensus.
    """
    # Build hierarchy structure
    hierarchy = build_hierarchy(request)
    
    # Generate ML probabilities for all leaf nodes (bottom level)
    all_leaf_node_ids = [node.id for node in hierarchy.get(request.hierarchy_levels - 1, [])]
    ml_probabilities = generate_ml_probabilities(all_leaf_node_ids, request.ml_probabilities)
    
    # Initialize leaf nodes with ML probabilities
    leaf_level = request.hierarchy_levels - 1
    for node in hierarchy.get(leaf_level, []):
        node.probability = ml_probabilities.get(node.id, random.uniform(0.0, 1.0))
        node.decision = 1 if node.probability >= 0.5 else 0
        node.confidence = abs(node.probability - 0.5) * 2
    
    # Propagate consensus up the hierarchy
    updated_nodes = propagate_consensus_up(hierarchy, request.consensus_algorithm, request.hierarchy_levels - 1)
    
    # Update hierarchy with updated nodes
    for level in hierarchy:
        hierarchy[level] = [updated_nodes.get(node.id, node) for node in hierarchy[level]]
    
    # Get final decision from top node (level 0)
    top_nodes = hierarchy.get(0, [])
    final_node = top_nodes[0] if top_nodes else None
    
    if not final_node:
        raise ValueError("No top-level node found")
    
    # Convert hierarchy to response format
    hierarchy_response = {}
    for level, nodes in hierarchy.items():
        hierarchy_response[level] = HierarchyLevel(level=level, nodes=nodes)
    
    return SimulationResponse(
        simulation_id=str(uuid.uuid4()),
        hierarchy=hierarchy_response,
        final_decision=final_node.decision or 0,
        final_node=final_node,
        blockchain_hash=None,
        tx_hash=None
    )


// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title ConsensusStorage
 * @dev Smart contract for storing hierarchical consensus results on Ethereum
 */
contract ConsensusStorage {
    struct ConsensusRecord {
        string nodeId;
        uint8 decision;  // 0 or 1
        uint256 probability;  // Scaled probability (0-10000, where 10000 = 1.0)
        uint256 timestamp;
        bool exists;
    }
    
    mapping(string => ConsensusRecord) public consensusRecords;
    mapping(uint256 => string) public blockIndexToNodeId;
    uint256 public totalRecords;
    
    event ConsensusStored(
        string indexed nodeId,
        uint8 decision,
        uint256 probability,
        uint256 timestamp,
        uint256 blockIndex
    );
    
    /**
     * @dev Store a consensus result
     * @param nodeId The node identifier
     * @param decision The final decision (0 or 1)
     * @param probability Scaled probability (0-10000)
     * @param timestamp Unix timestamp
     */
    function storeConsensus(
        string memory nodeId,
        uint8 decision,
        uint256 probability,
        uint256 timestamp
    ) public {
        require(decision == 0 || decision == 1, "Decision must be 0 or 1");
        require(probability <= 10000, "Probability must be <= 10000");
        
        ConsensusRecord memory record = ConsensusRecord({
            nodeId: nodeId,
            decision: decision,
            probability: probability,
            timestamp: timestamp,
            exists: true
        });
        
        consensusRecords[nodeId] = record;
        blockIndexToNodeId[totalRecords] = nodeId;
        totalRecords++;
        
        emit ConsensusStored(nodeId, decision, probability, timestamp, totalRecords - 1);
    }
    
    /**
     * @dev Get consensus record by node ID
     */
    function getConsensus(string memory nodeId) public view returns (
        uint8 decision,
        uint256 probability,
        uint256 timestamp,
        bool exists
    ) {
        ConsensusRecord memory record = consensusRecords[nodeId];
        return (
            record.decision,
            record.probability,
            record.timestamp,
            record.exists
        );
    }
    
    /**
     * @dev Get total number of stored consensus records
     */
    function getTotalRecords() public view returns (uint256) {
        return totalRecords;
    }
    
    /**
     * @dev Get node ID by block index
     */
    function getNodeIdByIndex(uint256 index) public view returns (string memory) {
        require(index < totalRecords, "Index out of bounds");
        return blockIndexToNodeId[index];
    }
}


import { useState, useEffect } from 'react'
import axios from 'axios'

const API_BASE = 'http://localhost:8000'

const CONSENSUS_ALGORITHMS = [
  { value: 'average_consensus', label: 'Average Consensus' },
  { value: 'majority_vote', label: 'Majority Vote' },
  { value: 'weighted_consensus', label: 'Weighted Consensus' },
  { value: 'probabilistic_threshold', label: 'Probabilistic Threshold' },
]

function SimulationPanel({ onRunSimulation, loading, result }) {
  const [hierarchyLevels, setHierarchyLevels] = useState(3)
  const [nodesPerLevel, setNodesPerLevel] = useState([1, 2, 4])
  const [consensusAlgorithm, setConsensusAlgorithm] = useState('average_consensus')
  const [algorithms, setAlgorithms] = useState([])

  useEffect(() => {
    fetchAlgorithms()
  }, [])

  const fetchAlgorithms = async () => {
    try {
      const response = await axios.get(`${API_BASE}/consensus/algorithms`)
      setAlgorithms(response.data.algorithms)
    } catch (error) {
      console.error('Error fetching algorithms:', error)
    }
  }

  const updateNodesPerLevel = (level, value) => {
    const newNodes = [...nodesPerLevel]
    newNodes[level] = parseInt(value) || 1
    setNodesPerLevel(newNodes)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    const config = {
      hierarchy_levels: hierarchyLevels,
      nodes_per_level: nodesPerLevel,
      consensus_algorithm: consensusAlgorithm,
    }
    onRunSimulation(config)
  }

  return (
    <div className="p-4 space-y-6">
      <h2 className="text-xl font-bold border-b border-gray-700 pb-2">
        Simulation Control
      </h2>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2">
            Hierarchy Levels
          </label>
          <input
            type="number"
            min="1"
            max="5"
            value={hierarchyLevels}
            onChange={(e) => {
              const levels = parseInt(e.target.value)
              setHierarchyLevels(levels)
              // Adjust nodes_per_level array
              const newNodes = Array(levels).fill(1).map((_, i) => nodesPerLevel[i] || 1)
              setNodesPerLevel(newNodes)
            }}
            className="w-full bg-gray-700 text-white px-3 py-2 rounded border border-gray-600"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">
            Nodes per Level (bottom to top)
          </label>
          <div className="space-y-2">
            {nodesPerLevel.map((count, level) => (
              <div key={level} className="flex items-center gap-2">
                <span className="text-xs text-gray-400 w-16">Level {level}:</span>
                <input
                  type="number"
                  min="1"
                  value={count}
                  onChange={(e) => updateNodesPerLevel(level, e.target.value)}
                  className="flex-1 bg-gray-700 text-white px-3 py-1 rounded border border-gray-600"
                />
              </div>
            ))}
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">
            Consensus Algorithm
          </label>
          <select
            value={consensusAlgorithm}
            onChange={(e) => setConsensusAlgorithm(e.target.value)}
            className="w-full bg-gray-700 text-white px-3 py-2 rounded border border-gray-600"
          >
            {CONSENSUS_ALGORITHMS.map((algo) => (
              <option key={algo.value} value={algo.value}>
                {algo.label}
              </option>
            ))}
          </select>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white font-bold py-2 px-4 rounded transition-colors"
        >
          {loading ? 'Running Simulation...' : 'Run Simulation'}
        </button>
      </form>

      {result && (
        <div className="mt-6 p-4 bg-gray-700 rounded border border-gray-600">
          <h3 className="font-bold mb-2">Last Simulation Result</h3>
          <div className="space-y-2 text-sm">
            <div>
              <span className="text-gray-400">Final Decision: </span>
              <span className={`font-bold ${result.final_decision === 1 ? 'text-green-400' : 'text-red-400'}`}>
                {result.final_decision}
              </span>
            </div>
            <div>
              <span className="text-gray-400">Final Probability: </span>
              <span className="font-mono">
                {result.final_node.probability?.toFixed(4) || 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-gray-400">Blockchain Hash: </span>
              <span className="font-mono text-xs break-all">
                {result.blockchain_hash || 'Not stored'}
              </span>
            </div>
            {result.tx_hash && (
              <div>
                <span className="text-gray-400">Tx Hash: </span>
                <span className="font-mono text-xs break-all text-green-400">
                  {result.tx_hash}
                </span>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default SimulationPanel


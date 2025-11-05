import { useState, useEffect } from 'react'
import axios from 'axios'
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
} from 'reactflow'
import 'reactflow/dist/style.css'
import SimulationPanel from './components/SimulationPanel'
import BlockchainPanel from './components/BlockchainPanel'
import EthereumPanel from './components/EthereumPanel'
import SimulationLiveCard from './components/SimulationLiveCard'

const API_BASE = 'http://localhost:8000'

function App() {
  const [nodes, setNodes, onNodesChange] = useNodesState([])
  const [edges, setEdges, onEdgesChange] = useEdgesState([])
  const [simulationResult, setSimulationResult] = useState(null)
  const [blockchainBlocks, setBlockchainBlocks] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchBlockchainBlocks()
  }, [])

  const fetchBlockchainBlocks = async () => {
    try {
      const response = await axios.get(`${API_BASE}/blockchain/blocks`)
      setBlockchainBlocks(response.data)
    } catch (error) {
      console.error('Error fetching blockchain blocks:', error)
    }
  }

  const runSimulation = async (config) => {
    setLoading(true)
    try {
      const response = await axios.post(`${API_BASE}/simulate`, config)
      setSimulationResult(response.data)
      
      // Visualize hierarchy
      visualizeHierarchy(response.data.hierarchy)
      
      // Refresh blockchain blocks
      await fetchBlockchainBlocks()
    } catch (error) {
      console.error('Simulation error:', error)
      alert('Error running simulation: ' + (error.response?.data?.detail || error.message))
    } finally {
      setLoading(false)
    }
  }

  const visualizeHierarchy = (hierarchy) => {
    const newNodes = []
    const newEdges = []
    const levelHeight = 200
    const nodeWidth = 150
    const nodeHeight = 100

    // Sort levels from top to bottom
    const sortedLevels = Object.keys(hierarchy).sort((a, b) => parseInt(a) - parseInt(b))

    sortedLevels.forEach((levelKey, levelIdx) => {
      const level = hierarchy[parseInt(levelKey)]
      const nodesInLevel = level.nodes
      const nodesCount = nodesInLevel.length
      const startX = window.innerWidth / 2 - (nodesCount - 1) * (nodeWidth + 50) / 2
      const y = 100 + levelIdx * levelHeight

      nodesInLevel.forEach((node, idx) => {
        const x = startX + idx * (nodeWidth + 50)
        const probability = node.probability || 0
        const decision = node.decision !== null ? node.decision : null
        
        // Color based on decision and probability
        let nodeColor = '#94a3b8'
        if (decision === 1) {
          nodeColor = '#10b981' // Green for decision 1
        } else if (decision === 0) {
          nodeColor = '#ef4444' // Red for decision 0
        }

        newNodes.push({
          id: node.id,
          type: 'default',
          position: { x, y },
          data: {
            label: (
              <div className="text-center">
                <div className="font-bold">{node.id}</div>
                <div className="text-sm">Level {level.level}</div>
                <div className="text-xs mt-1">
                  Prob: {probability.toFixed(3)}
                </div>
                {decision !== null && (
                  <div className="text-xs font-bold">
                    Decision: {decision}
                  </div>
                )}
              </div>
            ),
            nodeData: { decision, probability },
          },
          style: {
            background: nodeColor,
            color: '#fff',
            width: nodeWidth,
            height: nodeHeight,
            border: '2px solid #1e293b',
          },
        })

        // Create edges to children
        if (node.children_ids && node.children_ids.length > 0) {
          node.children_ids.forEach((childId) => {
            newEdges.push({
              id: `edge-${node.id}-${childId}`,
              source: node.id,
              target: childId,
              animated: true,
              style: { stroke: '#64748b', strokeWidth: 2 },
            })
          })
        }
      })
    })

    setNodes(newNodes)
    setEdges(newEdges)
  }

  return (
    <div className="h-screen w-screen flex flex-col bg-gray-900 text-white">
      <header className="bg-gray-800 p-4 shadow-lg">
        <h1 className="text-2xl font-bold">Hierarchical Blockchain Decision System</h1>
        <p className="text-sm text-gray-400">ML-driven consensus with Ethereum storage</p>
      </header>

      <div className="flex-1 flex overflow-hidden">
        {/* Left Panel - Simulation Controls */}
        <div className="w-80 bg-gray-800 border-r border-gray-700 overflow-y-auto">
          <SimulationPanel 
            onRunSimulation={runSimulation} 
            loading={loading}
            result={simulationResult}
          />
        </div>

        {/* Center - Visualization */}
        <div className="flex-1 relative">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            fitView
          >
            <Background />
            <Controls />
            <MiniMap 
              nodeColor={(node) => {
                // Extract decision from node data if available
                const nodeData = node.data;
                if (nodeData && nodeData.nodeData) {
                  return nodeData.nodeData.decision === 1 ? '#10b981' : '#ef4444';
                }
                // Fallback: check node style background color
                return node.style?.background || '#94a3b8';
              }}
            />
          </ReactFlow>
        </div>

        {/* Right Panel - Live + Ethereum + Blockchain State */}
        <div className="w-80 bg-gray-800 border-l border-gray-700 overflow-y-auto">
          <SimulationLiveCard />
          <EthereumPanel />
          <BlockchainPanel blocks={blockchainBlocks} />
        </div>
      </div>
    </div>
  )
}

export default App


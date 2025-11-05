function BlockchainPanel({ blocks }) {
  return (
    <div className="p-4">
      <h2 className="text-xl font-bold border-b border-gray-700 pb-2 mb-4">
        Blockchain State
      </h2>

      {blocks.length === 0 ? (
        <div className="text-gray-400 text-sm text-center py-8">
          No blocks yet. Run a simulation to create blocks.
        </div>
      ) : (
        <div className="space-y-4">
          {blocks.map((block, idx) => (
            <div
              key={block.block_id}
              className="bg-gray-700 p-4 rounded border border-gray-600"
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono text-gray-400">
                  Block #{idx + 1}
                </span>
                <span className="text-xs text-gray-500">
                  {new Date(block.timestamp * 1000).toLocaleTimeString()}
                </span>
              </div>

              <div className="space-y-2 text-sm">
                <div>
                  <span className="text-gray-400">Node ID: </span>
                  <span className="font-mono text-xs">{block.consensus_result.node_id}</span>
                </div>
                <div>
                  <span className="text-gray-400">Decision: </span>
                  <span className={`font-bold ${
                    block.consensus_result.decision === 1 ? 'text-green-400' : 'text-red-400'
                  }`}>
                    {block.consensus_result.decision}
                  </span>
                </div>
                <div>
                  <span className="text-gray-400">Probability: </span>
                  <span className="font-mono">
                    {block.consensus_result.result.toFixed(4)}
                  </span>
                </div>
                <div>
                  <span className="text-gray-400">Algorithm: </span>
                  <span className="text-xs">{block.consensus_result.algorithm}</span>
                </div>
                <div className="pt-2 border-t border-gray-600">
                  <div className="text-xs text-gray-400 mb-1">Block Hash:</div>
                  <div className="font-mono text-xs break-all text-blue-400">
                    {block.hash}
                  </div>
                </div>
                {block.previous_hash && (
                  <div>
                    <div className="text-xs text-gray-400 mb-1">Prev Hash:</div>
                    <div className="font-mono text-xs break-all text-gray-500">
                      {block.previous_hash}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="mt-4 text-xs text-gray-400 text-center">
        Total Blocks: {blocks.length}
      </div>
    </div>
  )
}

export default BlockchainPanel


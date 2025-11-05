import { useEffect, useState } from 'react'
import { ethers } from 'ethers'

const HARDHAT_RPC = 'http://127.0.0.1:8545'

function EthereumPanel() {
  const [connected, setConnected] = useState(false)
  const [chainId, setChainId] = useState(null)
  const [networkName, setNetworkName] = useState('')
  const [accounts, setAccounts] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    const init = async () => {
      try {
        const provider = new ethers.JsonRpcProvider(HARDHAT_RPC)
        const net = await provider.getNetwork()
        const chainIdNum = Number(net.chainId)
        setChainId(chainIdNum)
        setNetworkName(chainIdNum === 31337 ? 'Hardhat' : (net.name || 'unknown'))

        const accs = await provider.listAccounts()
        console.log('Fetched accounts (raw):', accs)

        const toAddr = (a) => {
          try {
            const raw = typeof a === 'string' ? a : (a && a.address ? a.address : null)
            if (!raw) return null
            return ethers.getAddress(raw)
          } catch (_) {
            return null
          }
        }
        const normalized = accs.map(toAddr).filter(Boolean)
        setAccounts(normalized)
        setConnected(true)
      } catch (e) {
        setError(String(e?.message || e))
        setConnected(false)
      }
    }
    init()
  }, [])

  return (
    <div className="p-4">
      <h2 className="text-xl font-bold border-b border-gray-700 pb-2 mb-4">
        Ethereum (Hardhat) Connection
      </h2>
      <div className="text-sm space-y-2">
        <div>
          <span className="text-gray-400">RPC:</span> {HARDHAT_RPC}
        </div>
        <div>
          <span className="text-gray-400">Connected:</span> {connected ? 'Yes' : 'No'}
        </div>
        <div>
          <span className="text-gray-400">Network:</span> {networkName} (chainId: {chainId ?? '-'})
        </div>
        {error && (
          <div className="text-red-400 text-xs break-all">{error}</div>
        )}
        <div className="pt-2">
          <div className="text-gray-400 mb-1">Known Accounts (Hardhat local):</div>
          {accounts.length === 0 ? (
            <div className="text-xs text-gray-500">No accounts available</div>
          ) : (
            <ol className="text-xs space-y-1">
              {accounts.slice(0, 10).map((acc, idx) => (
                <li key={acc} className="font-mono">
                  {idx}. {acc}
                </li>
              ))}
            </ol>
          )}
        </div>
      </div>
    </div>
  )
}

export default EthereumPanel



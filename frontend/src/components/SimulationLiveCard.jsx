import { useEffect, useRef, useState } from 'react'

const WS_URL = 'ws://127.0.0.1:8000/ws/simulations'

function SimulationLiveCard() {
  const [latest, setLatest] = useState(null)
  const [connected, setConnected] = useState(false)
  const startedRef = useRef(false)

  useEffect(() => {
    if (startedRef.current) return
    startedRef.current = true

    let socket
    let reconnectTimer

    const connect = () => {
      socket = new WebSocket(WS_URL)
      socket.onopen = () => setConnected(true)
      socket.onclose = () => {
        setConnected(false)
        reconnectTimer = setTimeout(connect, 1500)
      }
      socket.onerror = () => {
        socket.close()
      }
      socket.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data)
          console.log('WS message received:', msg)
          const isSimulation = msg?.type === 'simulation_result' || (msg?.simulation_id && msg?.final_decision !== undefined)
          if (isSimulation) {
            setLatest({
              simulation_id: String(msg.simulation_id),
              final_decision: Number(msg.final_decision),
              blockchain_hash: msg.blockchain_hash ? String(msg.blockchain_hash) : null,
              tx_hash: msg.tx_hash ? String(msg.tx_hash) : null,
            })
          }
        } catch (_) {
          // ignore
        }
      }
    }

    connect()
    return () => {
      if (reconnectTimer) clearTimeout(reconnectTimer)
      if (socket && socket.readyState === WebSocket.OPEN) socket.close()
    }
  }, [])

  return (
    <div className="p-4">
      <h2 className="text-xl font-bold border-b border-gray-700 pb-2 mb-4">
        Live Simulation Updates
      </h2>
      <div className="text-xs text-gray-400 mb-2">
        WebSocket: {connected ? 'connected' : 'disconnected'}
      </div>
      {!latest ? (
        <div className="text-gray-400 text-sm">Waiting for simulation events…</div>
      ) : (
        <div className="bg-gray-700 p-4 rounded border border-gray-600">
          <div className="text-sm space-y-2">
            <div>
              <span className="text-gray-400">Simulation ID: </span>
              <span className="font-mono text-xs">{latest.simulation_id}</span>
            </div>
            <div>
              <span className="text-gray-400">Final Decision: </span>
              <span className={`font-bold ${latest.final_decision === 1 ? 'text-green-400' : 'text-red-400'}`}>
                {latest.final_decision}
              </span>
            </div>
            <div>
              <span className="text-gray-400">Blockchain Hash: </span>
              <div className="font-mono text-xs break-all text-blue-400">
                {latest.blockchain_hash || '-'}
              </div>
            </div>
            {latest.tx_hash && (
              <div>
                <span className="text-gray-400">Tx Hash: </span>
                <div className="font-mono text-xs break-all text-blue-400">
                  {latest.tx_hash}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default SimulationLiveCard



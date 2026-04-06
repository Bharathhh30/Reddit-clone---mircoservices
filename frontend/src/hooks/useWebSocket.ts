import { useEffect, useRef, useCallback } from "react"

type WSMessage = {
  type: string
  [key: string]: unknown
}

type UseWebSocketOptions = {
  /** URL path, e.g. "/ws/feed" */
  path: string
  /** Called on each parsed JSON message */
  onMessage: (msg: WSMessage) => void
  /** Whether to connect (default true) */
  enabled?: boolean
}

const WS_BASE = (() => {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL
  if (typeof window !== "undefined") {
    const { protocol, host } = window.location
    return `${protocol === "https:" ? "wss:" : "ws:"}//${host}`
  }
  return "ws://localhost:5173"
})()

export function useWebSocket({ path, onMessage, enabled = true }: UseWebSocketOptions) {
  const wsRef = useRef<WebSocket | null>(null)
  const onMessageRef = useRef(onMessage)
  onMessageRef.current = onMessage

  const reconnectTimer = useRef<ReturnType<typeof setTimeout>>()
  const mountedRef = useRef(true)

  const connect = useCallback(() => {
    if (!mountedRef.current) return

    // Close any existing connection
    if (wsRef.current) {
      wsRef.current.onclose = null
      wsRef.current.close()
      wsRef.current = null
    }

    const url = `${WS_BASE}${path}`
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onopen = () => {
      console.debug(`[WS] connected: ${path}`)
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as WSMessage
        onMessageRef.current(data)
      } catch {
        // ignore non-JSON messages
      }
    }

    ws.onclose = () => {
      if (mountedRef.current) {
        reconnectTimer.current = setTimeout(connect, 3000)
      }
    }

    ws.onerror = () => {
      ws.close()
    }
  }, [path])

  useEffect(() => {
    mountedRef.current = true

    if (enabled) {
      connect()
    }

    return () => {
      mountedRef.current = false
      clearTimeout(reconnectTimer.current)
      if (wsRef.current) {
        wsRef.current.onclose = null
        wsRef.current.close()
        wsRef.current = null
      }
    }
  }, [connect, enabled])
}

import { useEffect, useRef } from "react"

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
  /** Called when server rejects the token (close code 1008). Use to refresh and update path. */
  onAuthError?: () => void
}

const WS_BASE = (() => {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL
  if (typeof window !== "undefined") {
    const { protocol, host } = window.location
    return `${protocol === "https:" ? "wss:" : "ws:"}//${host}`
  }
  return "ws://localhost:5173"
})()

export function useWebSocket({ path, onMessage, enabled = true, onAuthError }: UseWebSocketOptions) {
  const onMessageRef = useRef(onMessage)
  onMessageRef.current = onMessage
  const onAuthErrorRef = useRef(onAuthError)
  onAuthErrorRef.current = onAuthError

  // Keep latest path in a ref so reconnect() reads the freshest value
  // (e.g. after an HTTP token refresh writes a new JWT to localStorage)
  const pathRef = useRef(path)
  pathRef.current = path

  useEffect(() => {
    if (!enabled || !path) return

    let cancelled = false
    let ws: WebSocket | null = null
    let reconnectTimer: ReturnType<typeof setTimeout> | undefined

    function connect() {
      if (cancelled) return

      // Use pathRef so reconnects pick up a refreshed token
      const currentPath = pathRef.current
      const url = `${WS_BASE}${currentPath}`
      console.log(`[WS] connecting to: ${url}`)
      ws = new WebSocket(url)

      ws.onopen = () => {
        if (cancelled) {
          console.log(`[WS] cancelled after open, closing: ${currentPath}`)
          ws?.close()
          return
        }
        console.log(`[WS] ✅ connected: ${currentPath} (readyState=${ws?.readyState})`)
      }

      ws.onmessage = (event) => {
        if (cancelled) return
        try {
          const data = JSON.parse(event.data) as WSMessage
          console.log(`[WS] 📩 message on ${currentPath}:`, data.type, data)
          onMessageRef.current(data)
        } catch {
          // ignore non-JSON messages
        }
      }

      ws.onclose = (e) => {
        console.log(`[WS] ❌ closed: ${currentPath} (code=${e.code}, reason=${e.reason}, clean=${e.wasClean}, cancelled=${cancelled})`)
        if (cancelled) return
        // 1008 = policy violation (invalid/expired token) — try auth refresh
        if (e.code === 1008) {
          console.log(`[WS] 🚫 server rejected token, calling onAuthError: ${currentPath}`)
          onAuthErrorRef.current?.()
          return
        }
        reconnectTimer = setTimeout(connect, 3000)
      }

      ws.onerror = (e) => {
        console.log(`[WS] ⚠️ error on ${currentPath}:`, e)
      }
    }

    connect()

    return () => {
      cancelled = true
      clearTimeout(reconnectTimer)
      if (ws) {
        ws.onopen = null
        ws.onmessage = null
        ws.onclose = null
        ws.onerror = null
        if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
          ws.close()
        }
        ws = null
      }
    }
  }, [path, enabled])
}

import { Link, useNavigate } from "react-router-dom"
import { LogOut, User, Bell, Plus, Search, BarChart3, Settings, X, MessageSquare } from "lucide-react"
import { useAuthStore } from "@/store/authStore"
import { useNotificationStore } from "@/store/notificationStore"
import { useUIStore } from "@/store/uiStore"
import { ThemeToggle } from "@/components/shared/ThemeToggle"
import { Button } from "@/components/ui/button"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { useState, useCallback } from "react"
import { useWebSocket } from "@/hooks/useWebSocket"
import axios from "axios"

export function Navbar() {
  const { user, isAuthenticated, logout } = useAuthStore()
  const unreadCount = useNotificationStore((s) => s.unreadCount)
  const { toastMessage, toastPostId, clearToast } = useUIStore()
  const navigate = useNavigate()
  const [searchQuery, setSearchQuery] = useState("")

  // Reactive WS token — updates when refreshed
  const [wsToken, setWsToken] = useState(() => localStorage.getItem("access_token"))

  // When server rejects expired token: refresh via HTTP, then update state to trigger reconnect
  const handleAuthError = useCallback(async () => {
    try {
      const refreshToken = localStorage.getItem("refresh_token")
      if (!refreshToken) return
      const { data } = await axios.post(
        `${import.meta.env.VITE_API_URL}/auth/refresh`,
        { refresh_token: refreshToken },
      )
      localStorage.setItem("access_token", data.access_token)
      localStorage.setItem("refresh_token", data.refresh_token)
      setWsToken(data.access_token) // triggers re-render → useWebSocket reconnects
      console.log("[WS] 🔄 token refreshed, reconnecting notifications WS")
    } catch {
      console.log("[WS] 🚫 token refresh failed, giving up")
    }
  }, [])
  const handleNotifWs = useCallback(
    (msg: { type: string; notification_type?: string; author_username?: string; post_id?: string; community_name?: string }) => {
      if (msg.type === "notification") {
        useNotificationStore.setState((s) => ({ unreadCount: s.unreadCount + 1 }))

        const viewingPostId = useUIStore.getState().viewingPostId
        if (msg.post_id && msg.post_id === viewingPostId) {
          return // user is already watching this post live
        }

        const author = msg.author_username ?? "Someone"
        if (msg.notification_type === "COMMENT_ON_POST") {
          useUIStore.getState().showToast(`u/${author} commented on your post`, msg.post_id)
        } else if (msg.notification_type === "REPLY_TO_COMMENT") {
          useUIStore.getState().showToast(`u/${author} replied to your comment`, msg.post_id)
        } else if (msg.notification_type === "UPVOTE_ON_POST") {
          useUIStore.getState().showToast(`u/${author} upvoted your post`, msg.post_id)
        } else if (msg.notification_type === "UPVOTE_ON_COMMENT") {
          useUIStore.getState().showToast(`u/${author} upvoted your comment`, msg.post_id)
        } else if (msg.notification_type === "JOIN_REQUEST_RECEIVED") {
          const community = msg.community_name ?? "a community"
          useUIStore.getState().showToast(`u/${author} requested to join r/${community}`)
        } else if (msg.notification_type === "JOIN_REQUEST_APPROVED") {
          const community = msg.community_name ?? "a community"
          useUIStore.getState().showToast(`r/${community} — your join request was approved!`)
        } else if (msg.notification_type === "MENTION_IN_COMMENT") {
          useUIStore.getState().showToast(`u/${author} mentioned you in a comment`, msg.post_id)
        }
      }
    },
    [],
  )
  useWebSocket({
    path: `/ws/notifications?token=${wsToken ?? ""}`,
    onMessage: handleNotifWs,
    enabled: isAuthenticated && !!wsToken,
    onAuthError: handleAuthError,
  })

  function handleSearch(e: React.FormEvent) {
    e.preventDefault()
    if (searchQuery.trim().length >= 2) {
      navigate(`/search?q=${encodeURIComponent(searchQuery.trim())}`)
    }
  }

  function handleLogout() {
    logout()
    navigate("/login")
  }

  return (
    <>
    <header className="sticky top-0 z-50 border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="mx-auto flex h-12 max-w-5xl items-center gap-4 px-4">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2 font-semibold text-foreground">
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-upvote text-white text-xs font-semibold">
            R
          </div>
          <span className="hidden sm:inline">Reddit</span>
        </Link>

        {/* Search */}
        <form onSubmit={handleSearch} className="flex-1 max-w-md">
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="h-8 pl-8 text-sm bg-secondary border-none"
            />
          </div>
        </form>

        {/* Right side */}
        <div className="flex items-center gap-1">
          <ThemeToggle />

          {isAuthenticated ? (
            <>
              {/* Create post */}
              <Button
                variant="ghost"
                size="icon"
                className="h-8 w-8 text-muted-foreground hover:text-foreground"
                onClick={() => navigate("/submit")}
              >
                <Plus className="h-4 w-4" />
              </Button>

              {/* Notifications */}
              <Button
                variant="ghost"
                size="icon"
                className="relative h-8 w-8 text-muted-foreground hover:text-foreground"
                onClick={() => navigate("/notifications")}
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-upvote text-[10px] font-semibold text-white">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </Button>

              {/* User menu */}
              <DropdownMenu>
                <DropdownMenuTrigger>
                  <Button variant="ghost" className="h-8 gap-2 px-2 text-muted-foreground hover:text-foreground">
                    <Avatar className="h-5 w-5">
                      {user?.avatar_url && <AvatarImage src={user.avatar_url} alt={user.username ?? ""} />}
                      <AvatarFallback className="text-[10px] bg-secondary">
                        {user?.username?.[0]?.toUpperCase() ?? "U"}
                      </AvatarFallback>
                    </Avatar>
                    <span className="hidden text-sm sm:inline">{user?.username}</span>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-48">
                  <DropdownMenuItem onClick={() => navigate(`/u/${user?.username}`)}>
                    <User className="mr-2 h-4 w-4" />
                    Profile
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={() => navigate("/dashboard")}>
                    <BarChart3 className="mr-2 h-4 w-4" />
                    Dashboard
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={() => navigate("/settings")}>
                    <Settings className="mr-2 h-4 w-4" />
                    Settings
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={handleLogout}>
                    <LogOut className="mr-2 h-4 w-4" />
                    Sign out
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm" className="h-8 text-sm" onClick={() => navigate("/login")}>
                Sign in
              </Button>
              <Button size="sm" className="h-8 text-sm" onClick={() => navigate("/register")}>
                Sign up
              </Button>
            </div>
          )}
        </div>
      </div>
    </header>

      {/* Toast notification */}
      {toastMessage && (
        <div className="fixed bottom-4 right-4 z-[100] animate-in slide-in-from-bottom-4 fade-in duration-300">
          <div
            className="flex items-center gap-3 rounded-lg border border-border bg-card px-4 py-3 shadow-lg cursor-pointer"
            onClick={() => {
              if (toastPostId) {
                navigate(`/post/${toastPostId}`)
              }
              clearToast()
            }}
          >
            <MessageSquare className="h-4 w-4 shrink-0 text-upvote" />
            <span className="text-sm text-foreground">{toastMessage}</span>
            <button
              className="ml-2 shrink-0 text-muted-foreground hover:text-foreground"
              onClick={(e) => {
                e.stopPropagation()
                clearToast()
              }}
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}
    </>
  )
}

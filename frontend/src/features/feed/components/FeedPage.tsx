import { useEffect, useMemo, useRef, useCallback } from "react"
import { useFeedStore, type FeedSort } from "@/store/feedStore"
import { useCommunityStore } from "@/store/communityStore"
import { useAuthStore } from "@/store/authStore"
import { PostCard } from "./PostCard"
import { Skeleton } from "@/components/ui/skeleton"
import { Flame, Clock, TrendingUp, Loader2, RefreshCw } from "lucide-react"
import { useWebSocket } from "@/hooks/useWebSocket"

const SORT_OPTIONS: { value: FeedSort; label: string; icon: React.ReactNode }[] = [
  { value: "hot", label: "Hot", icon: <Flame className="h-4 w-4" /> },
  { value: "new", label: "New", icon: <Clock className="h-4 w-4" /> },
  { value: "top", label: "Top", icon: <TrendingUp className="h-4 w-4" /> },
]

export function FeedPage() {
  const { posts, isLoading, isLoadingMore, hasMore, sort, newPostsAvailable, setSort, fetchFeed, loadMore, setNewPostsAvailable } =
    useFeedStore()
  const communities = useCommunityStore((s) => s.communities)
  const user = useAuthStore((s) => s.user)

  const slugMap = useMemo(() => {
    const map: Record<string, string> = {}
    for (const c of communities) map[c.id] = c.slug
    return map
  }, [communities])

  useEffect(() => {
    fetchFeed()
  }, [fetchFeed])

  // WebSocket: new_post → show banner
  const handleWsMessage = useCallback(
    (msg: { type: string }) => {
      if (msg.type === "new_post") {
        setNewPostsAvailable(true)
      }
    },
    [setNewPostsAvailable],
  )
  useWebSocket({ path: "/ws/feed", onMessage: handleWsMessage })

  function handleRefresh() {
    setNewPostsAvailable(false)
    fetchFeed()
  }

  // Infinite scroll via IntersectionObserver
  const sentinelRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = sentinelRef.current
    if (!el) return
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          loadMore()
        }
      },
      { threshold: 0.1 },
    )
    observer.observe(el)
    return () => observer.disconnect()
  }, [loadMore])

  return (
    <div className="space-y-3">
      {/* Header with sort tabs */}
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-foreground">
          {user ? "Your Feed" : "Popular Posts"}
        </h1>
      </div>

      {/* Sort tabs */}
      <div className="flex gap-1 rounded-lg border border-border bg-card p-1">
        {SORT_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            onClick={() => setSort(opt.value)}
            className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
              sort === opt.value
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-muted hover:text-foreground"
            }`}
          >
            {opt.icon}
            {opt.label}
          </button>
        ))}
      </div>

      {/* New posts banner */}
      {newPostsAvailable && (
        <button
          onClick={handleRefresh}
          className="flex w-full items-center justify-center gap-2 rounded-md border border-primary/30 bg-primary/5 px-3 py-2 text-sm font-medium text-primary hover:bg-primary/10 transition-colors"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          New posts available — click to refresh
        </button>
      )}

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="rounded-md border border-border bg-card p-4">
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="mt-2 h-3 w-1/2" />
              <Skeleton className="mt-2 h-3 w-full" />
            </div>
          ))}
        </div>
      ) : posts.length === 0 ? (
        <div className="rounded-md border border-border bg-card p-8 text-center">
          <p className="text-sm text-muted-foreground">
            {user
              ? "No posts from your communities yet. Join some communities to see posts here!"
              : "No posts yet. Be the first to create one!"}
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          {posts.map((post) => (
            <PostCard key={post.id} post={post} communityName={slugMap[post.community_id]} />
          ))}

          {/* Infinite scroll sentinel */}
          {hasMore && (
            <div ref={sentinelRef} className="flex justify-center py-4">
              {isLoadingMore && (
                <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
              )}
            </div>
          )}

          {!hasMore && posts.length > 0 && (
            <p className="py-4 text-center text-sm text-muted-foreground">
              You've reached the end
            </p>
          )}
        </div>
      )}
    </div>
  )
}

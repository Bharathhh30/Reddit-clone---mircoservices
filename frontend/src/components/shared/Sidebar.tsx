import { useEffect } from "react"
import { Link } from "react-router-dom"
import { useCommunityStore } from "@/store/communityStore"
import { useAuthStore } from "@/store/authStore"
import { Skeleton } from "@/components/ui/skeleton"

export function Sidebar() {
  const { communities, isListLoading, fetchCommunities } = useCommunityStore()
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)

  useEffect(() => {
    fetchCommunities()
  }, [fetchCommunities])

  return (
    <aside className="w-[280px] shrink-0 space-y-4">
      {/* About */}
      <div className="rounded-md border border-border bg-card p-4">
        <h2 className="text-sm font-semibold text-foreground">Home</h2>
        <p className="mt-1 text-xs text-muted-foreground leading-relaxed">
          Your personal Reddit homepage. Come here to check in with your favorite communities.
        </p>
        {isAuthenticated && (
          <div className="mt-3 space-y-2">
            <Link
              to="/submit"
              className="flex h-8 w-full items-center justify-center rounded-md bg-foreground text-background text-sm font-semibold hover:bg-foreground/90 transition-colors"
            >
              Create Post
            </Link>
            <Link
              to="/create-community"
              className="flex h-8 w-full items-center justify-center rounded-md border border-foreground text-foreground text-sm font-semibold hover:bg-secondary transition-colors"
            >
              Create Community
            </Link>
          </div>
        )}
      </div>

      {/* Communities */}
      <div className="rounded-md border border-border bg-card p-4">
        <h2 className="text-sm font-semibold text-foreground">Communities</h2>
        {isListLoading ? (
          <div className="mt-3 space-y-2">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-5 w-full" />
            ))}
          </div>
        ) : (
          <ul className="mt-3 space-y-1">
            {communities.map((c) => (
              <li key={c.id}>
                <Link
                  to={`/r/${c.slug}`}
                  className="flex items-center justify-between rounded px-2 py-1.5 text-sm text-muted-foreground hover:bg-secondary hover:text-foreground transition-colors"
                >
                  <span className="truncate">r/{c.slug}</span>
                  <span className="font-mono text-xs">{c.member_count}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </aside>
  )
}

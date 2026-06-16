import { useEffect, useState } from "react"
import { useSearchParams, Link } from "react-router-dom"
import { Search, MessageSquare, FileText } from "lucide-react"
import api from "@/lib/axios"
import { useAuthStore } from "@/store/authStore"
import type { SearchResponse } from "@/types"
import { Skeleton } from "@/components/ui/skeleton"

const TABS = [
  { key: "all", label: "All" },
  { key: "posts", label: "Posts" },
  { key: "communities", label: "Communities" },
  { key: "comments", label: "Comments" },
  { key: "people", label: "People" },
] as const

type TabKey = (typeof TABS)[number]["key"]

function timeAgo(dateStr: string): string {
  const seconds = Math.floor((Date.now() - new Date(dateStr).getTime()) / 1000)
  if (seconds < 60) return "just now"
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 30) return `${days}d ago`
  return new Date(dateStr).toLocaleDateString()
}

export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const query = searchParams.get("q") ?? ""
  const activeTab = (searchParams.get("type") ?? "all") as TabKey
  const currentUser = useAuthStore((s) => s.user)

  const [results, setResults] = useState<SearchResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  function setTab(tab: TabKey) {
    setSearchParams({ q: query, type: tab })
  }

  useEffect(() => {
    if (query.trim().length < 2) {
      setResults(null)
      return
    }
    setIsLoading(true)
    const timer = setTimeout(() => {
      api
        .get("/search/", { params: { q: query, type: activeTab } })
        .then(({ data }) => setResults(data))
        .catch(() => setResults(null))
        .finally(() => setIsLoading(false))
    }, 300)
    return () => clearTimeout(timer)
  }, [query, activeTab])

  const totalResults =
    results
      ? results.posts.length +
        results.communities.length +
        results.comments.length +
        results.people.length
      : 0

  return (
    <div className="space-y-4">
      {/* Header */}
      <div>
        <h1 className="text-lg font-semibold text-foreground">
          Search results for "{query}"
        </h1>
        {results && !isLoading && (
          <p className="text-xs text-muted-foreground mt-1">
            {totalResults} result{totalResults !== 1 ? "s" : ""} found
          </p>
        )}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-border">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setTab(tab.key)}
            className={`px-3 py-2 text-sm font-medium transition-colors border-b-2 -mb-px ${
              activeTab === tab.key
                ? "border-foreground text-foreground"
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Results */}
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full rounded-md" />
          ))}
        </div>
      ) : query.trim().length < 2 ? (
        <div className="py-12 text-center">
          <Search className="mx-auto h-10 w-10 text-muted-foreground/40" />
          <p className="mt-3 text-sm text-muted-foreground">
            Enter at least 2 characters to search
          </p>
        </div>
      ) : totalResults === 0 ? (
        <p className="py-12 text-center text-sm text-muted-foreground">
          No results found for "{query}"
        </p>
      ) : (
        <div className="space-y-2">
          {/* Posts */}
          {results!.posts.map((p) => (
            <Link
              key={p.post_id}
              to={`/post/${p.post_id}`}
              className="flex gap-3 rounded-md border border-border bg-card p-3 hover:border-muted-foreground/30 transition-colors"
            >
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded bg-secondary text-muted-foreground">
                <FileText className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-foreground truncate">
                  {p.title}
                </p>
                {p.body && (
                  <p className="text-xs text-muted-foreground line-clamp-1 mt-0.5">
                    {p.body}
                  </p>
                )}
                <p className="text-[10px] text-muted-foreground mt-1">
                  {timeAgo(p.created_at)}
                </p>
              </div>
            </Link>
          ))}

          {/* Communities */}
          {results!.communities.map((c) => (
            <Link
              key={c.community_id}
              to={`/r/${c.slug}`}
              className="flex gap-3 rounded-md border border-border bg-card p-3 hover:border-muted-foreground/30 transition-colors"
            >
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-bold">
                {c.name[0].toUpperCase()}
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-foreground">
                  r/{c.slug}
                </p>
                {c.description && (
                  <p className="text-xs text-muted-foreground line-clamp-1 mt-0.5">
                    {c.description}
                  </p>
                )}
                <p className="text-[10px] text-muted-foreground mt-1">
                  {c.community_type} · Created {timeAgo(c.created_at)}
                </p>
              </div>
            </Link>
          ))}

          {/* Comments */}
          {results!.comments.map((c) => (
            <Link
              key={c.comment_id}
              to={`/post/${c.post_id}`}
              className="flex gap-3 rounded-md border border-border bg-card p-3 hover:border-muted-foreground/30 transition-colors"
            >
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded bg-secondary text-muted-foreground">
                <MessageSquare className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs text-muted-foreground">
                  Comment on <span className="font-medium text-foreground">{c.post_title}</span>
                </p>
                <p className="text-sm text-foreground line-clamp-2 mt-0.5">
                  {c.body}
                </p>
                <p className="text-[10px] text-muted-foreground mt-1">
                  {timeAgo(c.created_at)}
                </p>
              </div>
            </Link>
          ))}

          {/* People */}
          {results!.people.map((u) => {
            const isOwnResult = currentUser && u.user_id === currentUser.id
            const avatarSrc = isOwnResult ? currentUser.avatar_url : u.avatar_url
            return (
            <Link
              key={u.user_id}
              to={`/u/${u.username}`}
              className="flex gap-3 rounded-md border border-border bg-card p-3 hover:border-muted-foreground/30 transition-colors"
            >
              {avatarSrc ? (
                <img
                  src={avatarSrc}
                  alt={u.username}
                  className="h-9 w-9 rounded-full object-cover"
                />
              ) : (
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-bold">
                  {u.username[0].toUpperCase()}
                </div>
              )}
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-foreground">
                  u/{u.username}
                </p>
                {u.about && (
                  <p className="text-xs text-muted-foreground line-clamp-1 mt-0.5">
                    {u.about}
                  </p>
                )}
                <p className="text-[10px] text-muted-foreground mt-1">
                  {u.karma} karma · Joined {timeAgo(u.created_at)}
                </p>
              </div>
            </Link>
            )
          })}
        </div>
      )}
    </div>
  )
}

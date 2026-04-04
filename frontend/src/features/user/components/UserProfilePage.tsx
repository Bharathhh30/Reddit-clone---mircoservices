import { useEffect, useState, useMemo } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Calendar, Settings } from "lucide-react"
import api from "@/lib/axios"
import { useAuthStore } from "@/store/authStore"
import { useCommunityStore } from "@/store/communityStore"
import type { User, Post } from "@/types"
import { PostCard } from "@/features/feed/components/PostCard"
import { Skeleton } from "@/components/ui/skeleton"
import { Button } from "@/components/ui/button"

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  })
}

export function UserProfilePage() {
  const { username } = useParams<{ username: string }>()
  const navigate = useNavigate()
  const currentUser = useAuthStore((s) => s.user)
  const [user, setUser] = useState<User | null>(null)
  const [posts, setPosts] = useState<Post[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const communities = useCommunityStore((s) => s.communities)

  const slugMap = useMemo(() => {
    const map: Record<string, string> = {}
    for (const c of communities) map[c.id] = c.slug
    return map
  }, [communities])

  useEffect(() => {
    if (!username) return
    setIsLoading(true)
    setUser(null)
    setPosts([])

    api
      .get(`/users/${username}`)
      .then(({ data }) => {
        setUser(data)
        return api.get(`/posts/user/${data.id}`)
      })
      .then(({ data }) => setPosts(data))
      .catch(() => {})
      .finally(() => setIsLoading(false))
  }, [username])

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="rounded-md border border-border bg-card p-6">
          <Skeleton className="h-16 w-16 rounded-full" />
          <Skeleton className="mt-3 h-5 w-40" />
          <Skeleton className="mt-2 h-4 w-24" />
        </div>
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full rounded-md" />
          ))}
        </div>
      </div>
    )
  }

  if (!user) {
    return <p className="text-muted-foreground">User not found.</p>
  }

  return (
    <div className="space-y-4">
      {/* Profile card */}
      <div className="rounded-md border border-border bg-card p-6">
        <div className="flex items-start gap-4">
          {/* Avatar — use live avatar from authStore for own profile */}
          {(() => {
            const isOwnProfile = currentUser?.username === user.username
            const avatarSrc = isOwnProfile ? currentUser?.avatar_url : user.avatar_url
            return avatarSrc ? (
              <img
                src={avatarSrc}
                alt={user.username}
                className="h-16 w-16 rounded-full object-cover"
              />
            ) : (
              <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary text-primary-foreground text-2xl font-bold select-none">
                {user.username[0].toUpperCase()}
              </div>
            )
          })()}

          <div className="flex-1">
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-foreground">
                u/{user.username}
              </h1>
              {currentUser?.username === user.username && (
                <Button
                  variant="outline"
                  size="sm"
                  className="h-7 text-xs"
                  onClick={() => navigate("/settings")}
                >
                  <Settings className="mr-1 h-3 w-3" />
                  Edit Profile
                </Button>
              )}
            </div>
            {user.name && (
              <p className="text-sm text-muted-foreground">{user.name}</p>
            )}

            <div className="mt-2 flex items-center gap-4 text-xs text-muted-foreground">
              <div>
                <span className="font-mono font-semibold text-foreground">
                  {user.karma}
                </span>{" "}
                karma
              </div>
              <div className="flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5" />
                <span>Joined {formatDate(user.created_at)}</span>
              </div>
            </div>
          </div>
        </div>

        {user.about && (
          <p className="mt-4 text-sm text-muted-foreground leading-relaxed whitespace-pre-line border-t border-border pt-3">
            {user.about}
          </p>
        )}
      </div>

      {/* Posts */}
      <h2 className="text-sm font-semibold text-muted-foreground">Posts</h2>
      {posts.length === 0 ? (
        <p className="py-6 text-center text-sm text-muted-foreground">
          No posts yet.
        </p>
      ) : (
        <div className="space-y-2">
          {posts.map((post) => (
            <PostCard
              key={post.id}
              post={post}
              communityName={slugMap[post.community_id]}
            />
          ))}
        </div>
      )}
    </div>
  )
}

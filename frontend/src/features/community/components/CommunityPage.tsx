import { useEffect, useState } from "react"
import { useParams, Link } from "react-router-dom"
import { useCommunityStore } from "@/store/communityStore"
import { useFeedStore, type FeedSort } from "@/store/feedStore"
import { useAuthStore } from "@/store/authStore"
import { PostCard } from "@/features/feed/components/PostCard"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Users, Calendar, Shield, AlertTriangle, Flame, Clock, TrendingUp } from "lucide-react"
import { CommunitySettings } from "./CommunitySettings"

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  })
}

export function CommunityPage() {
  const { slug } = useParams<{ slug: string }>()
  const { current: community, isCurrentLoading: communityLoading, isMember, isPending, isBanned, isRemoved, myRole, members, fetchBySlug, checkMembership, fetchMembers } = useCommunityStore()
  const { posts, isLoading: postsLoading, fetchCommunityPosts } = useFeedStore()
  const { user, isAuthenticated } = useAuthStore()
  const joinCommunity = useCommunityStore((s) => s.joinCommunity)
  const leaveCommunity = useCommunityStore((s) => s.leaveCommunity)
  const [membersOpen, setMembersOpen] = useState(false)
  const [removedAlertOpen, setRemovedAlertOpen] = useState(false)
  const [communitySort, setCommunitySort] = useState<FeedSort>("hot")

  const SORT_OPTIONS: { value: FeedSort; label: string; icon: React.ReactNode }[] = [
    { value: "hot", label: "Hot", icon: <Flame className="h-4 w-4" /> },
    { value: "new", label: "New", icon: <Clock className="h-4 w-4" /> },
    { value: "top", label: "Top", icon: <TrendingUp className="h-4 w-4" /> },
  ]

  useEffect(() => {
    if (slug) fetchBySlug(slug)
  }, [slug, fetchBySlug])

  useEffect(() => {
    if (community?.id) fetchCommunityPosts(community.id, communitySort)
  }, [community?.id, communitySort, fetchCommunityPosts])

  useEffect(() => {
    if (community?.id && user?.id) checkMembership(community.id, user.id)
  }, [community?.id, user?.id, checkMembership])

  async function handleJoin() {
    if (!community) return
    if (isRemoved) {
      setRemovedAlertOpen(true)
      return
    }
    await joinCommunity(community.id)
  }

  async function handleLeave() {
    if (!community) return
    await leaveCommunity(community.id)
  }

  function handleMembersClick() {
    if (!isMember || !community) return
    fetchMembers(community.id)
    setMembersOpen(true)
  }

  if (communityLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-32 w-full rounded-md" />
        <Skeleton className="h-10 w-48" />
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full rounded-md" />
          ))}
        </div>
      </div>
    )
  }

  if (!community) {
    return <p className="text-muted-foreground">Community not found.</p>
  }

  const isCreator = user?.id === community.creator_id

  return (
    <div className="space-y-4">
      {/* Community header */}
      <div className="rounded-md border border-border bg-card p-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold text-foreground">r/{community.slug}</h1>
            <p className="text-sm text-muted-foreground">{community.title}</p>
          </div>
          {isAuthenticated && !isCreator && (
            isMember ? (
              <Button
                variant="outline"
                size="sm"
                onClick={() => void handleLeave()}
                className="shrink-0"
              >
                Leave
              </Button>
            ) : isPending ? (
              <Button
                variant="outline"
                size="sm"
                disabled
                className="shrink-0"
              >
                Pending
              </Button>
            ) : (
              <Button
                size="sm"
                onClick={() => void handleJoin()}
                className="shrink-0"
              >
                {community.community_type === "private" ? "Request to Join" : "Join"}
              </Button>
            )
          )}
        </div>

        {community.description && (
          <p className="mt-3 text-sm text-muted-foreground leading-relaxed">
            {community.description}
          </p>
        )}

        <div className="mt-4 flex items-center gap-6 text-xs text-muted-foreground">
          <button
            onClick={handleMembersClick}
            disabled={!isMember}
            className={`flex items-center gap-1.5 ${isMember ? "cursor-pointer hover:text-foreground transition-colors" : "cursor-default opacity-60"}`}
            title={isMember ? "View members" : "Join to see members"}
          >
            <Users className="h-3.5 w-3.5" />
            <span className="font-mono font-semibold text-foreground">{community.member_count}</span>
            <span>members</span>
          </button>
          <Dialog open={membersOpen} onOpenChange={setMembersOpen}>
            <DialogContent className="max-h-[70vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>Members of r/{community.slug}</DialogTitle>
              </DialogHeader>
              <div className="space-y-2 mt-2">
                {members.length === 0 ? (
                  <p className="text-sm text-muted-foreground py-4 text-center">Loading...</p>
                ) : (
                  members.map((m) => (
                    <div key={m.id} className="flex items-center justify-between rounded-md border border-border px-3 py-2">
                      <div className="flex items-center gap-2">
                        {m.avatar_url ? (
                          <img
                            src={m.avatar_url}
                            alt={m.username ?? ""}
                            className="h-7 w-7 rounded-full object-cover"
                          />
                        ) : (
                          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-secondary text-xs font-semibold text-foreground">
                            {m.username?.[0]?.toUpperCase() ?? "?"}
                          </div>
                        )}
                        <div>
                          <p className="text-sm font-medium text-foreground">
                            {m.username ?? "Unknown"}
                          </p>
                          <p className="text-[10px] text-muted-foreground">
                            Joined {new Date(m.joined_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
                          </p>
                        </div>
                      </div>
                      <span className={`text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded ${
                        m.role === "creator"
                          ? "bg-upvote/10 text-upvote"
                          : m.role === "moderator"
                            ? "bg-blue-500/10 text-blue-500"
                            : "bg-secondary text-muted-foreground"
                      }`}>
                        {m.role}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </DialogContent>
          </Dialog>
          <div className="flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5" />
            <span>Created {formatDate(community.created_at)}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <Shield className="h-3.5 w-3.5" />
            <span className="capitalize">{community.community_type}</span>
          </div>
        </div>

        {community.rules && (
          <div className="mt-4 rounded border border-border p-3">
            <h3 className="text-xs font-semibold text-foreground">Rules</h3>
            <p className="mt-1 text-xs text-muted-foreground whitespace-pre-line">
              {community.rules}
            </p>
          </div>
        )}
      </div>

      {/* Community Settings — visible to creator/moderator */}
      {(myRole === "creator" || myRole === "moderator") && (
        <CommunitySettings
          communityId={community.id}
          communitySlug={community.slug}
          userRole={myRole}
          isPrivate={community.community_type === "private"}
          description={community.description}
          rules={community.rules}
          communityType={community.community_type}
        />
      )}

      {/* Create post shortcut */}
      {isAuthenticated && !isBanned && !isRemoved && (
        <Link
          to={`/submit?community=${community.id}`}
          className="flex items-center gap-3 rounded-md border border-border bg-card p-3 hover:border-muted-foreground/30 transition-colors"
        >
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-secondary text-muted-foreground text-sm">
            {user?.username?.[0]?.toUpperCase() ?? "U"}
          </div>
          <span className="flex-1 text-sm text-muted-foreground">Create Post</span>
        </Link>
      )}
      {isAuthenticated && isBanned && (
        <div className="flex items-center gap-3 rounded-md border border-destructive/30 bg-destructive/5 p-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-destructive/10 text-destructive text-sm font-bold">
            !
          </div>
          <span className="flex-1 text-sm text-destructive font-medium">You are banned from this community</span>
        </div>
      )}
      {isAuthenticated && isRemoved && (
        <div className="flex items-center gap-3 rounded-md border border-orange-500/30 bg-orange-500/5 p-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-orange-500/10 text-orange-500 text-sm font-bold">
            !
          </div>
          <span className="flex-1 text-sm text-orange-500 font-medium">You have been removed from this community</span>
        </div>
      )}

      {/* Sort tabs */}
      <div className="flex gap-1 rounded-lg border border-border bg-card p-1">
        {SORT_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            onClick={() => setCommunitySort(opt.value)}
            className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
              communitySort === opt.value
                ? "bg-secondary text-foreground"
                : "text-muted-foreground hover:text-foreground hover:bg-secondary/50"
            }`}
          >
            {opt.icon}
            {opt.label}
          </button>
        ))}
      </div>

      {/* Posts */}
      {postsLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full rounded-md" />
          ))}
        </div>
      ) : posts.length === 0 ? (
        <p className="py-8 text-center text-sm text-muted-foreground">
          No posts yet. Be the first to post!
        </p>
      ) : (
        <div className="space-y-3">
          {posts.map((post) => (
            <PostCard key={post.id} post={post} communityName={community.slug} />
          ))}
        </div>
      )}

      {/* Removed user alert dialog */}
      <Dialog open={removedAlertOpen} onOpenChange={setRemovedAlertOpen}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-orange-500">
              <AlertTriangle className="h-5 w-5" />
              Cannot Join Community
            </DialogTitle>
          </DialogHeader>
          <p className="text-sm text-muted-foreground">
            You have been removed from this community and cannot rejoin.
          </p>
          <div className="flex justify-end">
            <Button variant="outline" size="sm" onClick={() => setRemovedAlertOpen(false)}>
              OK
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  )
}

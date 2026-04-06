import { useEffect, useState } from "react"
import { useAuthStore } from "@/store/authStore"
import { Skeleton } from "@/components/ui/skeleton"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog"
import api from "@/lib/axios"
import type { MeDashboard, AdminDashboard, ModeratorDashboard, Community, CommunityMember } from "@/types"
import { Link } from "react-router-dom"
import {
  BarChart3,
  Users,
  FileText,
  MessageSquare,
  Award,
  TrendingUp,
  Shield,
  ShieldOff,
  ChevronDown,
  Ban,
  Crown,
  UserMinus,
} from "lucide-react"

type Tab = "me" | "admin" | "creator" | "moderator"

function StatCard({
  label,
  value,
  icon: Icon,
  color = "text-foreground",
}: {
  label: string
  value: number | string
  icon: React.ElementType
  color?: string
}) {
  return (
    <div className="flex items-center gap-3 rounded-md border border-border bg-card p-4">
      <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-secondary ${color}`}>
        <Icon className="h-5 w-5" />
      </div>
      <div>
        <p className="text-2xl font-semibold font-mono text-foreground">{value}</p>
        <p className="text-xs text-muted-foreground">{label}</p>
      </div>
    </div>
  )
}

type UserPost = {
  id: string
  title: string
  post_type: string
  vote_score: number
  comment_count: number
  community_id: string
  created_at: string
}

type UserComment = {
  id: string
  content: string
  post_id: string
  vote_score: number
  created_at: string
}

function ClickableStatCard({
  label,
  value,
  icon: Icon,
  color = "text-foreground",
  onClick,
}: {
  label: string
  value: number | string
  icon: React.ElementType
  color?: string
  onClick: () => void
}) {
  return (
    <button
      onClick={onClick}
      className="flex items-center gap-3 rounded-md border border-border bg-card p-4 hover:bg-secondary/50 transition-colors cursor-pointer text-left"
    >
      <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-secondary ${color}`}>
        <Icon className="h-5 w-5" />
      </div>
      <div>
        <p className="text-2xl font-semibold font-mono text-foreground">{value}</p>
        <p className="text-xs text-muted-foreground">{label}</p>
      </div>
    </button>
  )
}

function timeAgo(dateStr: string): string {
  const seconds = Math.floor((Date.now() - new Date(dateStr).getTime()) / 1000)
  if (seconds < 60) return "just now"
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 30) return `${days}d ago`
  return new Date(dateStr).toLocaleDateString("en-US", { month: "short", day: "numeric" })
}

function MeDashboardView({
  memberships,
  communityMap,
}: {
  memberships: CommunityMember[]
  communityMap: Map<string, Community>
}) {
  const { user } = useAuthStore()
  const [data, setData] = useState<MeDashboard | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [communitiesOpen, setCommunitiesOpen] = useState(false)

  const [postsOpen, setPostsOpen] = useState(false)
  const [userPosts, setUserPosts] = useState<UserPost[]>([])
  const [postsLoading, setPostsLoading] = useState(false)

  const [commentsOpen, setCommentsOpen] = useState(false)
  const [userComments, setUserComments] = useState<UserComment[]>([])
  const [commentsLoading, setCommentsLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    api
      .get("/dashboard/me")
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail ?? "Failed to load"))
      .finally(() => setLoading(false))
  }, [])

  function openPosts() {
    if (!user) return
    setPostsLoading(true)
    setPostsOpen(true)
    api
      .get(`/posts/user/${user.id}`, { params: { limit: 50 } })
      .then((res) => setUserPosts(res.data))
      .catch(() => setUserPosts([]))
      .finally(() => setPostsLoading(false))
  }

  function openComments() {
    if (!user) return
    setCommentsLoading(true)
    setCommentsOpen(true)
    api
      .get(`/comments/user/${user.id}`, { params: { limit: 50 } })
      .then((res) => setUserComments(res.data))
      .catch(() => setUserComments([]))
      .finally(() => setCommentsLoading(false))
  }

  if (loading) {
    return (
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-20 w-full rounded-md" />
        ))}
      </div>
    )
  }

  if (error) return <p className="text-sm text-destructive">{error}</p>
  if (!data) return null

  const joinedCommunities = memberships
    .map((m) => ({ membership: m, community: communityMap.get(m.community_id) }))
    .filter((item) => item.community != null)

  return (
    <div className="space-y-4">
      <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">My Stats</h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <StatCard label="Karma" value={data.karma} icon={Award} color="text-upvote" />
        <ClickableStatCard label="Posts" value={data.total_posts} icon={FileText} color="text-indigo-500" onClick={openPosts} />
        <ClickableStatCard label="Comments" value={data.total_comments} icon={MessageSquare} color="text-blue-500" onClick={openComments} />
        <ClickableStatCard label="Communities Joined" value={data.communities_joined} icon={Users} color="text-emerald-500" onClick={() => setCommunitiesOpen(true)} />
      </div>

      {/* ── Posts dialog ── */}
      <Dialog open={postsOpen} onOpenChange={setPostsOpen}>
        <DialogContent className="max-h-[70vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>My Posts</DialogTitle>
          </DialogHeader>
          {postsLoading ? (
            <p className="text-sm text-muted-foreground py-4 text-center">Loading…</p>
          ) : userPosts.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">You haven&apos;t created any posts yet.</p>
          ) : (
            <div className="space-y-2 mt-2">
              {userPosts.map((post) => {
                const community = communityMap.get(post.community_id)
                return (
                  <Link
                    key={post.id}
                    to={`/post/${post.id}`}
                    onClick={() => setPostsOpen(false)}
                    className="block rounded-md border border-border px-3 py-2 hover:bg-secondary/50 transition-colors"
                  >
                    <p className="text-sm font-medium text-foreground truncate">{post.title}</p>
                    <div className="flex items-center gap-2 mt-1">
                      {community && (
                        <span className="text-[10px] text-muted-foreground">r/{community.slug}</span>
                      )}
                      <span className="text-[10px] text-muted-foreground">·</span>
                      <span className="text-[10px] text-muted-foreground">{post.vote_score} pts</span>
                      <span className="text-[10px] text-muted-foreground">·</span>
                      <span className="text-[10px] text-muted-foreground">{post.comment_count} comments</span>
                      <span className="text-[10px] text-muted-foreground">·</span>
                      <span className="text-[10px] text-muted-foreground">{timeAgo(post.created_at)}</span>
                    </div>
                  </Link>
                )
              })}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* ── Comments dialog ── */}
      <Dialog open={commentsOpen} onOpenChange={setCommentsOpen}>
        <DialogContent className="max-h-[70vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>My Comments</DialogTitle>
          </DialogHeader>
          {commentsLoading ? (
            <p className="text-sm text-muted-foreground py-4 text-center">Loading…</p>
          ) : userComments.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">You haven&apos;t made any comments yet.</p>
          ) : (
            <div className="space-y-2 mt-2">
              {userComments.map((comment) => (
                <Link
                  key={comment.id}
                  to={`/post/${comment.post_id}`}
                  onClick={() => setCommentsOpen(false)}
                  className="block rounded-md border border-border px-3 py-2 hover:bg-secondary/50 transition-colors"
                >
                  <p className="text-sm text-foreground line-clamp-2">{comment.content}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-[10px] text-muted-foreground">vote score {comment.vote_score}</span>
                    <span className="text-[10px] text-muted-foreground">·</span>
                    <span className="text-[10px] text-muted-foreground">{timeAgo(comment.created_at)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* ── Communities dialog ── */}
      <Dialog open={communitiesOpen} onOpenChange={setCommunitiesOpen}>
        <DialogContent className="max-h-[70vh] overflow-y-auto sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Communities Joined</DialogTitle>
          </DialogHeader>
          {joinedCommunities.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">You haven&apos;t joined any communities yet.</p>
          ) : (
            <div className="space-y-2 mt-2">
              {joinedCommunities.map(({ membership, community }) => (
                <Link
                  key={membership.id}
                  to={`/r/${community!.slug}`}
                  onClick={() => setCommunitiesOpen(false)}
                  className="flex items-center justify-between rounded-md border border-border px-3 py-2 hover:bg-secondary/50 transition-colors"
                >
                  <div className="flex items-center gap-2">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-semibold text-foreground">
                      {community!.slug[0]?.toUpperCase() ?? "?"}
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">r/{community!.slug}</p>
                      <p className="text-[10px] text-muted-foreground">{community!.member_count} members</p>
                    </div>
                  </div>
                  <span
                    className={`text-[10px] font-semibold uppercase ${
                      membership.role === "creator"
                        ? "text-upvote"
                        : membership.role === "moderator"
                          ? "text-blue-500"
                          : "text-muted-foreground"
                    }`}
                  >
                    {membership.role}
                  </span>
                </Link>
              ))}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

function AdminDashboardView() {
  const [data, setData] = useState<AdminDashboard | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    api
      .get("/dashboard/admin")
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail ?? "Failed to load"))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-20 w-full rounded-md" />
        ))}
      </div>
    )
  }

  if (error) return <p className="text-sm text-destructive">{error}</p>
  if (!data) return null

  return (
    <div className="space-y-4">
      <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">Platform Overview</h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <StatCard label="Total Users" value={data.total_users} icon={Users} color="text-indigo-500" />
        <StatCard label="New This Week" value={data.new_users_this_week} icon={TrendingUp} color="text-emerald-500" />
        <StatCard label="Communities" value={data.total_communities} icon={Shield} color="text-blue-500" />
        <StatCard label="Total Posts" value={data.total_posts} icon={FileText} color="text-upvote" />
        <StatCard label="Total Comments" value={data.total_comments} icon={MessageSquare} color="text-purple-500" />
      </div>
    </div>
  )
}

function CommunityStatsView({
  communities,
  roleLabel,
}: {
  communities: { id: string; slug: string }[]
  roleLabel: string
}) {
  const isCreator = roleLabel === "Creator"
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [data, setData] = useState<ModeratorDashboard | null>(null)
  const [realMemberCount, setRealMemberCount] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [dropdownOpen, setDropdownOpen] = useState(false)

  // Member list state
  const [membersOpen, setMembersOpen] = useState(false)
  const [memberList, setMemberList] = useState<CommunityMember[]>([])
  const [membersLoading, setMembersLoading] = useState(false)

  // Posts list state
  const [postsOpen, setPostsOpen] = useState(false)
  const [postList, setPostList] = useState<UserPost[]>([])
  const [postsListLoading, setPostsListLoading] = useState(false)

  // Comments list state
  const [commentsOpen, setCommentsOpen] = useState(false)
  const [commentList, setCommentList] = useState<UserComment[]>([])
  const [commentsListLoading, setCommentsListLoading] = useState(false)

  // Ban/remove dialogs
  const [banTarget, setBanTarget] = useState<{ userId: string; username: string } | null>(null)
  const [banReason, setBanReason] = useState("")
  const [removeTarget, setRemoveTarget] = useState<{ userId: string; username: string } | null>(null)
  const [removeReason, setRemoveReason] = useState("")

  const selected = communities.find((c) => c.id === selectedId) ?? null

  useEffect(() => {
    if (communities.length > 0 && !selectedId) {
      setSelectedId(communities[0].id)
    }
  }, [communities.length]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!selectedId) return
    const slug = communities.find((c) => c.id === selectedId)?.slug
    setLoading(true)
    setError(null)
    Promise.all([
      api.get(`/dashboard/moderator/${selectedId}`),
      slug ? api.get(`/communities/${slug}`) : Promise.resolve(null),
    ])
      .then(([dashRes, communityRes]) => {
        setData(dashRes.data)
        if (communityRes?.data) {
          setRealMemberCount(communityRes.data.member_count)
        }
      })
      .catch((err) => setError(err.response?.data?.detail ?? "Failed to load"))
      .finally(() => setLoading(false))
  }, [selectedId]) // eslint-disable-line react-hooks/exhaustive-deps

  async function fetchMembers() {
    if (!selectedId) return
    setMembersLoading(true)
    try {
      const { data } = await api.get(`/communities/${selectedId}/members`)
      setMemberList(data)
    } catch {
      setMemberList([])
    } finally {
      setMembersLoading(false)
    }
  }

  function openMembers() {
    fetchMembers()
    setMembersOpen(true)
  }

  function openPosts() {
    if (!selectedId) return
    setPostsListLoading(true)
    setPostsOpen(true)
    api
      .get(`/posts/community/${selectedId}`, { params: { limit: 50, sort: "new" } })
      .then((res) => setPostList(res.data))
      .catch(() => setPostList([]))
      .finally(() => setPostsListLoading(false))
  }

  function openComments() {
    if (!selectedId) return
    setCommentsListLoading(true)
    setCommentsOpen(true)
    // Fetch comments from all recent posts in this community
    api
      .get(`/posts/community/${selectedId}`, { params: { limit: 20, sort: "new" } })
      .then(async (res) => {
        const posts: UserPost[] = res.data
        const allComments: UserComment[] = []
        await Promise.all(
          posts.map((p) =>
            api.get(`/comments/post/${p.id}`).then((r) => {
              // Flatten the comment tree
              function flatten(nodes: UserComment[]) {
                for (const n of nodes) {
                  allComments.push(n)
                  if ((n as unknown as { replies: UserComment[] }).replies) {
                    flatten((n as unknown as { replies: UserComment[] }).replies)
                  }
                }
              }
              flatten(r.data)
            }).catch(() => {})
          )
        )
        allComments.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
        setCommentList(allComments.slice(0, 50))
      })
      .catch(() => setCommentList([]))
      .finally(() => setCommentsListLoading(false))
  }

  async function refreshAfterAction() {
    await fetchMembers()
    if (selectedId) {
      const slug = communities.find((c) => c.id === selectedId)?.slug
      api.get(`/dashboard/moderator/${selectedId}`).then((res) => setData(res.data)).catch(() => {})
      if (slug) {
        api.get(`/communities/${slug}`).then((res) => setRealMemberCount(res.data.member_count)).catch(() => {})
      }
    }
  }

  async function handleRoleChange(userId: string, newRole: "moderator" | "member") {
    await api.put(`/communities/${selectedId}/members/${userId}/role`, { role: newRole })
    await refreshAfterAction()
  }

  async function handleBan(userId: string, reason: string) {
    await api.post(`/communities/${selectedId}/members/${userId}/ban`, { reason: reason || "No reason provided" })
    setBanTarget(null)
    setBanReason("")
    await refreshAfterAction()
  }

  async function handleRemove(userId: string, reason: string) {
    await api.post(`/communities/${selectedId}/members/${userId}/remove`, { reason: reason || "No reason provided" })
    setRemoveTarget(null)
    setRemoveReason("")
    await refreshAfterAction()
  }

  async function handleUnban(userId: string) {
    try {
      await api.delete(`/communities/${selectedId}/members/${userId}/ban`)
      await refreshAfterAction()
    } catch { /* ignore */ }
  }

  if (communities.length === 0) {
    return (
      <p className="text-sm text-muted-foreground py-4 text-center">
        You are not a {roleLabel.toLowerCase()} of any communities.
      </p>
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">
          {roleLabel} — Community Stats
        </h2>
        <div className="relative">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setDropdownOpen(!dropdownOpen)}
            className="flex items-center gap-1.5"
          >
            r/{selected?.slug ?? "Select"}
            <ChevronDown className="h-3.5 w-3.5" />
          </Button>
          {dropdownOpen && (
            <div className="absolute right-0 top-full z-50 mt-1 min-w-[180px] rounded-md border border-border bg-popover p-1 shadow-md">
              {communities.map((c) => (
                <button
                  key={c.id}
                  onClick={() => {
                    setSelectedId(c.id)
                    setDropdownOpen(false)
                  }}
                  className={`w-full rounded-sm px-2 py-1.5 text-left text-sm hover:bg-secondary transition-colors ${
                    c.id === selectedId ? "bg-secondary font-medium" : ""
                  }`}
                >
                  r/{c.slug}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full rounded-md" />
          ))}
        </div>
      ) : error ? (
        <p className="text-sm text-destructive">{error}</p>
      ) : data ? (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {/* Clickable member count */}
            <button
              onClick={openMembers}
              className="flex items-center gap-3 rounded-md border border-border bg-card p-4 hover:bg-secondary/50 transition-colors cursor-pointer text-left"
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-secondary text-indigo-500">
                <Users className="h-5 w-5" />
              </div>
              <div>
                <p className="text-2xl font-semibold font-mono text-foreground">{realMemberCount ?? data.member_count}</p>
                <p className="text-xs text-muted-foreground">Members</p>
              </div>
            </button>
            <ClickableStatCard label="Posts" value={data.post_count} icon={FileText} color="text-upvote" onClick={openPosts} />
            <ClickableStatCard label="Comments" value={data.comment_count} icon={MessageSquare} color="text-blue-500" onClick={openComments} />
          </div>

          {data.recent_posts.length > 0 && (
            <div>
              <h3 className="mb-2 text-xs font-semibold text-muted-foreground uppercase">Recent Posts</h3>
              <div className="space-y-1.5">
                {data.recent_posts.map((post) => (
                  <a
                    key={post.post_id}
                    href={`/post/${post.post_id}`}
                    className="block rounded-md border border-border px-3 py-2 hover:bg-secondary/50 transition-colors"
                  >
                    <p className="text-sm font-medium text-foreground truncate">{post.title}</p>
                    <p className="text-[10px] text-muted-foreground">
                      {new Date(post.created_at + "Z").toLocaleDateString("en-US", {
                        month: "short",
                        day: "numeric",
                      })}
                    </p>
                  </a>
                ))}
              </div>
            </div>
          )}

          {data.banned_users.length > 0 && (
            <div>
              <h3 className="mb-2 text-xs font-semibold text-muted-foreground uppercase flex items-center gap-1.5">
                <Ban className="h-3.5 w-3.5" />
                Banned Users ({data.banned_users.length})
              </h3>
              <div className="space-y-1.5">
                {data.banned_users.map((b) => (
                  <div
                    key={b.user_id}
                    className="flex items-center justify-between rounded-md border border-destructive/20 bg-destructive/5 px-3 py-2"
                  >
                    <div>
                      <p className="text-sm text-foreground">u/{b.username ?? b.user_id.slice(0, 8) + "…"}</p>
                      {b.reason && (
                        <p className="text-[10px] text-muted-foreground truncate max-w-[200px]">{b.reason}</p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <p className="text-[10px] text-muted-foreground">
                        until{" "}
                        {new Date(b.banned_until + "Z").toLocaleDateString("en-US", {
                          month: "short",
                          day: "numeric",
                          year: "numeric",
                        })}
                      </p>
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-6 px-2 text-[10px]"
                        onClick={() => handleUnban(b.user_id)}
                      >
                        Unban
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : null}

      {/* ── Members dialog ── */}
      <Dialog open={membersOpen} onOpenChange={setMembersOpen}>
        <DialogContent className="max-h-[70vh] overflow-y-auto sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Members — r/{selected?.slug}</DialogTitle>
          </DialogHeader>
          {membersLoading ? (
            <p className="text-sm text-muted-foreground py-4 text-center">Loading…</p>
          ) : memberList.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">No members found</p>
          ) : (
            <div className="space-y-2 mt-2">
              {memberList.map((m) => (
                <div
                  key={m.id}
                  className="flex items-center justify-between rounded-md border border-border px-3 py-2"
                >
                  <div className="flex items-center gap-2">
                    {m.avatar_url ? (
                      <img
                        src={m.avatar_url}
                        alt={m.username ?? ""}
                        className="h-7 w-7 rounded-full object-cover"
                      />
                    ) : (
                      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-semibold text-foreground">
                        {m.username?.[0]?.toUpperCase() ?? "?"}
                      </div>
                    )}
                    <div>
                      <p className="text-sm font-medium text-foreground">{m.username ?? "Unknown"}</p>
                      <span
                        className={`text-[10px] font-semibold uppercase ${
                          m.role === "creator"
                            ? "text-upvote"
                            : m.role === "moderator"
                              ? "text-blue-500"
                              : "text-muted-foreground"
                        }`}
                      >
                        {m.role}
                      </span>
                    </div>
                  </div>

                  {/* Actions — skip for creator role member */}
                  {m.role !== "creator" && (
                    <div className="flex gap-1">
                      {/* Role toggle — creator only */}
                      {isCreator && (
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-7 px-2 text-xs"
                          onClick={() => void handleRoleChange(m.user_id, m.role === "moderator" ? "member" : "moderator")}
                          title={m.role === "moderator" ? "Demote to member" : "Promote to moderator"}
                        >
                          {m.role === "moderator" ? (
                            <ShieldOff className="h-3.5 w-3.5 mr-1" />
                          ) : (
                            <Shield className="h-3.5 w-3.5 mr-1" />
                          )}
                          {m.role === "moderator" ? "Demote" : "Mod"}
                        </Button>
                      )}
                      {/* Ban — creator always, moderator only on regular members */}
                      {(isCreator || (!isCreator && m.role === "member")) && (
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-7 px-2 text-xs text-destructive hover:text-destructive"
                          onClick={() => setBanTarget({ userId: m.user_id, username: m.username ?? "Unknown" })}
                        >
                          Ban
                        </Button>
                      )}
                      {/* Remove — creator only */}
                      {isCreator && (
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-7 w-7 p-0 text-destructive hover:text-destructive hover:bg-destructive/10"
                          onClick={() => setRemoveTarget({ userId: m.user_id, username: m.username ?? "Unknown" })}
                          title="Remove member"
                        >
                          <UserMinus className="h-3.5 w-3.5" />
                        </Button>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* ── Ban reason dialog ── */}
      <Dialog open={!!banTarget} onOpenChange={(open) => { if (!open) { setBanTarget(null); setBanReason("") } }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Ban {banTarget?.username}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 mt-2">
            <label className="text-sm text-muted-foreground">Reason for ban</label>
            <textarea
              className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring resize-none"
              rows={3}
              placeholder="e.g. Spamming, harassment, rule violations..."
              value={banReason}
              onChange={(e) => setBanReason(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="ghost" size="sm" onClick={() => { setBanTarget(null); setBanReason("") }}>Cancel</Button>
            <Button variant="destructive" size="sm" onClick={() => banTarget && void handleBan(banTarget.userId, banReason)}>
              <Ban className="h-3.5 w-3.5 mr-1" />
              Ban User
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* ── Remove reason dialog ── */}
      <Dialog open={!!removeTarget} onOpenChange={(open) => { if (!open) { setRemoveTarget(null); setRemoveReason("") } }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Remove {removeTarget?.username}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 mt-2">
            <label className="text-sm text-muted-foreground">Reason for removal</label>
            <textarea
              className="mt-1 w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring resize-none"
              rows={3}
              placeholder="e.g. Inactive, rule violations, off-topic..."
              value={removeReason}
              onChange={(e) => setRemoveReason(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="ghost" size="sm" onClick={() => { setRemoveTarget(null); setRemoveReason("") }}>Cancel</Button>
            <Button variant="destructive" size="sm" onClick={() => removeTarget && void handleRemove(removeTarget.userId, removeReason)}>
              <UserMinus className="h-3.5 w-3.5 mr-1" />
              Remove User
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* ── Posts dialog ── */}
      <Dialog open={postsOpen} onOpenChange={setPostsOpen}>
        <DialogContent className="max-h-[70vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>Posts — r/{selected?.slug}</DialogTitle>
          </DialogHeader>
          {postsListLoading ? (
            <p className="text-sm text-muted-foreground py-4 text-center">Loading…</p>
          ) : postList.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">No posts yet.</p>
          ) : (
            <div className="space-y-2 mt-2">
              {postList.map((post) => (
                <Link
                  key={post.id}
                  to={`/post/${post.id}`}
                  onClick={() => setPostsOpen(false)}
                  className="block rounded-md border border-border px-3 py-2 hover:bg-secondary/50 transition-colors"
                >
                  <p className="text-sm font-medium text-foreground truncate">{post.title}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-[10px] text-muted-foreground">{post.vote_score} pts</span>
                    <span className="text-[10px] text-muted-foreground">·</span>
                    <span className="text-[10px] text-muted-foreground">{post.comment_count} comments</span>
                    <span className="text-[10px] text-muted-foreground">·</span>
                    <span className="text-[10px] text-muted-foreground">{timeAgo(post.created_at)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* ── Comments dialog ── */}
      <Dialog open={commentsOpen} onOpenChange={setCommentsOpen}>
        <DialogContent className="max-h-[70vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>Comments — r/{selected?.slug}</DialogTitle>
          </DialogHeader>
          {commentsListLoading ? (
            <p className="text-sm text-muted-foreground py-4 text-center">Loading…</p>
          ) : commentList.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">No comments yet.</p>
          ) : (
            <div className="space-y-2 mt-2">
              {commentList.map((comment) => (
                <Link
                  key={comment.id}
                  to={`/post/${comment.post_id}`}
                  onClick={() => setCommentsOpen(false)}
                  className="block rounded-md border border-border px-3 py-2 hover:bg-secondary/50 transition-colors"
                >
                  <p className="text-sm text-foreground line-clamp-2">{comment.content}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-[10px] text-muted-foreground">{comment.vote_score} pts</span>
                    <span className="text-[10px] text-muted-foreground">·</span>
                    <span className="text-[10px] text-muted-foreground">{timeAgo(comment.created_at)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

export function DashboardPage() {
  const { user, isAuthenticated } = useAuthStore()
  const [activeTab, setActiveTab] = useState<Tab>("me")
  const [isAdmin, setIsAdmin] = useState(false)
  const [allCommunities, setAllCommunities] = useState<Community[]>([])
  const [memberships, setMemberships] = useState<CommunityMember[]>([])

  useEffect(() => {
    api
      .get("/dashboard/admin")
      .then(() => setIsAdmin(true))
      .catch(() => setIsAdmin(false))

    api
      .get("/communities")
      .then((res) => setAllCommunities(res.data))
      .catch(() => {})

    api
      .get("/communities/my-memberships")
      .then((res) => setMemberships(res.data))
      .catch(() => {})
  }, [])

  if (!isAuthenticated) {
    return (
      <div className="py-12 text-center">
        <p className="text-muted-foreground">Please log in to view your dashboard.</p>
      </div>
    )
  }

  const communityMap = new Map(allCommunities.map((c) => [c.id, c]))

  const creatorCommunities = allCommunities
    .filter((c) => c.creator_id === user?.id)
    .map((c) => ({ id: c.id, slug: c.slug }))

  const moderatorCommunities = memberships
    .filter((m) => m.role === "moderator")
    .map((m) => {
      const c = communityMap.get(m.community_id)
      return { id: m.community_id, slug: c?.slug ?? m.community_id.slice(0, 8) }
    })

  const tabs: { key: Tab; label: string; icon: React.ElementType; count?: number }[] = [
    { key: "me", label: "My Dashboard", icon: BarChart3 },
    ...(isAdmin ? [{ key: "admin" as Tab, label: "Admin", icon: Shield }] : []),
    { key: "creator", label: "Creator", icon: Crown, count: creatorCommunities.length },
    { key: "moderator", label: "Moderator", icon: Shield, count: moderatorCommunities.length },
  ]

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 border-b border-border pb-2">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
              activeTab === tab.key
                ? "bg-secondary text-foreground"
                : "text-muted-foreground hover:text-foreground hover:bg-secondary/50"
            }`}
          >
            <tab.icon className="h-3.5 w-3.5" />
            {tab.label}
            {tab.count !== undefined && (
              <span className="ml-0.5 rounded-full bg-muted px-1.5 py-0.5 text-[10px] font-mono">
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {activeTab === "me" && <MeDashboardView memberships={memberships} communityMap={communityMap} />}
      {activeTab === "admin" && isAdmin && <AdminDashboardView />}
      {activeTab === "creator" && (
        <CommunityStatsView communities={creatorCommunities} roleLabel="Creator" />
      )}
      {activeTab === "moderator" && (
        <CommunityStatsView communities={moderatorCommunities} roleLabel="Moderator" />
      )}
    </div>
  )
}

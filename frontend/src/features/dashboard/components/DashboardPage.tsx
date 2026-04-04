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

function MeDashboardView() {
  const [data, setData] = useState<MeDashboard | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    api
      .get("/dashboard/me")
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail ?? "Failed to load"))
      .finally(() => setLoading(false))
  }, [])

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

  return (
    <div className="space-y-4">
      <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">My Stats</h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <StatCard label="Karma" value={data.karma} icon={Award} color="text-upvote" />
        <StatCard label="Posts" value={data.total_posts} icon={FileText} color="text-indigo-500" />
        <StatCard label="Comments" value={data.total_comments} icon={MessageSquare} color="text-blue-500" />
        <StatCard label="Communities Joined" value={data.communities_joined} icon={Users} color="text-emerald-500" />
      </div>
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
                <p className="text-xs text-muted-foreground">Members <span className="text-[10px]">(click to view)</span></p>
              </div>
            </button>
            <StatCard label="Posts" value={data.post_count} icon={FileText} color="text-upvote" />
            <StatCard label="Comments" value={data.comment_count} icon={MessageSquare} color="text-blue-500" />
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
                      <p className="text-sm text-foreground font-mono">{b.user_id.slice(0, 8)}…</p>
                      {b.reason && (
                        <p className="text-[10px] text-muted-foreground truncate max-w-[200px]">{b.reason}</p>
                      )}
                    </div>
                    <p className="text-[10px] text-muted-foreground">
                      until{" "}
                      {new Date(b.banned_until + "Z").toLocaleDateString("en-US", {
                        month: "short",
                        day: "numeric",
                        year: "numeric",
                      })}
                    </p>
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
                      <div className="flex h-7 w-7 items-center justify-center rounded-full bg-secondary text-xs font-semibold text-foreground">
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

      {activeTab === "me" && <MeDashboardView />}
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

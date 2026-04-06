import { useEffect, useState } from "react"
import { Check, X, Shield, ShieldOff, UserMinus, Ban, Settings } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog"
import api from "@/lib/axios"
import type { CommunityMember } from "@/types"
import { useCommunityStore } from "@/store/communityStore"

type BannedUser = {
  id: string
  user_id: string
  community_id: string
  banned_by: string
  username: string | null
  reason: string | null
  banned_until: string
  revoked_at: string | null
  created_at: string
}

type Props = {
  communityId: string
  communitySlug: string
  userRole: "creator" | "moderator"
  isPrivate: boolean
  description: string | null
  rules: string | null
  communityType: "public" | "private"
}

export function CommunitySettings({ communityId, communitySlug, userRole, isPrivate, description, rules, communityType }: Props) {
  const [pendingRequests, setPendingRequests] = useState<CommunityMember[]>([])
  const [bannedUsers, setBannedUsers] = useState<BannedUser[]>([])
  const { members, fetchMembers } = useCommunityStore()
  const fetchBySlug = useCommunityStore((s) => s.fetchBySlug)
  const updateCommunity = useCommunityStore((s) => s.updateCommunity)
  const [activeTab, setActiveTab] = useState<"settings" | "pending" | "members" | "banned">(
    userRole === "creator" ? "settings" : isPrivate ? "pending" : "members"
  )
  const [banTarget, setBanTarget] = useState<{ userId: string; username: string } | null>(null)
  const [banReason, setBanReason] = useState("")
  const [removeTarget, setRemoveTarget] = useState<{ userId: string; username: string } | null>(null)
  const [removeReason, setRemoveReason] = useState("")

  // Settings form state
  const [editDescription, setEditDescription] = useState(description ?? "")
  const [editRules, setEditRules] = useState(rules ?? "")
  const [editType, setEditType] = useState<string>(communityType)
  const [isSavingSettings, setIsSavingSettings] = useState(false)
  const [settingsError, setSettingsError] = useState("")
  const [settingsSaved, setSettingsSaved] = useState(false)

  useEffect(() => {
    fetchMembers(communityId)
    fetchBanned()
    if (isPrivate) fetchPending()
  }, [communityId])

  async function fetchPending() {
    try {
      const { data } = await api.get(`/communities/${communityId}/pending`)
      setPendingRequests(data)
    } catch {
      setPendingRequests([])
    }
  }

  async function handleApprove(userId: string) {
    await api.post(`/communities/${communityId}/pending/${userId}/approve`)
    setPendingRequests((prev) => prev.filter((r) => r.user_id !== userId))
    fetchMembers(communityId)
    fetchBySlug(communitySlug)
  }

  async function handleReject(userId: string) {
    await api.delete(`/communities/${communityId}/pending/${userId}/reject`)
    setPendingRequests((prev) => prev.filter((r) => r.user_id !== userId))
  }

  async function handleRoleChange(userId: string, newRole: "moderator" | "member") {
    await api.put(`/communities/${communityId}/members/${userId}/role`, { role: newRole })
    fetchMembers(communityId)
  }

  async function handleRemove(userId: string, reason: string) {
    await api.post(`/communities/${communityId}/members/${userId}/remove`, {
      reason: reason || "No reason provided",
    })
    fetchMembers(communityId)
    fetchBySlug(communitySlug)
    setRemoveTarget(null)
    setRemoveReason("")
  }

  async function handleBan(userId: string, reason: string) {
    await api.post(`/communities/${communityId}/members/${userId}/ban`, { reason: reason || "No reason provided" })
    fetchMembers(communityId)
    fetchBySlug(communitySlug)
    fetchBanned()
    setBanTarget(null)
    setBanReason("")
  }

  async function fetchBanned() {
    try {
      const { data } = await api.get(`/communities/${communityId}/banned`)
      setBannedUsers(data)
    } catch {
      setBannedUsers([])
    }
  }

  async function handleUnban(userId: string) {
    await api.delete(`/communities/${communityId}/members/${userId}/ban`)
    setBannedUsers((prev) => prev.filter((b) => b.user_id !== userId))
    fetchMembers(communityId)
    fetchBySlug(communitySlug)
  }

  async function handleSaveSettings() {
    setIsSavingSettings(true)
    setSettingsError("")
    setSettingsSaved(false)
    try {
      await updateCommunity(communityId, {
        description: editDescription || undefined,
        rules: editRules || undefined,
        community_type: editType,
      })
      setSettingsSaved(true)
      setTimeout(() => setSettingsSaved(false), 2000)
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to update community"
      setSettingsError(msg)
    } finally {
      setIsSavingSettings(false)
    }
  }

  const tabs = [
    ...(userRole === "creator" ? [{ key: "settings" as const, label: "Settings" }] : []),
    ...(isPrivate ? [{ key: "pending" as const, label: `Pending (${pendingRequests.length})` }] : []),
    { key: "members" as const, label: "Members" },
    { key: "banned" as const, label: `Banned (${bannedUsers.length})` },
  ]

  return (
    <div className="rounded-md border border-border bg-card p-4">
      <h2 className="text-sm font-semibold text-foreground mb-3">Community Settings</h2>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-border mb-3">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`px-3 py-1.5 text-xs font-medium border-b-2 -mb-px transition-colors ${
              activeTab === tab.key
                ? "border-foreground text-foreground"
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Settings form — creator only */}
      {activeTab === "settings" && userRole === "creator" && (
        <div className="space-y-4">
          <div>
            <Label htmlFor="edit-description">Description</Label>
            <Textarea
              id="edit-description"
              value={editDescription}
              onChange={(e) => setEditDescription(e.target.value)}
              placeholder="Tell people what this community is about..."
              rows={3}
              className="mt-1 text-sm"
            />
          </div>

          <div>
            <Label htmlFor="edit-rules">Rules</Label>
            <Textarea
              id="edit-rules"
              value={editRules}
              onChange={(e) => setEditRules(e.target.value)}
              placeholder="Community rules (one per line)..."
              rows={4}
              className="mt-1 text-sm"
            />
          </div>

          <div>
            <Label>Community Type</Label>
            <Select value={editType} onValueChange={setEditType}>
              <SelectTrigger className="mt-1 w-48">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="public">Public</SelectItem>
                <SelectItem value="private">Private</SelectItem>
              </SelectContent>
            </Select>
            <p className="mt-1 text-[10px] text-muted-foreground">
              {editType === "public" && "Anyone can view and post"}
              {editType === "private" && "Only approved members can view and post"}
            </p>
          </div>

          {settingsError && (
            <p className="text-sm text-destructive">{settingsError}</p>
          )}

          <div className="flex items-center gap-2">
            <Button size="sm" onClick={() => void handleSaveSettings()} disabled={isSavingSettings}>
              <Settings className="h-3.5 w-3.5 mr-1" />
              {isSavingSettings ? "Saving..." : "Save Changes"}
            </Button>
            {settingsSaved && (
              <span className="text-xs text-green-500 flex items-center gap-1">
                <Check className="h-3 w-3" /> Saved
              </span>
            )}
          </div>
        </div>
      )}

      {/* Pending requests */}
      {activeTab === "pending" && (
        <div className="space-y-2">
          {pendingRequests.length === 0 ? (
            <p className="text-xs text-muted-foreground py-4 text-center">No pending requests</p>
          ) : (
            pendingRequests.map((r) => (
              <div
                key={r.id}
                className="flex items-center justify-between rounded-md border border-border px-3 py-2"
              >
                <div className="flex items-center gap-2">
                  {r.avatar_url ? (
                    <img
                      src={r.avatar_url}
                      alt={r.username ?? ""}
                      className="h-7 w-7 rounded-full object-cover"
                    />
                  ) : (
                    <div className="flex h-7 w-7 items-center justify-center rounded-full bg-secondary text-xs font-semibold text-foreground">
                      {r.username?.[0]?.toUpperCase() ?? "?"}
                    </div>
                  )}
                  <span className="text-sm font-medium text-foreground">
                    {r.username ?? "Unknown"}
                  </span>
                </div>
                <div className="flex gap-1">
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-7 w-7 p-0 text-green-500 hover:text-green-600 hover:bg-green-500/10"
                    onClick={() => void handleApprove(r.user_id)}
                    title="Approve"
                  >
                    <Check className="h-4 w-4" />
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-7 w-7 p-0 text-destructive hover:text-destructive hover:bg-destructive/10"
                    onClick={() => void handleReject(r.user_id)}
                    title="Reject"
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Members management */}
      {activeTab === "members" && (
        <div className="space-y-2">
          {members.filter((m) => m.role !== "creator").length === 0 ? (
            <p className="text-xs text-muted-foreground py-4 text-center">No other members</p>
          ) : (
            members
              .filter((m) => m.role !== "creator")
              .map((m) => (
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
                      <p className="text-sm font-medium text-foreground">
                        {m.username ?? "Unknown"}
                      </p>
                      <span
                        className={`text-[10px] font-semibold uppercase ${
                          m.role === "moderator"
                            ? "text-blue-500"
                            : "text-muted-foreground"
                        }`}
                      >
                        {m.role}
                      </span>
                    </div>
                  </div>
                  <div className="flex gap-1">
                    {/* Role toggle — only creator can change roles */}
                    {userRole === "creator" && (
                      <Button
                        size="sm"
                        variant="ghost"
                        className="h-7 px-2 text-xs"
                        onClick={() =>
                          void handleRoleChange(
                            m.user_id,
                            m.role === "moderator" ? "member" : "moderator",
                          )
                        }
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
                    {/* Ban — creator or moderator (on regular members) */}
                    {(userRole === "creator" || (userRole === "moderator" && m.role === "member")) && (
                      <Button
                        size="sm"
                        variant="ghost"
                        className="h-7 px-2 text-xs text-destructive hover:text-destructive"
                        onClick={() => setBanTarget({ userId: m.user_id, username: m.username ?? "Unknown" })}
                        title="Ban member"
                      >
                        Ban
                      </Button>
                    )}
                    {/* Remove — creator only */}
                    {userRole === "creator" && (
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
                </div>
              ))
          )}
        </div>
      )}

      {/* Banned members */}
      {activeTab === "banned" && (
        <div className="space-y-2">
          {bannedUsers.length === 0 ? (
            <p className="text-xs text-muted-foreground py-4 text-center">No banned users</p>
          ) : (
            bannedUsers.map((b) => (
              <div
                key={b.id}
                className="flex items-center justify-between rounded-md border border-border px-3 py-2"
              >
                <div className="flex items-center gap-2">
                  <div className="flex h-7 w-7 items-center justify-center rounded-full bg-destructive/10 text-destructive text-xs font-semibold">
                    <Ban className="h-3.5 w-3.5" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-foreground">
                      {b.username ?? b.user_id.slice(0, 8) + "..."}
                    </p>
                    <p className="text-[10px] text-muted-foreground">
                      {b.reason ?? "No reason"} · Until {new Date(b.banned_until).toLocaleDateString()}
                    </p>
                  </div>
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  className="h-7 px-2 text-xs text-green-500 hover:text-green-600 hover:bg-green-500/10"
                  onClick={() => void handleUnban(b.user_id)}
                  title="Unban user"
                >
                  Unban
                </Button>
              </div>
            ))
          )}
        </div>
      )}

      {/* Ban reason dialog */}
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
            <Button variant="ghost" size="sm" onClick={() => { setBanTarget(null); setBanReason("") }}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              size="sm"
              onClick={() => banTarget && void handleBan(banTarget.userId, banReason)}
            >
              <Ban className="h-3.5 w-3.5 mr-1" />
              Ban User
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Remove reason dialog */}
      <Dialog open={!!removeTarget} onOpenChange={(open) => { if (!open) { setRemoveTarget(null); setRemoveReason("") } }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Remove {removeTarget?.username}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 mt-2">
            <div>
              <label className="text-sm text-muted-foreground">Reason for removal</label>
              <textarea
                className="mt-1 w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring resize-none"
                rows={3}
                placeholder="e.g. Inactive, rule violations, off-topic..."
                value={removeReason}
                onChange={(e) => setRemoveReason(e.target.value)}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="ghost" size="sm" onClick={() => { setRemoveTarget(null); setRemoveReason("") }}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              size="sm"
              onClick={() => removeTarget && void handleRemove(removeTarget.userId, removeReason)}
            >
              <UserMinus className="h-3.5 w-3.5 mr-1" />
              Remove User
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

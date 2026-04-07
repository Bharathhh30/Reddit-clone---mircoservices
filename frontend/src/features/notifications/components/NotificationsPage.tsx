import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { Bell, MessageSquare, ArrowUp, UserPlus, CheckCheck, ShieldCheck, Users, Ban, ShieldBan, UserMinus, UserPlus2, AtSign } from "lucide-react"
import { useNotificationStore } from "@/store/notificationStore"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import type { Notification } from "@/types"

const ICON_MAP: Record<string, typeof Bell> = {
  REPLY_TO_COMMENT: MessageSquare,
  REPLY_TO_POST: MessageSquare,
  COMMENT_ON_POST: MessageSquare,
  UPVOTE_POST: ArrowUp,
  UPVOTE_COMMENT: ArrowUp,
  UPVOTE_ON_POST: ArrowUp,
  UPVOTE_ON_COMMENT: ArrowUp,
  NEW_FOLLOWER: UserPlus,
  JOIN_REQUEST_APPROVED: Users,
  JOIN_REQUEST_RECEIVED: UserPlus2,
  ROLE_UPDATED: ShieldCheck,
  BANNED_FROM_COMMUNITY: Ban,
  UNBANNED_FROM_COMMUNITY: ShieldBan,
  REMOVED_FROM_COMMUNITY: UserMinus,
  MENTION_IN_COMMENT: AtSign,
}

function notifLabel(n: Notification): string {
  switch (n.notification_type) {
    case "REPLY_TO_COMMENT":
      return "replied to your comment"
    case "REPLY_TO_POST":
    case "COMMENT_ON_POST":
      return "commented on your post"
    case "UPVOTE_POST":
    case "UPVOTE_ON_POST":
      return "upvoted your post"
    case "UPVOTE_COMMENT":
    case "UPVOTE_ON_COMMENT":
      return "upvoted your comment"
    case "NEW_FOLLOWER":
      return "started following you"
    case "JOIN_REQUEST_APPROVED":
      return "Your join request was approved"
    case "JOIN_REQUEST_RECEIVED":
      return "requested to join your community"
    case "ROLE_UPDATED":
      return "Your role has been updated"
    case "BANNED_FROM_COMMUNITY":
      return "You have been banned from a community"
    case "UNBANNED_FROM_COMMUNITY":
      return "You have been unbanned from a community"
    case "REMOVED_FROM_COMMUNITY":
      return "You have been removed from a community"
    case "MENTION_IN_COMMENT":
      return "mentioned you in a comment"
    default:
      return n.notification_type.toLowerCase().replace(/_/g, " ")
  }
}

function notifLink(n: Notification): string | null {
  if (n.target_type === "post" && n.target_id) return `/post/${n.target_id}`
  if (n.target_type === "comment" && n.post_id) return `/post/${n.post_id}`
  if (n.target_type === "comment" && n.target_id) return `/post/${n.target_id}`
  return null
}

/** Notifications that should open a detail dialog instead of navigating */
function hasDetailDialog(n: Notification): boolean {
  return n.notification_type === "ROLE_UPDATED" || n.notification_type === "JOIN_REQUEST_APPROVED" || n.notification_type === "JOIN_REQUEST_RECEIVED" || n.notification_type === "BANNED_FROM_COMMUNITY" || n.notification_type === "UNBANNED_FROM_COMMUNITY" || n.notification_type === "REMOVED_FROM_COMMUNITY"
}

function timeAgo(dateStr: string): string {
  const utc = dateStr.endsWith("Z") ? dateStr : dateStr + "Z"
  const seconds = Math.floor((Date.now() - new Date(utc).getTime()) / 1000)
  if (seconds < 60) return "just now"
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 30) return `${days}d ago`
  return new Date(dateStr).toLocaleDateString()
}

function NotifItem({ n, onShowDetail }: { n: Notification; onShowDetail: (n: Notification) => void }) {
  const markAsRead = useNotificationStore((s) => s.markAsRead)
  const Icon = ICON_MAP[n.notification_type] ?? Bell
  const link = notifLink(n)

  const content = (
    <div
      className={`flex gap-3 rounded-md border p-3 transition-colors ${
        n.is_read
          ? "border-border bg-card"
          : "border-primary/20 bg-primary/5"
      } hover:border-muted-foreground/30`}
    >
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary text-muted-foreground">
        <Icon className="h-4 w-4" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-sm text-foreground">
          <span className="font-medium">
            {n.actor_username ?? "Someone"}
          </span>{" "}
          {notifLabel(n)}
        </p>
        {n.extra_data?.community_name && (
          <p className="text-[10px] text-muted-foreground mt-0.5">
            in r/{n.extra_data.community_name}
          </p>
        )}
        <p className="text-[10px] text-muted-foreground mt-0.5">
          {timeAgo(n.created_at)}
        </p>
      </div>
      {!n.is_read && (
        <div className="flex items-center">
          <div className="h-2 w-2 rounded-full bg-primary" />
        </div>
      )}
    </div>
  )

  function handleClick() {
    if (!n.is_read) markAsRead(n.id)
    if (hasDetailDialog(n)) {
      onShowDetail(n)
    }
  }

  if (link) {
    return (
      <Link to={link} onClick={handleClick}>
        {content}
      </Link>
    )
  }

  return (
    <button onClick={handleClick} className="w-full text-left">
      {content}
    </button>
  )
}

export function NotificationsPage() {
  const { notifications, isLoading, fetchNotifications, markAllRead, unreadCount } =
    useNotificationStore()
  const [selectedNotif, setSelectedNotif] = useState<Notification | null>(null)

  useEffect(() => {
    fetchNotifications()
  }, [fetchNotifications])

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-foreground">Notifications</h1>
        {unreadCount > 0 && (
          <Button
            variant="ghost"
            size="sm"
            className="text-xs text-muted-foreground"
            onClick={markAllRead}
          >
            <CheckCheck className="mr-1 h-3.5 w-3.5" />
            Mark all read
          </Button>
        )}
      </div>

      {/* List */}
      {isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-16 w-full rounded-md" />
          ))}
        </div>
      ) : notifications.length === 0 ? (
        <div className="py-16 text-center">
          <Bell className="mx-auto h-10 w-10 text-muted-foreground/40" />
          <p className="mt-3 text-sm text-muted-foreground">
            No notifications yet
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          {notifications.map((n) => (
            <NotifItem key={n.id} n={n} onShowDetail={setSelectedNotif} />
          ))}
        </div>
      )}

      {/* Detail dialog */}
      <Dialog open={!!selectedNotif} onOpenChange={(open) => { if (!open) setSelectedNotif(null) }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {selectedNotif?.notification_type === "ROLE_UPDATED"
                ? "Role Updated"
                : selectedNotif?.notification_type === "JOIN_REQUEST_RECEIVED"
                  ? "Join Request Received"
                  : selectedNotif?.notification_type === "JOIN_REQUEST_APPROVED"
                    ? "Join Request Approved"
                    : selectedNotif?.notification_type === "BANNED_FROM_COMMUNITY"
                    ? "Banned from Community"
                    : selectedNotif?.notification_type === "UNBANNED_FROM_COMMUNITY"
                      ? "Unbanned from Community"
                      : selectedNotif?.notification_type === "REMOVED_FROM_COMMUNITY"
                        ? "Removed from Community"
                        : "Notification Details"}
            </DialogTitle>
          </DialogHeader>
          {selectedNotif && (
            <div className="space-y-3 mt-2">
              {selectedNotif.notification_type === "ROLE_UPDATED" && selectedNotif.extra_data && (
                <>
                  <div className="rounded-md border border-border p-4 space-y-2.5">
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Community</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data.community_name}</span>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Changed by</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data.actor_username || selectedNotif.actor_username || "Unknown"}</span>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Previous role</span>
                      <span className="inline-flex items-center rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold uppercase text-muted-foreground">
                        {selectedNotif.extra_data.old_role}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">New role</span>
                      <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-semibold uppercase ${
                        selectedNotif.extra_data.new_role === "moderator"
                          ? "bg-blue-500/10 text-blue-500"
                          : "bg-secondary text-muted-foreground"
                      }`}>
                        {selectedNotif.extra_data.new_role}
                      </span>
                    </div>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{timeAgo(selectedNotif.created_at)}</p>
                </>
              )}
              {selectedNotif.notification_type === "JOIN_REQUEST_RECEIVED" && (
                <>
                  <div className="rounded-md border border-border p-4 space-y-2.5">
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Community</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.community_name ?? "Unknown"}</span>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Requested by</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.username ?? selectedNotif.actor_username ?? "Unknown"}</span>
                    </div>
                    <p className="text-sm text-foreground">
                      This user has requested to join your community. Go to the community settings to approve or reject.
                    </p>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{timeAgo(selectedNotif.created_at)}</p>
                </>
              )}
              {selectedNotif.notification_type === "JOIN_REQUEST_APPROVED" && (
                <>
                  <div className="rounded-md border border-border p-4 space-y-2.5">
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Community</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.community_name ?? "Unknown"}</span>
                    </div>
                    <p className="text-sm text-foreground">
                      Your request to join has been approved. You are now a member!
                    </p>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{timeAgo(selectedNotif.created_at)}</p>
                </>
              )}
              {selectedNotif.notification_type === "BANNED_FROM_COMMUNITY" && (
                <>
                  <div className="rounded-md border border-destructive/30 bg-destructive/5 p-4 space-y-2.5">
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Community</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.community_name ?? "Unknown"}</span>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Reason</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.reason ?? "No reason provided"}</span>
                    </div>
                    <p className="text-sm text-destructive font-medium">
                      You have been banned from this community.
                    </p>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{timeAgo(selectedNotif.created_at)}</p>
                </>
              )}
              {selectedNotif.notification_type === "UNBANNED_FROM_COMMUNITY" && (
                <>
                  <div className="rounded-md border border-green-500/30 bg-green-500/5 p-4 space-y-2.5">
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Community</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.community_name ?? "Unknown"}</span>
                    </div>
                    <p className="text-sm text-green-600 font-medium">
                      Your ban has been lifted. You are now a member again.
                    </p>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{timeAgo(selectedNotif.created_at)}</p>
                </>
              )}
              {selectedNotif.notification_type === "REMOVED_FROM_COMMUNITY" && (
                <>
                  <div className="rounded-md border border-orange-500/30 bg-orange-500/5 p-4 space-y-2.5">
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Community</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.community_name ?? "Unknown"}</span>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <span className="text-muted-foreground w-24 shrink-0">Reason</span>
                      <span className="font-medium text-foreground">{selectedNotif.extra_data?.reason ?? "No reason provided"}</span>
                    </div>
                    <p className="text-sm text-orange-600 font-medium">
                      You have been removed from this community.
                    </p>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{timeAgo(selectedNotif.created_at)}</p>
                </>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

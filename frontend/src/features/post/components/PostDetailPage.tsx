import { useEffect, useMemo, useState, useCallback } from "react"
import { useParams, Link, useNavigate } from "react-router-dom"
import { ArrowBigUp, ArrowBigDown, MessageSquare, ArrowLeft, Pencil, Trash2, X, Check, Tag, ShieldAlert, RotateCcw } from "lucide-react"
import { usePostDetailStore } from "@/store/postDetailStore"
import { useAuthStore } from "@/store/authStore"
import { useCommunityStore } from "@/store/communityStore"
import { useUIStore } from "@/store/uiStore"
import { CommentSection } from "@/features/comment/components/CommentSection"
import { Skeleton } from "@/components/ui/skeleton"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog"
import { useWebSocket } from "@/hooks/useWebSocket"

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

export function PostDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { post, isLoading, fetchPost, fetchComments, vote, updatePost, deletePost, removePost, restorePost, updateVoteScoreWs } = usePostDetailStore()
  const { isAuthenticated, user: currentUser } = useAuthStore()
  const { communities, myRole, checkMembership } = useCommunityStore()

  const [isEditing, setIsEditing] = useState(false)
  const [editTitle, setEditTitle] = useState("")
  const [editBody, setEditBody] = useState("")
  const [isSaving, setIsSaving] = useState(false)
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)

  const isOwnPost = currentUser && post && post.author_id === currentUser.id
  const isMod = myRole === "creator" || myRole === "moderator"

  const communitySlug = useMemo(() => {
    if (!post) return undefined
    return communities.find((c) => c.id === post.community_id)?.slug
  }, [post, communities])

  useEffect(() => {
    if (id) {
      fetchPost(id)
      fetchComments(id)
    }
  }, [id, fetchPost, fetchComments])

  // Check membership/role for the post's community
  useEffect(() => {
    if (post?.community_id && currentUser?.id) {
      checkMembership(post.community_id, currentUser.id)
    }
  }, [post?.community_id, currentUser?.id, checkMembership])

  // Track which post the user is viewing (for toast suppression)
  const setViewingPostId = useUIStore((s) => s.setViewingPostId)
  useEffect(() => {
    if (id) setViewingPostId(id)
    return () => setViewingPostId(null)
  }, [id, setViewingPostId])

  // WebSocket: live comments + vote updates (instant when WS works)
  const handleWsMessage = useCallback(
    (msg: { type: string; [key: string]: unknown }) => {
      if (msg.type === "new_comment" && id) {
        fetchComments(id)
        // bump comment_count locally
        usePostDetailStore.setState((s) =>
          s.post ? { post: { ...s.post, comment_count: s.post.comment_count + 1 } } : s,
        )
      } else if (msg.type === "vote_update") {
        // Skip own votes — score already set from the API response
        if (currentUser && msg.voter_id === currentUser.id) return
        updateVoteScoreWs(
          msg.target_id as string,
          msg.target_type as "post" | "comment",
          msg.value as number,
          msg.action as string,
        )
      }
    },
    [id, fetchComments, updateVoteScoreWs, currentUser],
  )
  useWebSocket({ path: id ? `/ws/post/${id}` : "", onMessage: handleWsMessage, enabled: !!id })

  async function handleVote(value: 1 | -1) {
    if (!isAuthenticated || !post) return
    try {
      await vote(post.id, "post", value)
    } catch { /* ignore */ }
  }

  function startEditing() {
    if (!post) return
    setEditTitle(post.title)
    setEditBody(post.body ?? "")
    setIsEditing(true)
  }

  function cancelEditing() {
    setIsEditing(false)
    setEditTitle("")
    setEditBody("")
  }

  async function handleSaveEdit() {
    if (!post || !editTitle.trim()) return
    setIsSaving(true)
    try {
      await updatePost(post.id, { title: editTitle.trim(), body: editBody.trim() || undefined })
      setIsEditing(false)
    } catch { /* ignore */ }
    finally { setIsSaving(false) }
  }

  async function handleDelete() {
    if (!post) return
    setIsDeleting(true)
    try {
      await deletePost(post.id)
      setShowDeleteDialog(false)
    } catch { /* ignore */ }
    finally { setIsDeleting(false) }
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-40 w-full rounded-md" />
        <Skeleton className="h-20 w-full rounded-md" />
      </div>
    )
  }

  if (!post) {
    return <p className="text-muted-foreground">Post not found.</p>
  }

  return (
    <div>
      {/* Back link */}
      <Link
        to="/"
        className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors mb-4"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to feed
      </Link>

      {/* Post */}
      {post.is_deleted ? (
        <article className="rounded-md border border-border bg-card p-6">
          <p className="text-sm text-muted-foreground italic">
            [Post deleted by author]
          </p>
        </article>
      ) : post.is_removed ? (
        <article className="rounded-md border border-border bg-card p-6">
          <p className="text-sm text-muted-foreground italic">
            [Post removed by moderator]
          </p>
          {isMod && (
            <button
              onClick={() => void restorePost(post.id)}
              className="mt-2 inline-flex items-center gap-1 text-xs text-primary hover:text-primary/80 transition-colors"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Restore post
            </button>
          )}
        </article>
      ) : (
      <article className="rounded-md border border-border bg-card">
        <div className="flex">
          {/* Vote column */}
          <div className="flex w-12 flex-col items-center gap-0.5 py-3 shrink-0">
            <button
              onClick={() => handleVote(1)}
              className={`flex h-7 w-7 items-center justify-center rounded transition-colors ${post.user_vote === 1 ? "text-upvote bg-upvote/10" : "text-muted-foreground hover:text-upvote hover:bg-upvote/10"}`}
              aria-label="Upvote"
            >
              <ArrowBigUp className="h-5 w-5" />
            </button>
            <span className="text-sm font-mono font-semibold text-foreground min-w-[1ch] text-center">
              {post.vote_score}
            </span>
            <button
              onClick={() => handleVote(-1)}
              className={`flex h-7 w-7 items-center justify-center rounded transition-colors ${post.user_vote === -1 ? "text-downvote bg-downvote/10" : "text-muted-foreground hover:text-downvote hover:bg-downvote/10"}`}
              aria-label="Downvote"
            >
              <ArrowBigDown className="h-5 w-5" />
            </button>
          </div>

          {/* Content */}
          <div className="flex-1 py-3 pr-4">
            {/* Meta */}
            <div className="flex items-center gap-1 text-xs text-muted-foreground">
              {communitySlug && (
                <>
                  <Link
                    to={`/r/${communitySlug}`}
                    className="font-semibold text-foreground hover:underline"
                  >
                    r/{communitySlug}
                  </Link>
                  <span>·</span>
                </>
              )}
              {post.author_username && (
                <>
                  <span>Posted by</span>
                  <Link
                    to={`/u/${post.author_username}`}
                    className="hover:underline"
                  >
                    u/{post.author_username}
                  </Link>
                  <span>·</span>
                </>
              )}
              <span>{timeAgo(post.created_at)}</span>
            </div>

            {/* Title */}
            {isEditing ? (
              <Input
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                className="mt-2 text-lg font-bold"
                placeholder="Post title"
              />
            ) : (
              <h1 className="mt-2 text-lg font-bold text-foreground leading-snug">
                {post.title}
              </h1>
            )}

            {/* Body */}
            {isEditing ? (
              <Textarea
                value={editBody}
                onChange={(e) => setEditBody(e.target.value)}
                className="mt-3 text-sm"
                rows={6}
                placeholder="Post body (optional)"
              />
            ) : (
              <>
                {post.body && (
                  <p className="mt-3 text-sm text-foreground leading-relaxed whitespace-pre-line">
                    {post.body}
                  </p>
                )}
              </>
            )}

            {/* Link */}
            {post.link_url && post.post_type === "link" && (
              <a
                href={post.link_url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-3 inline-block text-sm text-blue-400 hover:underline break-all"
              >
                {post.link_url}
              </a>
            )}

            {/* Image */}
            {post.media_url && post.post_type === "image" && (
              <div className="mt-3 overflow-hidden rounded-md border border-border">
                <img
                  src={post.media_url}
                  alt={post.title}
                  className="max-h-[600px] w-full object-contain"
                  loading="lazy"
                />
              </div>
            )}

            {/* Tags */}
            {post.tags && post.tags.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {post.tags.map((tag) => (
                  <Link key={tag} to={`/tag/${encodeURIComponent(tag)}`}>
                    <Badge variant="secondary" className="cursor-pointer gap-1 hover:bg-primary/10 hover:text-primary transition-colors">
                      <Tag className="h-3 w-3" />
                      {tag}
                    </Badge>
                  </Link>
                ))}
              </div>
            )}

            {/* Actions */}
            <div className="mt-4 flex items-center gap-3 border-t border-border pt-3">
              <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                <MessageSquare className="h-3.5 w-3.5" />
                <span>{post.comment_count} comments</span>
              </div>

              {isOwnPost && !isEditing && (
                <>
                  <button
                    onClick={startEditing}
                    className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                    Edit
                  </button>
                  <button
                    onClick={() => setShowDeleteDialog(true)}
                    className="flex items-center gap-1 text-xs text-destructive hover:text-destructive/80 transition-colors"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </>
              )}

              {isEditing && (
                <>
                  <Button size="sm" onClick={handleSaveEdit} disabled={isSaving || !editTitle.trim()}>
                    <Check className="h-3.5 w-3.5 mr-1" />
                    {isSaving ? "Saving..." : "Save"}
                  </Button>
                  <Button size="sm" variant="ghost" onClick={cancelEditing}>
                    <X className="h-3.5 w-3.5 mr-1" />
                    Cancel
                  </Button>
                </>
              )}

              {isMod && !isEditing && (
                <button
                  onClick={() => void removePost(post.id)}
                  className="flex items-center gap-1 text-xs text-destructive hover:text-destructive/80 transition-colors"
                >
                  <ShieldAlert className="h-3.5 w-3.5" />
                  Remove
                </button>
              )}
            </div>
          </div>
        </div>
      </article>
      )}

      {/* Comments */}
      <div className="mt-4 rounded-md border border-border bg-card p-4">
        <CommentSection postId={post.id} />
      </div>

      {/* Delete confirmation dialog */}
      <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete post</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this post? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowDeleteDialog(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDelete} disabled={isDeleting}>
              {isDeleting ? "Deleting..." : "Delete"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

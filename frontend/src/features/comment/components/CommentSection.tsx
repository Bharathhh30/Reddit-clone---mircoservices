import { useState } from "react"
import { Link } from "react-router-dom"
import { ArrowBigUp, ArrowBigDown, CornerDownRight, Pencil, Trash2, X, Check } from "lucide-react"
import { useAuthStore } from "@/store/authStore"
import { usePostDetailStore } from "@/store/postDetailStore"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog"

type CommentNode = {
  id: string
  content: string
  post_id: string
  author_id: string | null
  author_username: string | null
  author_avatar_url: string | null
  parent_id: string | null
  path: string
  depth: number
  vote_score: number
  is_deleted: boolean
  is_edited: boolean
  user_vote: number | null
  created_at: string
  replies: CommentNode[]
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
  return new Date(dateStr).toLocaleDateString()
}

/** Renders comment text with @mentions as clickable user links */
function CommentContent({ text }: { text: string }) {
  const parts = text.split(/(@\w+)/g)
  return (
    <p className="mt-1 text-sm text-foreground leading-relaxed whitespace-pre-line">
      {parts.map((part, i) =>
        /^@\w+$/.test(part) ? (
          <Link
            key={i}
            to={`/u/${part.slice(1)}`}
            className="text-primary font-medium hover:underline"
          >
            {part}
          </Link>
        ) : (
          <span key={i}>{part}</span>
        ),
      )}
    </p>
  )
}

function CommentItem({ comment, postId }: { comment: CommentNode; postId: string }) {
  const [showReply, setShowReply] = useState(false)
  const [replyText, setReplyText] = useState("")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [localScore, setLocalScore] = useState(comment.vote_score)
  const [localUserVote, setLocalUserVote] = useState<number | null>(comment.user_vote ?? null)
  const [isEditing, setIsEditing] = useState(false)
  const [editText, setEditText] = useState("")
  const [isSaving, setIsSaving] = useState(false)
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const { isAuthenticated, user: currentUser } = useAuthStore()
  const { addComment, vote, updateComment, deleteComment } = usePostDetailStore()

  const isOwnComment = currentUser && comment.author_id === currentUser.id

  async function handleReply() {
    if (!replyText.trim()) return
    setIsSubmitting(true)
    try {
      await addComment(postId, replyText.trim(), comment.id)
      setReplyText("")
      setShowReply(false)
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleVote(value: 1 | -1) {
    if (!isAuthenticated) return
    try {
      const result = await vote(comment.id, "comment", value)
      setLocalScore(result.vote_score)
      setLocalUserVote(result.vote?.value ?? null)
    } catch { /* ignore */ }
  }

  function startEditing() {
    setEditText(comment.content)
    setIsEditing(true)
  }

  async function handleSaveEdit() {
    if (!editText.trim()) return
    setIsSaving(true)
    try {
      await updateComment(comment.id, editText.trim())
      setIsEditing(false)
    } catch { /* ignore */ }
    finally { setIsSaving(false) }
  }

  async function handleDelete() {
    setIsDeleting(true)
    try {
      await deleteComment(comment.id)
      setShowDeleteDialog(false)
    } catch { /* ignore */ }
    finally { setIsDeleting(false) }
  }

  return (
    <div
      className="group"
      style={{ marginLeft: comment.depth > 0 ? `${Math.min(comment.depth, 8) * 16}px` : undefined }}
    >
      <div className={`flex gap-2 py-2 ${comment.depth > 0 ? "border-l-2 border-border pl-3" : ""}`}>
        {/* Vote column */}
        <div className="flex flex-col items-center gap-0.5 pt-0.5 shrink-0">
          <button
            onClick={() => handleVote(1)}
            className={`flex h-5 w-5 items-center justify-center rounded transition-colors ${localUserVote === 1 ? "text-upvote" : "text-muted-foreground hover:text-upvote"}`}
            aria-label="Upvote"
          >
            <ArrowBigUp className="h-4 w-4" />
          </button>
          <span className="text-xs font-mono font-semibold text-foreground min-w-[1ch] text-center">
            {localScore}
          </span>
          <button
            onClick={() => handleVote(-1)}
            className={`flex h-5 w-5 items-center justify-center rounded transition-colors ${localUserVote === -1 ? "text-downvote" : "text-muted-foreground hover:text-downvote"}`}
            aria-label="Downvote"
          >
            <ArrowBigDown className="h-4 w-4" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            {comment.author_id ? (
              <>
                {comment.author_avatar_url ? (
                  <img
                    src={comment.author_avatar_url}
                    alt={comment.author_username ?? ""}
                    className="h-5 w-5 rounded-full object-cover"
                  />
                ) : (
                  <div className="flex h-5 w-5 items-center justify-center rounded-full bg-secondary text-[10px] font-semibold text-foreground">
                    {(comment.author_username ?? "?")[0].toUpperCase()}
                  </div>
                )}
                <Link
                  to={`/u/${comment.author_username ?? comment.author_id}`}
                  className="font-medium text-foreground hover:underline"
                >
                  u/{comment.author_username ?? comment.author_id.slice(0, 8)}
                </Link>
              </>
            ) : (
              <span>[deleted]</span>
            )}
            <span className="mx-0.5">·</span>
            <span>{timeAgo(comment.created_at)}</span>
            {comment.is_edited && <span className="ml-1 italic">(edited)</span>}
          </div>

          {comment.is_deleted ? (
            <p className="mt-1 text-sm text-muted-foreground italic">[deleted]</p>
          ) : isEditing ? (
            <div className="mt-1 space-y-2">
              <Textarea
                value={editText}
                onChange={(e) => setEditText(e.target.value)}
                rows={3}
                className="text-sm"
              />
              <div className="flex gap-2">
                <Button size="sm" onClick={handleSaveEdit} disabled={isSaving || !editText.trim()}>
                  <Check className="h-3 w-3 mr-1" />
                  {isSaving ? "Saving..." : "Save"}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setIsEditing(false)}>
                  <X className="h-3 w-3 mr-1" />
                  Cancel
                </Button>
              </div>
            </div>
          ) : (
            <CommentContent text={comment.content} />
          )}

          {/* Actions */}
          {isAuthenticated && !comment.is_deleted && !isEditing && (
            <div className="mt-1 flex items-center gap-2">
              {comment.depth < 10 && (
                <button
                  onClick={() => setShowReply((s) => !s)}
                  className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors"
                >
                  <CornerDownRight className="h-3 w-3" />
                  Reply
                </button>
              )}
              {isOwnComment && (
                <>
                  <button
                    onClick={startEditing}
                    className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors"
                  >
                    <Pencil className="h-3 w-3" />
                    Edit
                  </button>
                  <button
                    onClick={() => setShowDeleteDialog(true)}
                    className="flex items-center gap-1 text-xs text-destructive hover:text-destructive/80 transition-colors"
                  >
                    <Trash2 className="h-3 w-3" />
                    Delete
                  </button>
                </>
              )}
            </div>
          )}

          {/* Reply form */}
          {showReply && (
            <div className="mt-2 space-y-2">
              <Textarea
                value={replyText}
                onChange={(e) => setReplyText(e.target.value)}
                placeholder="Write a reply..."
                rows={3}
                className="text-sm"
              />
              <div className="flex gap-2">
                <Button size="sm" onClick={handleReply} disabled={isSubmitting || !replyText.trim()}>
                  {isSubmitting ? "Replying..." : "Reply"}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setShowReply(false)}>
                  Cancel
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Nested replies */}
      {comment.replies.length > 0 && (
        <div>
          {comment.replies.map((reply) => (
            <CommentItem key={reply.id} comment={reply} postId={postId} />
          ))}
        </div>
      )}

      {/* Delete confirmation dialog */}
      <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete comment</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this comment? This action cannot be undone.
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

export function CommentSection({ postId }: { postId: string }) {
  const { comments, addComment } = usePostDetailStore()
  const { isAuthenticated } = useAuthStore()
  const [commentText, setCommentText] = useState("")
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit() {
    if (!commentText.trim()) return
    setIsSubmitting(true)
    try {
      await addComment(postId, commentText.trim())
      setCommentText("")
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="mt-4">
      {/* New comment input */}
      {isAuthenticated ? (
        <div className="space-y-2">
          <Textarea
            value={commentText}
            onChange={(e) => setCommentText(e.target.value)}
            placeholder="What are your thoughts?"
            rows={4}
          />
          <Button
            size="sm"
            onClick={handleSubmit}
            disabled={isSubmitting || !commentText.trim()}
          >
            {isSubmitting ? "Commenting..." : "Comment"}
          </Button>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">
          <Link to="/login" className="text-foreground underline">Log in</Link> to leave a comment.
        </p>
      )}

      {/* Comments tree */}
      <div className="mt-6 divide-y divide-border">
        {comments.length === 0 ? (
          <p className="py-6 text-center text-sm text-muted-foreground">No comments yet.</p>
        ) : (
          comments.map((comment) => (
            <CommentItem key={comment.id} comment={comment} postId={postId} />
          ))
        )}
      </div>
    </div>
  )
}

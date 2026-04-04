import { useEffect, useMemo } from "react"
import { useParams, Link } from "react-router-dom"
import { ArrowBigUp, ArrowBigDown, MessageSquare, ArrowLeft } from "lucide-react"
import { usePostDetailStore } from "@/store/postDetailStore"
import { useAuthStore } from "@/store/authStore"
import { useCommunityStore } from "@/store/communityStore"
import { CommentSection } from "@/features/comment/components/CommentSection"
import { Skeleton } from "@/components/ui/skeleton"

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
  const { post, isLoading, fetchPost, fetchComments, vote } = usePostDetailStore()
  const { isAuthenticated } = useAuthStore()
  const communities = useCommunityStore((s) => s.communities)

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

  async function handleVote(value: 1 | -1) {
    if (!isAuthenticated || !post) return
    try {
      await vote(post.id, "post", value)
    } catch { /* ignore */ }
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
      <article className="rounded-md border border-border bg-card">
        <div className="flex">
          {/* Vote column */}
          <div className="flex w-12 flex-col items-center gap-0.5 py-3 shrink-0">
            <button
              onClick={() => handleVote(1)}
              className="flex h-7 w-7 items-center justify-center rounded text-muted-foreground hover:text-upvote hover:bg-upvote/10 transition-colors"
              aria-label="Upvote"
            >
              <ArrowBigUp className="h-5 w-5" />
            </button>
            <span className="text-sm font-mono font-semibold text-foreground min-w-[1ch] text-center">
              {post.vote_score}
            </span>
            <button
              onClick={() => handleVote(-1)}
              className="flex h-7 w-7 items-center justify-center rounded text-muted-foreground hover:text-downvote hover:bg-downvote/10 transition-colors"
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
            <h1 className="mt-2 text-lg font-bold text-foreground leading-snug">
              {post.title}
            </h1>

            {/* Body */}
            {post.body && post.post_type === "text" && (
              <p className="mt-3 text-sm text-foreground leading-relaxed whitespace-pre-line">
                {post.body}
              </p>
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

            {/* Actions */}
            <div className="mt-4 flex items-center gap-3 border-t border-border pt-3">
              <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                <MessageSquare className="h-3.5 w-3.5" />
                <span>{post.comment_count} comments</span>
              </div>
            </div>
          </div>
        </div>
      </article>

      {/* Comments */}
      <div className="mt-4 rounded-md border border-border bg-card p-4">
        <CommentSection postId={post.id} />
      </div>
    </div>
  )
}

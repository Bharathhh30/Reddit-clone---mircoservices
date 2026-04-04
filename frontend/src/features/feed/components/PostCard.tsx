import { useState } from "react"
import { Link } from "react-router-dom"
import { ArrowBigUp, ArrowBigDown, MessageSquare } from "lucide-react"
import type { Post } from "@/types"
import { useAuthStore } from "@/store/authStore"
import api from "@/lib/axios"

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

function UserAvatar({ username, avatarUrl }: { username: string | null; avatarUrl?: string | null }) {
  const letter = (username ?? "?")[0].toUpperCase()

  if (avatarUrl) {
    return (
      <img
        src={avatarUrl}
        alt={username ?? "user"}
        className="h-8 w-8 rounded-full object-cover"
      />
    )
  }

  return (
    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-semibold select-none">
      {letter}
    </div>
  )
}

type PostCardProps = {
  post: Post
  communityName?: string
}

export function PostCard({ post, communityName }: PostCardProps) {
  const { isAuthenticated, user: currentUser } = useAuthStore()
  const [score, setScore] = useState(post.vote_score)

  // Use live avatar from authStore if this post belongs to the current user
  const isOwnPost = currentUser && post.author_id === currentUser.id
  const displayAvatar = isOwnPost ? currentUser.avatar_url : post.author_avatar_url

  async function handleVote(value: 1 | -1) {
    if (!isAuthenticated) return
    try {
      const { data } = await api.post("/votes/", {
        target_id: post.id,
        target_type: "post",
        value,
      })
      setScore(data.vote_score)
    } catch { /* ignore */ }
  }

  return (
    <article className="group border border-border rounded-md bg-card hover:border-muted-foreground/30 transition-colors">
      <div className="flex">
        {/* Avatar column */}
        <div className="flex w-12 flex-col items-center pt-3 shrink-0">
          <Link to={post.author_username ? `/u/${post.author_username}` : "#"}>
            <UserAvatar username={post.author_username} avatarUrl={displayAvatar} />
          </Link>
        </div>

        {/* Content */}
        <div className="flex-1 py-2 pr-3">
          {/* Meta line */}
          <div className="flex items-center gap-1 text-xs text-muted-foreground">
            {communityName && (
              <>
                <Link
                  to={`/r/${communityName}`}
                  className="font-semibold text-foreground hover:underline"
                >
                  r/{communityName}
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
          <Link to={`/post/${post.id}`}>
            <h3 className="mt-1 text-sm font-semibold text-foreground leading-snug">
              {post.title}
            </h3>
          </Link>

          {/* Body preview */}
          {post.body && post.post_type === "text" && (
            <p className="mt-1 text-sm text-muted-foreground line-clamp-3 leading-relaxed">
              {post.body}
            </p>
          )}

          {/* Link preview */}
          {post.link_url && post.post_type === "link" && (
            <a
              href={post.link_url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-1 inline-block text-xs text-blue-400 hover:underline truncate max-w-xs"
            >
              {post.link_url}
            </a>
          )}

          {/* Image preview */}
          {post.media_url && post.post_type === "image" && (
            <div className="mt-2 overflow-hidden rounded-md border border-border">
              <img
                src={post.media_url}
                alt={post.title}
                className="max-h-80 w-full object-cover"
                loading="lazy"
              />
            </div>
          )}

          {/* Actions bar */}
          <div className="mt-2 flex items-center gap-3">
            <div className="flex items-center gap-1 rounded px-2 py-1 text-xs text-muted-foreground">
              <button
                onClick={() => void handleVote(1)}
                className="flex h-5 w-5 items-center justify-center rounded hover:text-upvote hover:bg-upvote/10 transition-colors"
                aria-label="Upvote"
              >
                <ArrowBigUp className="h-4 w-4" />
              </button>
              <span className="font-mono font-semibold text-foreground min-w-[1ch] text-center">
                {score}
              </span>
              <button
                onClick={() => void handleVote(-1)}
                className="flex h-5 w-5 items-center justify-center rounded hover:text-downvote hover:bg-downvote/10 transition-colors"
                aria-label="Downvote"
              >
                <ArrowBigDown className="h-4 w-4" />
              </button>
            </div>
            <Link
              to={`/post/${post.id}`}
              className="flex items-center gap-1.5 rounded px-2 py-1 text-xs text-muted-foreground hover:bg-secondary hover:text-foreground transition-colors"
            >
              <MessageSquare className="h-3.5 w-3.5" />
              <span>{post.comment_count} comments</span>
            </Link>
          </div>
        </div>
      </div>
    </article>
  )
}

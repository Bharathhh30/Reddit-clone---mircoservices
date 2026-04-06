import { useState, useEffect } from "react"
import { useParams, Link } from "react-router-dom"
import { Tag as TagIcon, Loader2 } from "lucide-react"
import type { Post } from "@/types"
import { PostCard } from "@/features/feed/components/PostCard"
import api from "@/lib/axios"

export function TagPage() {
  const { tagName } = useParams<{ tagName: string }>()
  const [posts, setPosts] = useState<Post[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    if (!tagName) return
    setIsLoading(true)
    api
      .get(`/posts/tag/${encodeURIComponent(tagName)}`)
      .then(({ data }) => setPosts(data))
      .catch(() => setPosts([]))
      .finally(() => setIsLoading(false))
  }, [tagName])

  return (
    <div className="max-w-2xl mx-auto">
      <div className="flex items-center gap-2 mb-4">
        <TagIcon className="h-5 w-5 text-primary" />
        <h1 className="text-lg font-semibold text-foreground">
          Posts tagged with <span className="text-primary">#{tagName}</span>
        </h1>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        </div>
      ) : posts.length === 0 ? (
        <div className="py-12 text-center text-muted-foreground">
          <p>No posts found with this tag.</p>
          <Link to="/" className="mt-2 inline-block text-primary hover:underline">
            Back to feed
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {posts.map((post) => (
            <PostCard key={post.id} post={post} />
          ))}
        </div>
      )}
    </div>
  )
}

import { create } from "zustand"
import type { Post } from "@/types"
import api from "@/lib/axios"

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
  created_at: string
  replies: CommentNode[]
}

type PostDetailState = {
  post: Post | null
  comments: CommentNode[]
  isLoading: boolean
  fetchPost: (postId: string) => Promise<void>
  fetchComments: (postId: string) => Promise<void>
  addComment: (postId: string, content: string, parentId?: string) => Promise<void>
  vote: (targetId: string, targetType: "post" | "comment", value: 1 | -1) => Promise<{
    action: string
    vote_score: number
  }>
}

export const usePostDetailStore = create<PostDetailState>((set, get) => ({
  post: null,
  comments: [],
  isLoading: false,

  fetchPost: async (postId) => {
    set({ isLoading: true })
    try {
      const { data } = await api.get(`/posts/${postId}`)
      set({ post: data })
    } finally {
      set({ isLoading: false })
    }
  },

  fetchComments: async (postId) => {
    try {
      const { data } = await api.get(`/comments/post/${postId}`)
      set({ comments: data })
    } catch {
      set({ comments: [] })
    }
  },

  addComment: async (postId, content, parentId) => {
    const payload: Record<string, unknown> = { content, post_id: postId }
    if (parentId) payload.parent_id = parentId
    await api.post("/comments/", payload)
    // Refresh comments and post (comment_count updates)
    const { fetchComments, fetchPost } = get()
    await Promise.all([fetchComments(postId), fetchPost(postId)])
  },

  vote: async (targetId, targetType, value) => {
    const { data } = await api.post("/votes/", {
      target_id: targetId,
      target_type: targetType,
      value,
    })
    // Update local post score if voting on the post
    if (targetType === "post") {
      set((s) => ({
        post: s.post ? { ...s.post, vote_score: data.vote_score } : null,
      }))
    }
    return data
  },
}))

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
  user_vote: number | null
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
  updateComment: (commentId: string, content: string) => Promise<void>
  deleteComment: (commentId: string) => Promise<void>
  updatePost: (postId: string, data: { title?: string; body?: string }) => Promise<void>
  deletePost: (postId: string) => Promise<void>
  removePost: (postId: string) => Promise<void>
  restorePost: (postId: string) => Promise<void>
  vote: (targetId: string, targetType: "post" | "comment", value: 1 | -1) => Promise<{
    action: string
    vote_score: number
    vote: { value: number } | null
  }>
  updateVoteScoreWs: (targetId: string, targetType: "post" | "comment", value: number, action: string) => void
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

  updateComment: async (commentId, content) => {
    await api.put(`/comments/${commentId}`, { content })
    const post = get().post
    if (post) {
      const { fetchComments } = get()
      await fetchComments(post.id)
    }
  },

  deleteComment: async (commentId) => {
    await api.delete(`/comments/${commentId}`)
    const post = get().post
    if (post) {
      const { fetchComments, fetchPost } = get()
      await Promise.all([fetchComments(post.id), fetchPost(post.id)])
    }
  },

  updatePost: async (postId, data) => {
    const { data: updated } = await api.put(`/posts/${postId}`, data)
    set({ post: updated })
  },

  deletePost: async (postId) => {
    await api.delete(`/posts/${postId}`)
    const { fetchPost } = get()
    await fetchPost(postId)
  },

  removePost: async (postId) => {
    const { data: updated } = await api.post(`/posts/${postId}/remove`)
    set({ post: updated })
  },

  restorePost: async (postId) => {
    const { data: updated } = await api.post(`/posts/${postId}/restore`)
    set({ post: updated })
  },

  vote: async (targetId, targetType, value) => {
    const { data } = await api.post("/votes/", {
      target_id: targetId,
      target_type: targetType,
      value,
    })
    // Update local post score + user_vote if voting on the post
    if (targetType === "post") {
      set((s) => ({
        post: s.post ? { ...s.post, vote_score: data.vote_score, user_vote: data.vote?.value ?? null } : null,
      }))
    }
    return data
  },

  updateVoteScoreWs: (targetId, targetType, value, action) => {
    if (targetType === "post") {
      set((s) => {
        if (!s.post || s.post.id !== targetId) return s
        let delta = value
        if (action === "removed") delta = -value
        else if (action === "flipped") delta = 2 * value
        return { post: { ...s.post, vote_score: s.post.vote_score + delta } }
      })
    } else {
      set((s) => ({
        comments: updateCommentScore(s.comments, targetId, value, action),
      }))
    }
  },
}))

function updateCommentScore(
  comments: CommentNode[],
  targetId: string,
  value: number,
  action: string,
): CommentNode[] {
  return comments.map((c) => {
    let delta = value
    if (action === "removed") delta = -value
    else if (action === "flipped") delta = 2 * value
    if (c.id === targetId) {
      return { ...c, vote_score: c.vote_score + delta, replies: updateCommentScore(c.replies, targetId, value, action) }
    }
    return { ...c, replies: updateCommentScore(c.replies, targetId, value, action) }
  })
}

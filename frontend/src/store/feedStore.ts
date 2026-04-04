import { create } from "zustand"
import type { Post } from "@/types"
import api from "@/lib/axios"

export type FeedSort = "hot" | "new" | "top"

const PAGE_SIZE = 20

type FeedState = {
  posts: Post[]
  isLoading: boolean
  isLoadingMore: boolean
  hasMore: boolean
  sort: FeedSort
  offset: number
  setSort: (sort: FeedSort) => void
  fetchFeed: () => Promise<void>
  loadMore: () => Promise<void>
  fetchCommunityPosts: (communityId: string) => Promise<void>
  updateAuthorAvatar: (authorId: string, avatarUrl: string | null) => void
}

export const useFeedStore = create<FeedState>((set, get) => ({
  posts: [],
  isLoading: false,
  isLoadingMore: false,
  hasMore: true,
  sort: "hot",
  offset: 0,

  setSort: (sort) => {
    set({ sort, posts: [], offset: 0, hasMore: true })
    get().fetchFeed()
  },

  fetchFeed: async () => {
    const { sort } = get()
    set({ isLoading: true, offset: 0, hasMore: true })
    try {
      const { data } = await api.get("/feed", {
        params: { sort, limit: PAGE_SIZE, offset: 0 },
      })
      set({ posts: data, offset: data.length, hasMore: data.length >= PAGE_SIZE })
    } finally {
      set({ isLoading: false })
    }
  },

  loadMore: async () => {
    const { sort, offset, hasMore, isLoadingMore } = get()
    if (!hasMore || isLoadingMore) return
    set({ isLoadingMore: true })
    try {
      const { data } = await api.get("/feed", {
        params: { sort, limit: PAGE_SIZE, offset },
      })
      set((s) => ({
        posts: [...s.posts, ...data],
        offset: s.offset + data.length,
        hasMore: data.length >= PAGE_SIZE,
      }))
    } finally {
      set({ isLoadingMore: false })
    }
  },

  fetchCommunityPosts: async (communityId) => {
    set({ isLoading: true })
    try {
      const { data } = await api.get(`/posts/community/${communityId}`)
      set({ posts: data })
    } finally {
      set({ isLoading: false })
    }
  },

  updateAuthorAvatar: (authorId, avatarUrl) => {
    set((s) => ({
      posts: s.posts.map((p) =>
        p.author_id === authorId ? { ...p, author_avatar_url: avatarUrl } : p,
      ),
    }))
  },
}))

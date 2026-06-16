import { create } from "zustand"
import type { Post } from "@/types"
import api from "@/lib/axios"

export type FeedSort = "hot" | "new" | "top"
export type FeedFilter = "all" | "joined"

const PAGE_SIZE = 20

type FeedState = {
  posts: Post[]
  isLoading: boolean
  isLoadingMore: boolean
  hasMore: boolean
  sort: FeedSort
  filter: FeedFilter
  offset: number
  newPostsAvailable: boolean
  setSort: (sort: FeedSort) => void
  setFilter: (filter: FeedFilter) => void
  fetchFeed: () => Promise<void>
  loadMore: () => Promise<void>
  fetchCommunityPosts: (communityId: string, sort?: FeedSort) => Promise<void>
  loadMoreCommunityPosts: (communityId: string, sort?: FeedSort) => Promise<void>
  removePost: (postId: string) => void
  updateAuthorAvatar: (authorId: string, avatarUrl: string | null) => void
  setNewPostsAvailable: (v: boolean) => void
}

export const useFeedStore = create<FeedState>((set, get) => ({
  posts: [],
  isLoading: false,
  isLoadingMore: false,
  hasMore: true,
  sort: "hot",
  filter: "all",
  offset: 0,
  newPostsAvailable: false,

  setSort: (sort) => {
    set({ sort, posts: [], offset: 0, hasMore: true, newPostsAvailable: false })
    get().fetchFeed()
  },

  setFilter: (filter) => {
    set({ filter, posts: [], offset: 0, hasMore: true, newPostsAvailable: false })
    get().fetchFeed()
  },

  fetchFeed: async () => {
    const { sort, filter } = get()
    set({ isLoading: true, offset: 0, hasMore: true })
    try {
      const { data } = await api.get("/feed", {
        params: { sort, filter, limit: PAGE_SIZE, offset: 0 },
      })
      set({ posts: data, offset: data.length, hasMore: data.length >= PAGE_SIZE })
    } finally {
      set({ isLoading: false })
    }
  },

  loadMore: async () => {
    const { sort, filter, offset, hasMore, isLoadingMore } = get()
    if (!hasMore || isLoadingMore) return
    set({ isLoadingMore: true })
    try {
      const { data } = await api.get("/feed", {
        params: { sort, filter, limit: PAGE_SIZE, offset },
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

  fetchCommunityPosts: async (communityId, sort) => {
    const s = sort ?? get().sort
    set({ isLoading: true, offset: 0, hasMore: true })
    try {
      const { data } = await api.get(`/posts/community/${communityId}`, {
        params: { sort: s, limit: PAGE_SIZE, skip: 0 },
      })
      set({ posts: data, offset: data.length, hasMore: data.length >= PAGE_SIZE })
    } finally {
      set({ isLoading: false })
    }
  },

  loadMoreCommunityPosts: async (communityId, sort) => {
    const { offset, hasMore, isLoadingMore } = get()
    if (!hasMore || isLoadingMore) return
    const s = sort ?? get().sort
    set({ isLoadingMore: true })
    try {
      const { data } = await api.get(`/posts/community/${communityId}`, {
        params: { sort: s, limit: PAGE_SIZE, skip: offset },
      })
      set((prev) => ({
        posts: [...prev.posts, ...data],
        offset: prev.offset + data.length,
        hasMore: data.length >= PAGE_SIZE,
      }))
    } finally {
      set({ isLoadingMore: false })
    }
  },

  removePost: (postId) => {
    set((s) => ({ posts: s.posts.filter((p) => p.id !== postId) }))
  },

  updateAuthorAvatar: (authorId, avatarUrl) => {
    set((s) => ({
      posts: s.posts.map((p) =>
        p.author_id === authorId ? { ...p, author_avatar_url: avatarUrl } : p,
      ),
    }))
  },

  setNewPostsAvailable: (v) => set({ newPostsAvailable: v }),
}))

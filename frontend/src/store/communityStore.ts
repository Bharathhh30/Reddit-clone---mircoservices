import { create } from "zustand"
import type { Community, CommunityMember } from "@/types"
import api from "@/lib/axios"

type CommunityState = {
  communities: Community[]
  current: Community | null
  isMember: boolean
  isPending: boolean
  isBanned: boolean
  isRemoved: boolean
  myRole: "creator" | "moderator" | "member" | null
  members: CommunityMember[]
  isListLoading: boolean
  isCurrentLoading: boolean
  fetchCommunities: () => Promise<void>
  fetchBySlug: (slug: string) => Promise<void>
  checkMembership: (communityId: string, userId: string) => Promise<void>
  checkBanStatus: (communityId: string, userId: string) => Promise<boolean>
  joinCommunity: (communityId: string) => Promise<void>
  leaveCommunity: (communityId: string) => Promise<void>
  fetchMembers: (communityId: string) => Promise<void>
  updateCommunity: (communityId: string, data: { description?: string; rules?: string; community_type?: string }) => Promise<void>
}

export const useCommunityStore = create<CommunityState>((set) => ({
  communities: [],
  current: null,
  isMember: false,
  isPending: false,
  isBanned: false,
  isRemoved: false,
  myRole: null,
  members: [],
  isListLoading: false,
  isCurrentLoading: false,

  fetchCommunities: async () => {
    set({ isListLoading: true })
    try {
      const { data } = await api.get("/communities")
      set({ communities: data })
    } finally {
      set({ isListLoading: false })
    }
  },

  fetchBySlug: async (slug) => {
    set({ isCurrentLoading: true, current: null, isMember: false, isPending: false, isBanned: false, isRemoved: false, myRole: null, members: [] })
    try {
      const { data } = await api.get(`/communities/${slug}`)
      set({ current: data })
    } finally {
      set({ isCurrentLoading: false })
    }
  },

  checkMembership: async (communityId, userId) => {
    try {
      const { data } = await api.get(`/communities/${communityId}/members/${userId}`)
      if (data && data.status === "pending") {
        set({ isMember: false, isPending: true, isBanned: false, isRemoved: false, myRole: null })
      } else if (data) {
        set({ isMember: true, isPending: false, isBanned: false, isRemoved: false, myRole: data.role })
      } else {
        // Not a member — check if banned/removed
        try {
          const { data: banData } = await api.get(`/communities/${communityId}/members/${userId}/ban`)
          set({ isMember: false, isPending: false, isBanned: banData.is_banned && !banData.is_removed, isRemoved: banData.is_removed, myRole: null })
        } catch {
          set({ isMember: false, isPending: false, isBanned: false, isRemoved: false, myRole: null })
        }
      }
    } catch {
      set({ isMember: false, isPending: false, isBanned: false, isRemoved: false, myRole: null })
    }
  },

  checkBanStatus: async (communityId, userId) => {
    try {
      const { data } = await api.get(`/communities/${communityId}/members/${userId}/ban`)
      return data.is_banned as boolean
    } catch {
      return false
    }
  },

  joinCommunity: async (communityId) => {
    const { data } = await api.post(`/communities/${communityId}/join`)
    const community = useCommunityStore.getState().current
    if (community?.community_type === "private") {
      set({ isPending: true, current: data })
    } else {
      set({ isMember: true, current: data })
    }
  },

  leaveCommunity: async (communityId) => {
    const { data } = await api.delete(`/communities/${communityId}/leave`)
    set({ isMember: false, isPending: false, isBanned: false, isRemoved: false, current: data, members: [] })
  },

  fetchMembers: async (communityId) => {
    try {
      const { data } = await api.get(`/communities/${communityId}/members`)
      set({ members: data })
    } catch {
      set({ members: [] })
    }
  },

  updateCommunity: async (communityId, data) => {
    const { data: updated } = await api.put(`/communities/${communityId}`, data)
    set({ current: updated })
  },
}))

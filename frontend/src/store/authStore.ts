import { create } from "zustand"
import type { User } from "@/types"
import api from "@/lib/axios"
import { useFeedStore } from "@/store/feedStore"

type AuthState = {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (username: string, name: string, email: string, password: string) => Promise<void>
  logout: () => void
  fetchMe: () => Promise<void>
  updateProfile: (data: { name?: string; about?: string; avatar_url?: string }) => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: !!localStorage.getItem("access_token"),
  isLoading: false,

  login: async (email, password) => {
    set({ isLoading: true })
    try {
      const { data } = await api.post("/auth/login", { email, password })
      localStorage.setItem("access_token", data.access_token)
      localStorage.setItem("refresh_token", data.refresh_token)
      set({ isAuthenticated: true })

      const { data: user } = await api.get("/users/me")
      set({ user })
    } finally {
      set({ isLoading: false })
    }
  },

  register: async (username, name, email, password) => {
    set({ isLoading: true })
    try {
      await api.post("/auth/register", { username, name, email, password })
    } finally {
      set({ isLoading: false })
    }
  },

  logout: () => {
    const refreshToken = localStorage.getItem("refresh_token")
    if (refreshToken) {
      api.post("/auth/logout", { refresh_token: refreshToken }).catch(() => {})
    }
    localStorage.removeItem("access_token")
    localStorage.removeItem("refresh_token")
    set({ user: null, isAuthenticated: false })
  },

  fetchMe: async () => {
    try {
      const { data } = await api.get("/users/me")
      set({ user: data, isAuthenticated: true })
    } catch {
      set({ user: null, isAuthenticated: false })
      localStorage.removeItem("access_token")
      localStorage.removeItem("refresh_token")
    }
  },

  updateProfile: async (data) => {
    const { data: updated } = await api.put("/users/me", data)
    set({ user: updated })
    // Update avatar on all feed posts by this user in real-time
    if (data.avatar_url !== undefined) {
      useFeedStore.getState().updateAuthorAvatar(updated.id, updated.avatar_url)
    }
    // Force token refresh so JWT gets updated claims (avatar_url, name, etc.)
    // Small delay to let RabbitMQ propagate user.updated to auth service
    const refreshToken = localStorage.getItem("refresh_token")
    if (refreshToken) {
      try {
        await new Promise((r) => setTimeout(r, 500))
        const { data: tokens } = await api.post("/auth/refresh", { refresh_token: refreshToken })
        localStorage.setItem("access_token", tokens.access_token)
        localStorage.setItem("refresh_token", tokens.refresh_token)
      } catch {
        // Non-critical — token will refresh naturally later
      }
    }
  },
}))

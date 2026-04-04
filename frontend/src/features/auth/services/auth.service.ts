import api from "@/lib/axios"
import type { AuthTokens, User } from "@/types"

export const authService = {
  login: async (email: string, password: string): Promise<AuthTokens> => {
    const { data } = await api.post<AuthTokens>("/auth/login", { email, password })
    return data
  },

  register: async (username: string, name: string, email: string, password: string): Promise<User> => {
    const { data } = await api.post<User>("/auth/register", { username, name, email, password })
    return data
  },

  logout: async (refreshToken: string): Promise<void> => {
    await api.post("/auth/logout", { refresh_token: refreshToken })
  },

  refresh: async (refreshToken: string): Promise<AuthTokens> => {
    const { data } = await api.post<AuthTokens>("/auth/refresh", { refresh_token: refreshToken })
    return data
  },
}

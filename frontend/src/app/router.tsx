import { BrowserRouter, Routes, Route } from "react-router-dom"
import { RootLayout } from "./layout"
import { LoginForm } from "@/features/auth/components/LoginForm"
import { RegisterForm } from "@/features/auth/components/RegisterForm"
import { ForgotPasswordForm } from "@/features/auth/components/ForgotPasswordForm"
import { ResetPasswordForm } from "@/features/auth/components/ResetPasswordForm"
import { FeedPage } from "@/features/feed/components/FeedPage"
import { CreatePostPage } from "@/features/post/components/CreatePostPage"
import { PostDetailPage } from "@/features/post/components/PostDetailPage"
import { CommunityPage } from "@/features/community/components/CommunityPage"
import { UserProfilePage } from "@/features/user/components/UserProfilePage"
import { SearchPage } from "@/features/search/components/SearchPage"
import { NotificationsPage } from "@/features/notifications/components/NotificationsPage"
import { CreateCommunityPage } from "@/features/community/components/CreateCommunityPage"
import { DashboardPage } from "@/features/dashboard/components/DashboardPage"
import { SettingsPage } from "@/features/settings/components/SettingsPage"
import { TagPage } from "@/features/tag/components/TagPage"

export function Router() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<RootLayout />}>
          <Route path="/" element={<FeedPage />} />
          <Route path="/login" element={<LoginForm />} />
          <Route path="/register" element={<RegisterForm />} />
          <Route path="/forgot-password" element={<ForgotPasswordForm />} />
          <Route path="/reset-password" element={<ResetPasswordForm />} />
          <Route path="/submit" element={<CreatePostPage />} />
          <Route path="/post/:id" element={<PostDetailPage />} />
          <Route path="/r/:slug" element={<CommunityPage />} />
          <Route path="/u/:username" element={<UserProfilePage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/create-community" element={<CreateCommunityPage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/tag/:tagName" element={<TagPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export type User = {
  id: string
  username: string
  email?: string
  name: string | null
  about: string | null
  avatar_url: string | null
  karma: number
  created_at: string
}

export type AuthTokens = {
  access_token: string
  refresh_token: string
  token_type: string
}

export type Community = {
  id: string
  title: string
  slug: string
  description: string | null
  rules: string | null
  creator_id: string
  avatar_url: string | null
  community_type: "public" | "private"
  karma_threshold: number
  member_count: number
  post_count: number
  health_score: number | null
  is_active: boolean
  created_at: string
}

export type Post = {
  id: string
  title: string
  body: string | null
  media_url: string | null
  link_url: string | null
  post_type: "text" | "image" | "link"
  community_id: string
  author_id: string
  author_username: string | null
  author_avatar_url: string | null
  vote_score: number
  comment_count: number
  is_deleted: boolean
  is_removed: boolean
  user_vote: number | null
  tags: string[]
  created_at: string
  updated_at: string
}

export type Comment = {
  id: string
  body: string
  post_id: string
  author_id: string
  parent_id: string | null
  vote_score: number
  created_at: string
  updated_at: string
}

export type Vote = {
  id: string
  user_id: string
  post_id: string | null
  comment_id: string | null
  value: 1 | -1
}

export type Notification = {
  id: string
  notification_type: string
  actor_id: string
  actor_username: string | null
  target_id: string | null
  target_type: string | null
  post_id: string | null
  extra_data: Record<string, string> | null
  is_read: boolean
  created_at: string
}

export type CommunityMember = {
  id: string
  user_id: string
  community_id: string
  role: "creator" | "moderator" | "member"
  status: "active" | "pending"
  username: string | null
  avatar_url: string | null
  joined_at: string
}

export type SearchResponse = {
  posts: PostSearchResult[]
  communities: CommunitySearchResult[]
  comments: CommentSearchResult[]
  people: UserSearchResult[]
}

export type PostSearchResult = {
  post_id: string
  title: string
  body: string | null
  post_type: string
  author_id: string
  community_id: string
  created_at: string
}

export type CommunitySearchResult = {
  community_id: string
  name: string
  slug: string
  description: string | null
  community_type: string
  creator_id: string
  created_at: string
}

export type CommentSearchResult = {
  comment_id: string
  body: string
  post_id: string
  post_title: string
  author_id: string
  community_id: string
  created_at: string
}

export type UserSearchResult = {
  user_id: string
  username: string
  name: string | null
  avatar_url: string | null
  about: string | null
  karma: number
  created_at: string
}

export type ApiError = {
  detail: string | { msg: string; type: string }[]
}

export type MeDashboard = {
  user_id: string
  username: string
  karma: number
  total_posts: number
  total_comments: number
  communities_joined: number
}

export type AdminDashboard = {
  total_users: number
  new_users_this_week: number
  total_communities: number
  total_posts: number
  total_comments: number
}

export type BannedUserInfo = {
  user_id: string
  username: string | null
  banned_by: string
  reason: string | null
  banned_until: string
}

export type ModeratorDashboard = {
  community_id: string
  member_count: number
  post_count: number
  comment_count: number
  recent_posts: PostSearchResult[]
  banned_users: BannedUserInfo[]
}

import { useState } from "react"
import { useNavigate, useSearchParams } from "react-router-dom"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { z } from "zod"
import { useCommunityStore } from "@/store/communityStore"
import { useAuthStore } from "@/store/authStore"
import { useEffect } from "react"
import api from "@/lib/axios"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"

const tabs = ["text", "image", "link"] as const
type PostTab = (typeof tabs)[number]

const postSchema = z.object({
  title: z.string().min(1, "Title is required").max(300),
  body: z.string().optional(),
  media_url: z.string().url("Must be a valid URL").optional().or(z.literal("")),
  link_url: z.string().url("Must be a valid URL").optional().or(z.literal("")),
  community_id: z.string().uuid("Select a community"),
})

type PostForm = z.infer<typeof postSchema>

export function CreatePostPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { isAuthenticated, user } = useAuthStore()
  const { communities, fetchCommunities, checkBanStatus } = useCommunityStore()
  const [activeTab, setActiveTab] = useState<PostTab>("text")
  const [error, setError] = useState("")
  const [selectedCommunitySlug, setSelectedCommunitySlug] = useState("")
  const [isBannedFromSelected, setIsBannedFromSelected] = useState(false)

  const preselectedCommunityId = searchParams.get("community") ?? ""

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<PostForm>({
    resolver: zodResolver(postSchema),
    defaultValues: { title: "", body: "", media_url: "", link_url: "", community_id: preselectedCommunityId },
  })

  useEffect(() => {
    fetchCommunities()
  }, [fetchCommunities])

  // Auto-select community from URL query param
  useEffect(() => {
    if (preselectedCommunityId && communities.length > 0) {
      const found = communities.find((c) => c.id === preselectedCommunityId)
      if (found) {
        setValue("community_id", found.id)
        setSelectedCommunitySlug(found.slug)
        if (user?.id) {
          void checkBanStatus(found.id, user.id).then(setIsBannedFromSelected)
        }
      }
    }
  }, [preselectedCommunityId, communities, setValue, user?.id, checkBanStatus])

  useEffect(() => {
    if (!isAuthenticated) navigate("/login")
  }, [isAuthenticated, navigate])

  async function onSubmit(data: PostForm) {
    setError("")
    try {
      const payload: Record<string, unknown> = {
        title: data.title,
        community_id: data.community_id,
      }

      if (activeTab === "text" && data.body) payload.body = data.body
      if (activeTab === "image" && data.media_url) payload.media_url = data.media_url
      if (activeTab === "link" && data.link_url) payload.link_url = data.link_url

      const { data: post } = await api.post("/posts/", payload)
      navigate(`/post/${post.id}`)
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to create post"
      setError(msg)
    }
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-lg font-semibold text-foreground">Create a post</h1>

      {/* Community selector */}
      <div className="mt-4">
        <Select
          value={selectedCommunitySlug ? communities.find((c) => c.slug === selectedCommunitySlug)?.id : undefined}
          onValueChange={(v) => {
            setValue("community_id", v as string)
            const found = communities.find((c) => c.id === v)
            if (found) setSelectedCommunitySlug(found.slug)
            setIsBannedFromSelected(false)
            if (user?.id) {
              void checkBanStatus(v as string, user.id).then(setIsBannedFromSelected)
            }
          }}
        >
          <SelectTrigger className="w-64">
            <SelectValue placeholder="Choose a community">
              {selectedCommunitySlug ? `r/${selectedCommunitySlug}` : undefined}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            {communities.map((c) => (
              <SelectItem key={c.id} value={c.id}>
                r/{c.slug}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {errors.community_id && (
          <p className="mt-1 text-xs text-destructive">{errors.community_id.message}</p>
        )}
        {isBannedFromSelected && (
          <div className="mt-2 rounded-md border border-destructive/30 bg-destructive/5 p-3">
            <p className="text-sm font-medium text-destructive">You are banned from this community. You cannot create posts here.</p>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="mt-4 flex border-b border-border">
        {tabs.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 text-sm font-medium capitalize transition-colors ${
              activeTab === tab
                ? "border-b-2 border-foreground text-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="mt-4 space-y-4">
        {/* Title */}
        <div>
          <Label htmlFor="title">Title</Label>
          <Input
            id="title"
            placeholder="An interesting title"
            {...register("title")}
            className="mt-1"
          />
          {errors.title && (
            <p className="mt-1 text-xs text-destructive">{errors.title.message}</p>
          )}
        </div>

        {/* Tab-specific field */}
        {activeTab === "text" && (
          <div>
            <Label htmlFor="body">Body</Label>
            <Textarea
              id="body"
              placeholder="(optional) Write something..."
              rows={6}
              {...register("body")}
              className="mt-1"
            />
          </div>
        )}

        {activeTab === "image" && (
          <div>
            <Label htmlFor="media_url">Image URL</Label>
            <Input
              id="media_url"
              placeholder="https://..."
              {...register("media_url")}
              className="mt-1"
            />
            {errors.media_url && (
              <p className="mt-1 text-xs text-destructive">{errors.media_url.message}</p>
            )}
          </div>
        )}

        {activeTab === "link" && (
          <div>
            <Label htmlFor="link_url">Link URL</Label>
            <Input
              id="link_url"
              placeholder="https://..."
              {...register("link_url")}
              className="mt-1"
            />
            {errors.link_url && (
              <p className="mt-1 text-xs text-destructive">{errors.link_url.message}</p>
            )}
          </div>
        )}

        {error && (
          <p className="text-sm text-destructive">{error}</p>
        )}

        <Button type="submit" disabled={isSubmitting || isBannedFromSelected}>
          {isSubmitting ? "Posting..." : "Post"}
        </Button>
      </form>
    </div>
  )
}

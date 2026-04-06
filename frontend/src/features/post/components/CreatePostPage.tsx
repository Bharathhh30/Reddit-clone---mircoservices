import { useState, useRef } from "react"
import { useNavigate, useSearchParams } from "react-router-dom"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { z } from "zod"
import { ImagePlus, X } from "lucide-react"
import { useCommunityStore } from "@/store/communityStore"
import { useAuthStore } from "@/store/authStore"
import { useEffect } from "react"
import api from "@/lib/axios"
import { uploadToCloudinary } from "@/lib/cloudinary"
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

  // Image upload state
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [imageFile, setImageFile] = useState<File | null>(null)
  const [imagePreview, setImagePreview] = useState<string | null>(null)
  const [isUploading, setIsUploading] = useState(false)

  const preselectedCommunityId = searchParams.get("community") ?? ""

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<PostForm>({
    resolver: zodResolver(postSchema),
    defaultValues: { title: "", body: "", link_url: "", community_id: preselectedCommunityId },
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

  function handleFileSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith("image/")) {
      setError("Please select an image file")
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setError("Image must be under 10 MB")
      return
    }
    setImageFile(file)
    setImagePreview(URL.createObjectURL(file))
    setError("")
  }

  function clearImage() {
    setImageFile(null)
    if (imagePreview) URL.revokeObjectURL(imagePreview)
    setImagePreview(null)
    if (fileInputRef.current) fileInputRef.current.value = ""
  }

  async function onSubmit(data: PostForm) {
    setError("")
    try {
      const payload: Record<string, unknown> = {
        title: data.title,
        community_id: data.community_id,
      }

      if (data.body) payload.body = data.body

      if (activeTab === "image") {
        if (!imageFile) {
          setError("Please select an image")
          return
        }
        setIsUploading(true)
        try {
          const url = await uploadToCloudinary(imageFile)
          payload.media_url = url
        } catch {
          setError("Failed to upload image. Please try again.")
          return
        } finally {
          setIsUploading(false)
        }
      }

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

        {/* Body — available for all post types */}
        <div>
          <Label htmlFor="body">Body <span className="text-muted-foreground font-normal">(optional)</span></Label>
          <Textarea
            id="body"
            placeholder="Write something..."
            rows={activeTab === "text" ? 6 : 3}
            {...register("body")}
            className="mt-1"
          />
        </div>

        {/* Tab-specific field */}
        {activeTab === "image" && (
          <div>
            <Label>Image</Label>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleFileSelect}
              className="hidden"
            />
            {imagePreview ? (
              <div className="mt-2 relative inline-block">
                <img
                  src={imagePreview}
                  alt="Preview"
                  className="max-h-64 rounded-md border border-border object-contain"
                />
                <button
                  type="button"
                  onClick={clearImage}
                  className="absolute top-1 right-1 flex h-6 w-6 items-center justify-center rounded-full bg-black/60 text-white hover:bg-black/80 transition-colors"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="mt-2 flex w-full items-center justify-center gap-2 rounded-md border-2 border-dashed border-border py-12 text-sm text-muted-foreground hover:border-muted-foreground/50 hover:text-foreground transition-colors"
              >
                <ImagePlus className="h-5 w-5" />
                Click to upload an image
              </button>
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

        <Button type="submit" disabled={isSubmitting || isUploading || isBannedFromSelected}>
          {isUploading ? "Uploading image..." : isSubmitting ? "Posting..." : "Post"}
        </Button>
      </form>
    </div>
  )
}

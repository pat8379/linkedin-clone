import { type FormEvent, useCallback, useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { MessageCircle, ThumbsUp, Trash2 } from "lucide-react"
import { toast } from "sonner"
import { ConnectActions } from "@/components/connect-actions"
import { PersonAvatar } from "@/components/person-avatar"
import { ErrorState, LoadingCards } from "@/components/states"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import { Textarea } from "@/components/ui/textarea"
import { apiRoutes } from "@/api/routes"
import { api } from "@/lib/api"
import { useAuth } from "@/lib/auth"
import { connectionLabel, formatWhen } from "@/lib/format"
import type { Comment, PersonCard, Post, Profile } from "@/lib/types"

const PAGE = 10

function SuggestionList({ people, onChange }: { people: PersonCard[]; onChange: () => void }) {
  if (people.length === 0) {
    return <p className="text-sm text-muted-foreground">No new people to suggest right now.</p>
  }
  return (
    <ul className="space-y-3">
      {people.map((person) => (
        <li key={person.id} className="flex items-start gap-3">
          <PersonAvatar name={person.full_name} />
          <div className="min-w-0 flex-1">
            <Link to={`/in/${person.id}`} className="font-semibold hover:underline">
              {person.full_name}
            </Link>
            <p className="truncate text-sm text-muted-foreground">{person.headline}</p>
            <div className="mt-2">
              <ConnectActions compact userId={person.id} connection={person.connection} onChange={onChange} />
            </div>
          </div>
        </li>
      ))}
    </ul>
  )
}

function Comments({
  post,
  viewerId,
  composerOpen,
  onDelta,
}: {
  post: Post
  viewerId: string
  composerOpen: boolean
  onDelta: (delta: number) => void
}) {
  const [comments, setComments] = useState<Comment[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [body, setBody] = useState("")
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setError(null)
    try {
      setComments(await api<Comment[]>(apiRoutes.postComments(post.id)))
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load comments")
    }
  }, [post.id])

  useEffect(() => {
    void load()
  }, [load])

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (!body.trim()) return
    setBusy(true)
    try {
      const created = await api<Comment>(apiRoutes.postComments(post.id), {
        method: "POST",
        body: JSON.stringify({ body }),
      })
      setComments((current) => [...(current ?? []), created])
      onDelta(1)
      setBody("")
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not comment")
    } finally {
      setBusy(false)
    }
  }

  async function remove(id: string) {
    try {
      await api(apiRoutes.comment(id), { method: "DELETE" })
      setComments((current) => (current ?? []).filter((comment) => comment.id !== id))
      onDelta(-1)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not delete the comment")
    }
  }

  if (error) return <ErrorState message={error} onRetry={() => void load()} />
  if (!comments) return <Skeleton className="h-16 w-full" />

  return (
    <div className="space-y-3">
      {comments.length === 0 ? (
        composerOpen ? <p className="text-sm text-muted-foreground">No comments yet.</p> : null
      ) : (
        <ul className="space-y-3">
          {comments.map((comment) => (
            <li key={comment.id} className="flex gap-2">
              <PersonAvatar name={comment.author.full_name} className="size-7" />
              <div className="min-w-0 flex-1 rounded-lg bg-muted px-3 py-2">
                <div className="flex items-start justify-between gap-2">
                  <Link to={`/in/${comment.author.id}`} className="text-sm font-semibold hover:underline">
                    {comment.author.full_name}
                  </Link>
                  {comment.author.id === viewerId && (
                    <button
                      type="button"
                      className="text-muted-foreground hover:text-foreground"
                      aria-label="Delete comment"
                      onClick={() => void remove(comment.id)}
                    >
                      <Trash2 className="size-3.5" />
                    </button>
                  )}
                </div>
                <p className="text-sm whitespace-pre-wrap">{comment.body}</p>
                <p className="text-xs text-muted-foreground">{formatWhen(comment.created_at)}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
      {composerOpen && (
        <form onSubmit={onSubmit} className="flex gap-2">
          <Textarea
            value={body}
            onChange={(event) => setBody(event.target.value)}
            placeholder="Add a comment"
            rows={2}
            maxLength={1000}
          />
          <Button type="submit" disabled={busy || !body.trim()}>
            Reply
          </Button>
        </form>
      )}
    </div>
  )
}

function PostCard({
  post,
  viewerId,
  onChange,
}: {
  post: Post
  viewerId: string
  onChange: (post: Post) => void
}) {
  const [composerOpen, setComposerOpen] = useState(false)
  const [busy, setBusy] = useState(false)

  async function toggleLike() {
    setBusy(true)
    try {
      const next = await api<{ like_count: number; liked_by_me: boolean }>(apiRoutes.postLike(post.id), {
        method: post.liked_by_me ? "DELETE" : "POST",
      })
      onChange({ ...post, ...next })
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not update the like")
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    try {
      await api(apiRoutes.post(post.id), { method: "DELETE" })
      onChange({ ...post, id: "" })
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not delete the post")
    }
  }

  return (
    <Card>
      <CardContent className="space-y-3">
        <div className="flex gap-3">
          <PersonAvatar name={post.author.full_name} />
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2">
              <div>
                <Link to={`/in/${post.author.id}`} className="font-semibold hover:underline">
                  {post.author.full_name}
                </Link>
                <p className="truncate text-sm text-muted-foreground">{post.author.headline}</p>
              </div>
              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <span>{formatWhen(post.created_at)}</span>
                {post.author.id === viewerId && (
                  <button type="button" aria-label="Delete post" onClick={() => void remove()}>
                    <Trash2 className="size-3.5" />
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
        <p className="whitespace-pre-wrap text-[15px] leading-6">{post.body}</p>
        <div className="flex items-center gap-4 text-sm text-muted-foreground">
          <span>
            {post.like_count} {post.like_count === 1 ? "like" : "likes"}
          </span>
          <span>
            {post.comment_count} {post.comment_count === 1 ? "comment" : "comments"}
          </span>
        </div>
        <Separator />
        <div className="flex gap-2">
          <Button variant={post.liked_by_me ? "secondary" : "ghost"} disabled={busy} onClick={() => void toggleLike()}>
            <ThumbsUp className="size-4" />
            Like
          </Button>
          <Button variant="ghost" onClick={() => setComposerOpen((value) => !value)}>
            <MessageCircle className="size-4" />
            Comment
          </Button>
        </div>
        {(composerOpen || post.comment_count > 0) && (
          <Comments
            post={post}
            viewerId={viewerId}
            composerOpen={composerOpen}
            onDelta={(delta) => onChange({ ...post, comment_count: Math.max(0, post.comment_count + delta) })}
          />
        )}
      </CardContent>
    </Card>
  )
}

export function HomePage() {
  const { user } = useAuth()
  const [profile, setProfile] = useState<Profile | null>(null)
  const [profileError, setProfileError] = useState<string | null>(null)
  const [posts, setPosts] = useState<Post[]>([])
  const [feedState, setFeedState] = useState<"loading" | "ready" | "error">("loading")
  const [feedError, setFeedError] = useState("")
  const [suggestions, setSuggestions] = useState<PersonCard[]>([])
  const [suggestState, setSuggestState] = useState<"loading" | "ready" | "error">("loading")
  const [suggestError, setSuggestError] = useState("")
  const [draft, setDraft] = useState("")
  const [posting, setPosting] = useState(false)
  const [hasMore, setHasMore] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)

  const loadProfile = useCallback(async () => {
    if (!user) return
    setProfileError(null)
    try {
      setProfile(await api<Profile>(apiRoutes.user(user.id)))
    } catch (error) {
      setProfileError(error instanceof Error ? error.message : "Could not load your profile")
    }
  }, [user])

  const loadFeed = useCallback(async () => {
    setFeedState("loading")
    try {
      const result = await api<{ items: Post[] }>(apiRoutes.feed(PAGE))
      setPosts(result.items)
      setHasMore(result.items.length === PAGE)
      setFeedState("ready")
    } catch (error) {
      setFeedError(error instanceof Error ? error.message : "Could not load the feed")
      setFeedState("error")
    }
  }, [])

  async function loadMore() {
    setLoadingMore(true)
    try {
      const result = await api<{ items: Post[] }>(apiRoutes.feed(PAGE, posts.length))
      setPosts((current) => [...current, ...result.items])
      setHasMore(result.items.length === PAGE)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not load more posts")
    } finally {
      setLoadingMore(false)
    }
  }

  const loadSuggestions = useCallback(async () => {
    setSuggestState("loading")
    try {
      setSuggestions(await api<PersonCard[]>(apiRoutes.suggestions(8)))
      setSuggestState("ready")
    } catch (error) {
      setSuggestError(error instanceof Error ? error.message : "Could not load suggestions")
      setSuggestState("error")
    }
  }, [])

  useEffect(() => {
    void loadProfile()
    void loadFeed()
    void loadSuggestions()
  }, [loadProfile, loadFeed, loadSuggestions])

  async function publish(event: FormEvent) {
    event.preventDefault()
    if (!draft.trim()) return
    setPosting(true)
    try {
      const created = await api<Post>(apiRoutes.posts, {
        method: "POST",
        body: JSON.stringify({ body: draft }),
      })
      setPosts((current) => [created, ...current])
      setDraft("")
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not publish")
    } finally {
      setPosting(false)
    }
  }

  if (!user) return null

  return (
    <div className="mx-auto grid max-w-[1128px] items-start gap-4 px-4 py-4 md:grid-cols-[200px_minmax(0,1fr)_220px] xl:grid-cols-[225px_minmax(0,1fr)_300px]">
      <aside className="md:sticky md:top-20">
        <Card>
          <div className="h-16 bg-primary" />
          <CardContent className="-mt-8 space-y-1">
            <PersonAvatar name={user.full_name} className="size-16 border-2 border-card text-lg" />
            <Link to={`/in/${user.id}`} className="block font-semibold hover:underline">
              {user.full_name}
            </Link>
            <p className="text-sm text-muted-foreground">{profile?.headline || user.headline || "Add a headline"}</p>
            <p className="text-xs text-muted-foreground">{profile?.location || user.location}</p>
            {profile && (
              <p className="pt-2 text-xs text-muted-foreground">{connectionLabel(profile.connection_count)}</p>
            )}
            {profileError && <p className="text-xs text-destructive">{profileError}</p>}
          </CardContent>
        </Card>
      </aside>

      <section className="space-y-3">
        <Card>
          <CardContent>
            <form onSubmit={publish} className="space-y-3">
              <Textarea
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                placeholder="Share something with your connections"
                rows={3}
                maxLength={3000}
              />
              <div className="flex justify-end">
                <Button type="submit" disabled={posting || !draft.trim()}>
                  Post
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {feedState === "loading" && <LoadingCards />}
        {feedState === "error" && <ErrorState message={feedError} onRetry={() => void loadFeed()} />}
        {feedState === "ready" && posts.length === 0 && (
          <Card>
            <CardContent className="space-y-4">
              <div>
                <p className="font-semibold">Your feed is quiet</p>
                <p className="text-sm text-muted-foreground">
                  Posts from you and your connections show up here. Connect with someone to see more.
                </p>
              </div>
              {suggestState === "error" && <p className="text-sm text-destructive">{suggestError}</p>}
              {suggestState === "ready" && (
                <SuggestionList people={suggestions} onChange={() => void loadSuggestions()} />
              )}
            </CardContent>
          </Card>
        )}
        {feedState === "ready" &&
          posts.map((post) => (
            <PostCard
              key={post.id}
              post={post}
              viewerId={user.id}
              onChange={(next) => {
                if (!next.id) {
                  setPosts((current) => current.filter((item) => item.id !== post.id))
                  return
                }
                setPosts((current) => current.map((item) => (item.id === post.id ? next : item)))
              }}
            />
          ))}
        {feedState === "ready" && hasMore && (
          <Button variant="outline" disabled={loadingMore} onClick={() => void loadMore()}>
            Load more
          </Button>
        )}
      </section>

      <aside className="hidden md:sticky md:top-20 md:block">
        <Card>
          <CardHeader>
            <CardTitle>People you may know</CardTitle>
          </CardHeader>
          <CardContent>
            {suggestState === "loading" && (
              <div className="space-y-3">
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-12 w-full" />
              </div>
            )}
            {suggestState === "error" && <ErrorState message={suggestError} onRetry={() => void loadSuggestions()} />}
            {suggestState === "ready" && (
              <SuggestionList people={suggestions.slice(0, 5)} onChange={() => void loadSuggestions()} />
            )}
          </CardContent>
        </Card>
      </aside>
    </div>
  )
}

import { useCallback, useEffect, useState } from "react"
import { Link, useSearchParams } from "react-router-dom"
import { ConnectActions } from "@/components/connect-actions"
import { PersonAvatar } from "@/components/person-avatar"
import { EmptyState, ErrorState, LoadingCards } from "@/components/states"
import { Card, CardContent } from "@/components/ui/card"
import { apiRoutes } from "@/api/routes"
import { api } from "@/lib/api"
import type { PersonCard } from "@/lib/types"

export function SearchPage() {
  const [params] = useSearchParams()
  const query = params.get("q")?.trim() ?? ""
  const [people, setPeople] = useState<PersonCard[]>([])
  const [status, setStatus] = useState<"idle" | "loading" | "ready" | "error">("idle")
  const [message, setMessage] = useState("")

  const load = useCallback(async () => {
    if (!query) {
      setPeople([])
      setStatus("idle")
      return
    }
    setStatus("loading")
    try {
      setPeople(await api<PersonCard[]>(apiRoutes.searchPeople(query)))
      setStatus("ready")
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Search failed")
      setStatus("error")
    }
  }, [query])

  useEffect(() => {
    void load()
  }, [load])

  return (
    <div className="mx-auto max-w-3xl space-y-3 px-4 py-4">
      <h1 className="text-xl font-semibold">{query ? `People matching “${query}”` : "Search"}</h1>
      {status === "idle" && (
        <EmptyState title="Search by name or headline" body="Use the box in the top bar to find people on Cove." />
      )}
      {status === "loading" && <LoadingCards count={2} />}
      {status === "error" && <ErrorState message={message} onRetry={() => void load()} />}
      {status === "ready" && people.length === 0 && (
        <EmptyState title="No matches" body={`Nobody on Cove matches “${query}”.`} />
      )}
      {status === "ready" && people.length > 0 && (
        <Card>
          <CardContent className="space-y-4">
            {people.map((person) => (
              <div key={person.id} className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex min-w-0 items-center gap-3">
                  <PersonAvatar name={person.full_name} />
                  <div className="min-w-0">
                    <Link to={`/in/${person.id}`} className="font-semibold hover:underline">
                      {person.full_name}
                    </Link>
                    <p className="truncate text-sm text-muted-foreground">{person.headline}</p>
                    {person.location && <p className="text-xs text-muted-foreground">{person.location}</p>}
                  </div>
                </div>
                <ConnectActions userId={person.id} connection={person.connection} onChange={() => void load()} />
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  )
}

import { useCallback, useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { toast } from "sonner"
import { PersonAvatar } from "@/components/person-avatar"
import { EmptyState, ErrorState, LoadingCards } from "@/components/states"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { apiRoutes } from "@/api/routes"
import { api } from "@/lib/api"
import type { ConnectionPeer } from "@/lib/types"

export function NetworkPage() {
  const [incoming, setIncoming] = useState<ConnectionPeer[]>([])
  const [outgoing, setOutgoing] = useState<ConnectionPeer[]>([])
  const [connections, setConnections] = useState<ConnectionPeer[]>([])
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading")
  const [message, setMessage] = useState("")

  const load = useCallback(async () => {
    setStatus("loading")
    try {
      const [pending, accepted] = await Promise.all([
        api<{ incoming: ConnectionPeer[]; outgoing: ConnectionPeer[] }>(apiRoutes.connectionsByStatus("pending")),
        api<{ connections: ConnectionPeer[] }>(apiRoutes.connectionsByStatus("accepted")),
      ])
      setIncoming(pending.incoming)
      setOutgoing(pending.outgoing)
      setConnections(accepted.connections)
      setStatus("ready")
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not load your network")
      setStatus("error")
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function act(path: string, method: string) {
    try {
      await api(path, { method })
      await load()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not update the connection")
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-4">
      <Tabs defaultValue="invitations">
        <TabsList>
          <TabsTrigger value="invitations">Invitations</TabsTrigger>
          <TabsTrigger value="connections">Connections</TabsTrigger>
        </TabsList>
        <TabsContent value="invitations" className="space-y-3">
          {status === "loading" && <LoadingCards count={2} />}
          {status === "error" && <ErrorState message={message} onRetry={() => void load()} />}
          {status === "ready" && incoming.length === 0 && outgoing.length === 0 && (
            <EmptyState title="No invitations" body="When someone wants to connect, the request shows up here." />
          )}
          {status === "ready" && incoming.length > 0 && (
            <Card>
              <CardContent className="space-y-4">
                <p className="font-semibold">Received</p>
                {incoming.map((item) => (
                  <div key={item.id} className="flex flex-wrap items-center justify-between gap-3">
                    <PersonLine person={item} />
                    <div className="flex gap-2">
                      <Button onClick={() => void act(apiRoutes.acceptConnection(item.id), "POST")}>Accept</Button>
                      <Button variant="outline" onClick={() => void act(apiRoutes.declineConnection(item.id), "POST")}>
                        Decline
                      </Button>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
          {status === "ready" && outgoing.length > 0 && (
            <Card>
              <CardContent className="space-y-4">
                <p className="font-semibold">Sent</p>
                {outgoing.map((item) => (
                  <div key={item.id} className="flex flex-wrap items-center justify-between gap-3">
                    <PersonLine person={item} />
                    <Button variant="outline" onClick={() => void act(apiRoutes.connection(item.id), "DELETE")}>
                      Withdraw
                    </Button>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </TabsContent>
        <TabsContent value="connections">
          {status === "loading" && <LoadingCards count={2} />}
          {status === "error" && <ErrorState message={message} onRetry={() => void load()} />}
          {status === "ready" && connections.length === 0 && (
            <EmptyState title="No connections yet" body="People you connect with will be listed here." />
          )}
          {status === "ready" && connections.length > 0 && (
            <Card>
              <CardContent className="space-y-4">
                {connections.map((item) => (
                  <div key={item.id} className="flex flex-wrap items-center justify-between gap-3">
                    <PersonLine person={item} />
                    <Button variant="outline" onClick={() => void act(apiRoutes.connection(item.id), "DELETE")}>
                      Remove
                    </Button>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  )
}

function PersonLine({ person }: { person: ConnectionPeer }) {
  return (
    <div className="flex min-w-0 items-center gap-3">
      <PersonAvatar name={person.user.full_name} />
      <div className="min-w-0">
        <Link to={`/in/${person.user.id}`} className="font-semibold hover:underline">
          {person.user.full_name}
        </Link>
        <p className="truncate text-sm text-muted-foreground">{person.user.headline}</p>
      </div>
    </div>
  )
}

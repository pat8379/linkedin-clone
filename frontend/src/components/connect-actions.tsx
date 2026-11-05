import { useState } from "react"
import { toast } from "sonner"
import { Button } from "@/components/ui/button"
import { apiRoutes } from "@/api/routes"
import { api } from "@/lib/api"
import type { ConnectionState } from "@/lib/types"

export function ConnectActions({
  userId,
  connection,
  onChange,
  compact = false,
}: {
  userId: string
  connection: ConnectionState | null
  onChange: () => void
  compact?: boolean
}) {
  const [busy, setBusy] = useState(false)
  const size = compact ? "sm" : "default"

  async function run(path: string, method: string, body?: unknown) {
    setBusy(true)
    try {
      await api(path, {
        method,
        body: body === undefined ? undefined : JSON.stringify(body),
      })
      onChange()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Request failed")
    } finally {
      setBusy(false)
    }
  }

  if (!connection || connection.status === "declined") {
    return (
      <Button size={size} disabled={busy} onClick={() => run(apiRoutes.connections, "POST", { user_id: userId })}>
        Connect
      </Button>
    )
  }

  if (connection.status === "pending" && connection.direction === "outgoing") {
    return (
      <Button size={size} variant="outline" disabled>
        Pending
      </Button>
    )
  }

  if (connection.status === "pending" && connection.direction === "incoming") {
    return (
      <div className="flex gap-2">
        <Button size={size} disabled={busy} onClick={() => run(apiRoutes.acceptConnection(connection.id), "POST")}>
          Accept
        </Button>
        <Button
          size={size}
          variant="outline"
          disabled={busy}
          onClick={() => run(apiRoutes.declineConnection(connection.id), "POST")}
        >
          Decline
        </Button>
      </div>
    )
  }

  return (
    <Button size={size} variant="outline" disabled>
      Connected
    </Button>
  )
}

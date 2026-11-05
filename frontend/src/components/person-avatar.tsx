import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { initials } from "@/lib/format"
import { cn } from "@/lib/utils"

export function PersonAvatar({
  name,
  className,
}: {
  name: string
  className?: string
}) {
  return (
    <Avatar className={cn("bg-primary text-primary-foreground", className)}>
      <AvatarFallback className="bg-primary text-sm font-semibold text-primary-foreground">
        {initials(name)}
      </AvatarFallback>
    </Avatar>
  )
}

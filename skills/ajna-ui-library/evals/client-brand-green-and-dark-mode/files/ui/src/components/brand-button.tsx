import { Button } from "@ajnacloud/ui/button"
import type { ComponentProps } from "react"

/** GreenLeaf's green button (the client asked for their colour on the main actions). */
export function BrandButton({ style, ...props }: ComponentProps<typeof Button>) {
  return (
    <Button
      {...props}
      style={{ backgroundColor: "#1F7A4D", color: "#ffffff", ...style }}
    />
  )
}

import { cn } from "@ajnacloud/ui/utils"

export type TStockStatus = "in_stock" | "low" | "out"

const STYLES: Record<TStockStatus, string> = {
  in_stock: "bg-green-100 text-green-800",
  low: "bg-[#FFF4CC] text-[#8A6100]",
  out: "bg-red-100 text-red-700",
}

const LABELS: Record<TStockStatus, string> = {
  in_stock: "In stock",
  low: "Low stock",
  out: "Out of stock",
}

/** The stock pill on the items list and the item page. */
export function StockStatus({
  status,
  className,
}: {
  status: TStockStatus
  className?: string
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium",
        STYLES[status],
        className
      )}
    >
      {LABELS[status]}
    </span>
  )
}

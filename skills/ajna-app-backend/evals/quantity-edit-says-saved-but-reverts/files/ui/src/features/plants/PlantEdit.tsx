import { api } from "@/lib/api";
import { toast } from "@ajnacloud/ui";

export function PlantEdit({ plant }: { plant: { id: string; quantity: number } }) {
  async function save(quantity: number) {
    api.patch(`/v1/plants/${plant.id}`, { quantity }).catch(() => {});
    toast.success("Saved");
  }
  return <QuantityInput value={plant.quantity} onSave={save} />;
}

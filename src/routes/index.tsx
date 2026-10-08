import { createFileRoute } from "@tanstack/react-router";
import { VeilstepStage } from "@/components/veilstep-stage";

export const Route = createFileRoute("/")({ component: Home });

function Home() {
  return <VeilstepStage />;
}

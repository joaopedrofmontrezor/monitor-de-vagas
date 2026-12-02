import type { Metadata } from "next";
import { Suspense } from "react";

import { CarregandoPainel } from "@/components/Estados";
import { Painel } from "@/components/Painel";

export const metadata: Metadata = {
  title: "Painel | Monitor de Vagas",
};

export default function PaginaPainel() {
  return (
    <section className="space-y-5">
      <h1 className="text-2xl font-bold">Painel</h1>
      <Suspense fallback={<CarregandoPainel />}>
        <Painel />
      </Suspense>
    </section>
  );
}

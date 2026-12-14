"use client";

import { useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

type HealthBody = {
  data: {
    status: string;
    database: string;
    demo_mode: boolean;
  } | null;
  meta: {
    data_status: string;
    demo_mode: boolean;
    warning: string | null;
  };
};

export default function HomePage() {
  const [health, setHealth] = useState<HealthBody | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_BASE}/api/v1/health`, { signal: controller.signal })
      .then(async (response) => {
        setHealth((await response.json()) as HealthBody);
      })
      .catch((caught: unknown) => {
        if (caught instanceof DOMException && caught.name === "AbortError") return;
        setError(`Cannot reach the TicketHound API at ${API_BASE}.`);
      });
    return () => controller.abort();
  }, []);

  return (
    <main>
      <p className="kicker">PHASE 0</p>
      <h1>TicketHound</h1>
      <p>
        This page calls only the TicketHound API. There is no game list, no prices, and no
        marketplace request.
      </p>
      <section className="status" aria-live="polite">
        {error ? <p>{error}</p> : null}
        {!error && !health ? <p className="mute">Checking the API…</p> : null}
        {health ? (
          <>
            <p>
              Data status: <strong>{health.meta.data_status}</strong>
            </p>
            <p className="mute">{health.meta.warning}</p>
            <p className="mute">
              Database {health.data?.database ?? "unknown"} · demo mode{" "}
              {health.meta.demo_mode ? "on" : "off"}
            </p>
          </>
        ) : null}
      </section>
    </main>
  );
}

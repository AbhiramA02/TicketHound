"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

//Creates type for the options of the trip.
type Option = {
    id: number;
    depart_on: string;
    return_on: string;
    amount: string | number | null;
    outbound_url: string | null;
    checked_at: string | null;
    previous_amount: string | number | null;
    change: string | number | null;
    last_real_amount: string | number | null;
    last_real_checked_at: string | null;
};

//Creates type for the trip
type Trip = {
    name: string;
    origin_iata: string;
    destination_iata: string;
    options: Option[];
};

const api = process.env.NEXT_PUBLIC_API_URL;

//Formats the amount of the fare
function money(value: string | number | null) {
    if (value === null) return null;
    return `$${Number(value).toFixed(0)}`;
}

function checkedLabel(value: string | null) {
    if (value === null) return null;
    return new Date(value).toLocaleString();
}

//Formats the change of the fare
function changeLabel(value: string | number | null) {
    if (value === null) return "No previous fare";
    const amount = Number(value);
    if (amount > 0) return `Up $${amount.toFixed(0)}`;
    if (amount < 0) return `Down $${Math.abs(amount).toFixed(0)}`;
    return "Unchanged";
}


export default function TripView({ tripId }: { tripId: number }) {
    const [trip, setTrip] = useState<Trip | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [checking, setChecking] = useState(false);
    const router = useRouter();

    async function loadTrip() {
        const response = await fetch(`${api}/trips/${tripId}`, { credentials: "include" });
        if(response.status === 401) {
            router.push("/");
            return;
        }
        if(response.status === 404) throw new Error("Trip not found");
        if(!response.ok) throw new Error("Could not load trip");
        setTrip(await response.json());
    }

    useEffect(() => {
        loadTrip().catch((err: Error) => setError(err.message));
    }, [tripId]);

    async function checkPrices() {
        setChecking(true);
        setError(null);
        try {
            const response = await fetch(`${api}/trips/${tripId}/check`, {
                method: "POST",
                credentials: "include",
            });
            if(response.status === 401) {
                router.push("/");
                return;
            }
            if(!response.ok) throw new Error("Check failed");
            setTrip(await response.json());
        }catch(err){
            setError(err instanceof Error ? err.message : "Check failed");
        }finally{
            setChecking(false);
        }
    }

    if (error) return <p>{error}</p>
    if (!trip) return <p>Loading trip...</p>

    return (
        <main>
            <p><a href="/">Back to All Trips</a></p>
            <h1>{trip.name}</h1>
            <p>
                {trip.origin_iata} to {trip.destination_iata}
            </p>
            <button onClick={checkPrices} disabled={checking}>
                {checking ? "Checking..." : "Check prices"}
            </button>
            <ol>
                {trip.options.map((option) => (
                    <li key={option.id}>
                        <h2>
                            {option.depart_on} to {option.return_on}
                        </h2>
                        {option.checked_at ? (
                            <p>Checked {checkedLabel(option.checked_at)}</p>
                        ) : (
                            <p>Not checked yet</p>
                        )}
                        {option.amount === null ? (
                            <>
                                <p>No recent fare</p>
                                {option.last_real_amount !== null ? (
                                    <p>
                                        Older fare {money(option.last_real_amount)}
                                        {option.last_real_checked_at
                                        ? `, checked ${checkedLabel(option.last_real_checked_at)}`
                                        : ""}
                                    </p>
                                ) : null}
                            </>
                        ) : (
                            <>
                                <p>{money(option.amount)}</p>
                                <p>{changeLabel(option.change)}</p>
                                {option.outbound_url ? (
                                    <a href={option.outbound_url}>Open on Aviasales</a>
                                ) : null}
                            </>
                        )}
                    </li>
                ))}
            </ol>
        </main>
    );
}

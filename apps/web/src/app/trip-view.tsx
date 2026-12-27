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
    nearby_amount: string | number | null;
    nearby_depart_on: string | null;
    nearby_return_on: string | null;
    nearby_origin: string | null;
    nearby_destination: string | null;
    nearby_url: string | null;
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

function weekendLabel(departOn: string, returnOn: string) {
    const depart = new Date(`${departOn}T00:00:00`);
    const returning = new Date(`${returnOn}T00:00:00`);
    const departText = depart.toLocaleDateString(undefined, { month: "short", day: "numeric" });
    const returnText = returning.toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
    });
    return `${departText} - ${returnText}`;
}

function dayMonth(isoDate: string) {
    const date = isoDate.slice(0, 10);
    const month = date.slice(5, 7);
    const day = date.slice(8, 10);
    return `${day}${month}`;
}

function searchUrl(origin: string, destination: string, departOn: string, returnOn: string) {
    return `https://www.aviasales.com/search/${origin}${dayMonth(departOn)}${destination}${dayMonth(returnOn)}1`;
}

function checkedLabel(value: string | null) {
    if (value === null) return null;
    return new Date(value).toLocaleString(undefined, {
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
    });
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
        <main className="mx-auto max-w-6xl px-6 py-8">
            <p><a href="/">Back to All Trips</a></p>
            <h1 className="mt-4 text-2xl font-semibold">{trip.name}</h1>
            <p className="mt-1">
                {trip.origin_iata} to {trip.destination_iata}
            </p>
            <button className="mt-4" onClick={checkPrices} disabled={checking}>
                {checking ? "Checking..." : "Check prices"}
            </button>
            <ol className="mt-6 flex list-none flex-col gap-2">
                {trip.options.map((option, index) => (
                    <li
                        key={option.id}
                        className="flex flex-col gap-3 rounded-md border border-black/10 px-4 py-3 sm:flex-row sm:items-center sm:justify-between dark:border-white/15"
                    >
                        <div className="sm:w-56">
                            <p className="text-xs opacity-60">Option {index + 1}</p>
                            <p className="font-medium">{weekendLabel(option.depart_on, option.return_on)}</p>
                        </div>
                        <div className="sm:w-56">
                            {option.amount === null ? (
                                <p className="text-lg">No recent fare</p>
                            ) : (
                                <p className="text-2xl font-semibold">{money(option.amount)}</p>
                            )}
                            <p className="mt-1 text-sm opacity-70">
                                {option.checked_at
                                    ? `Checked ${checkedLabel(option.checked_at)}`
                                    : "Not checked yet"}
                            </p>
                            {option.amount !== null ? (
                                <p className="mt-1 text-sm">{changeLabel(option.change)}</p>
                            ) : null}
                        </div>
                        <div className="sm:w-96 sm:shrink-0 sm:text-right">
                            {option.amount === null && option.last_real_amount !== null ? (
                                <p className="text-sm">
                                    <span className="opacity-70">Older fare</span>{" "}
                                    <span className="font-medium">{money(option.last_real_amount)}</span>
                                    {option.last_real_checked_at ? (
                                        <span className="opacity-70"> · {checkedLabel(option.last_real_checked_at)}</span>
                                    ) : null}
                                </p>
                            ) : null}
                            {option.amount === null && option.nearby_amount !== null && option.nearby_depart_on && option.nearby_return_on && option.nearby_origin && option.nearby_destination ? (
                                <p className="mt-1 text-sm sm:whitespace-nowrap">
                                    <span className="opacity-70">Nearby fare</span>{" "}
                                    <span className="font-medium">{money(option.nearby_amount)}</span>
                                    <span className="opacity-70">
                                        {" "}· {option.nearby_origin} to {option.nearby_destination}
                                        {" "}· {weekendLabel(option.nearby_depart_on, option.nearby_return_on)}
                                    </span>
                                    <br />
                                    <a
                                        className="underline"
                                        href={
                                            option.nearby_url
                                            ?? searchUrl(
                                                option.nearby_origin,
                                                option.nearby_destination,
                                                option.nearby_depart_on,
                                                option.nearby_return_on,
                                            )
                                        }
                                    >
                                        Search Nearby on Aviasales
                                    </a>
                                </p>
                            ) : null}
                            {option.amount !== null && option.outbound_url ? (
                                <a className="text-sm underline" href={option.outbound_url}>
                                    Open on Aviasales
                                </a>
                            ) : null}
                            <p className="mt-1">
                                <a
                                    className="text-sm underline"
                                    href={searchUrl(
                                        trip.origin_iata,
                                        trip.destination_iata,
                                        option.depart_on,
                                        option.return_on,
                                    )}
                                >
                                    Search on Aviasales
                                </a>
                            </p>
                        </div>
                    </li>
                ))}
            </ol>
        </main>
    );
}

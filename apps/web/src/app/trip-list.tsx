"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

//Defines structure of trip summary that is returned from the FastAPI Backend.
type TripSummary = {
    id: number;
    name: string;
    origin_iata: string;
    destination_iata: string;
};

//Defines structure of date pair that is returned by the FastAPI Backend.
type DatePair = {
    depart_on: string;
    return_on: string;
};

//Retrieves the FastAPI Backend URL from the environment variables.
const api = process.env.NEXT_PUBLIC_API_URL;

export default function TripList() {
    const router = useRouter();
    const [trips, setTrips] = useState<TripSummary[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [saving, setSaving] = useState(false);
    const [name, setName] = useState("");
    const [origin, setOrigin] = useState("LAX");
    const [destination, setDestination] = useState("");
    const [options, setOptions] = useState<DatePair[]>([
        {depart_on: "", return_on: ""},
        {depart_on: "", return_on: ""},
    ]);

    async function loadTrips() {
        const response = await fetch(`${api}/trips`);
        if (!response.ok) throw new Error("Failed to load trips");
        setTrips(await response.json());
    }

    useEffect(() => {
        loadTrips().catch((error) => setError(error.message));
    }, []);

    function updateOption(index: number, field: keyof DatePair, value: string) {
        setOptions((current) => 
            current.map((option, optionIndex) =>
                optionIndex === index ? {...option, [field]: value } : option,
            ),
        );
    }

    async function createTrip(event: FormEvent) {
        event.preventDefault();
        setSaving(true);
        setError(null);
        try {
            const response = await fetch(`${api}/trips`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    name,
                    origin_iata: origin,
                    destination_iata: destination,
                    options: options.filter((option) => option.depart_on && option.return_on),
                }),
            });
            if (!response.ok) {
                const body = await response.json().catch(() => null);
                throw new Error(body?.detail ?? "Could not create trip");
            }
            const trip = await response.json();
            router.push(`/trips/${trip.id}`);
        } catch (error) {
            setError(error instanceof Error ? error.message : "Could not create trip");
        } finally {
            setSaving(false);
        }
    }

    if (error && !trips) return <p>{error}</p>;
    if (!trips) return <p>Loading Trips...</p>;

    return (
        <main>
            <h1>TicketHound</h1>
            <h2>Your Trips</h2>
            {trips.length === 0 ? (
                <p>No Trips Yet.</p>
            ) : (
                <ul>
                    {trips.map((trip) => (
                        <li key={trip.id}>
                            <Link href={`/trips/${trip.id}`}>
                                {trip.name}: {trip.origin_iata} to {trip.destination_iata}
                            </Link>
                        </li>
                    ))}
                </ul>
            )}

            <h2>Create a trip</h2>
            <form onSubmit={createTrip}>
                <p>
                    <label>
                        Name{" "}
                        <input value={name} onChange={(event) => setName(event.target.value)} required />
                    </label>
                </p>
                <p>
                    <label>
                        Origin{" "}
                        <input value={origin} onChange={(event) => setOrigin(event.target.value)} maxLength={3} required/>
                    </label>
                </p>
                <p>
                    <label>
                        Destination{" "}
                        <input value={destination} onChange={(event) => setDestination(event.target.value)} maxLength={3} required/>
                    </label>
                </p>
                {options.map((option, index) => (
                    <p key = {index}>
                        Weekend {index + 1}{" "}
                        <input type="date" value={option.depart_on} onChange={(event) => updateOption(index, "depart_on", event.target.value)} required={index === 0}/>{" "}to{" "}
                        <input type="date" value={option.return_on} onChange={(event) => updateOption(index, "return_on", event.target.value)} required={index === 0}/>
                    </p>
                ))}
                <p>
                    <button
                        type="button"
                        onClick={() => setOptions((current) => [...current, {depart_on: "", return_on: ""}])}>
                            Add Weekend
                    </button>
                </p>
                {error ? <p>{error}</p> : null}
                <button type="submit" disabled={saving}>
                    {saving ? "Saving..." : "Create Trip"}
                </button>
            </form>
        </main>
    );
}
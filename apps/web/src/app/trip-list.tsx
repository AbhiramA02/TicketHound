"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api,readSession, SessionUser, signIn, signOut, signUp } from "./session";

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

export default function TripList() {
    const router = useRouter();
    const [trips, setTrips] = useState<TripSummary[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [saving, setSaving] = useState(false);
    const [name, setName] = useState("");
    const [origin, setOrigin] = useState("LAX");
    const [destination, setDestination] = useState("");
    const [user, setUser] = useState<SessionUser | null>(null);
    const [ready, setReady] = useState(false);
    const [email, setEmail] = useState("");
    const [homeAirport, setHomeAirport] = useState("");
    const [password, setPassword] = useState("");
    const [creatingAccount, setCreatingAccount] = useState(false);
    const [options, setOptions] = useState<DatePair[]>([
        {depart_on: "", return_on: ""},
        {depart_on: "", return_on: ""},
    ]);

    async function loadTrips() {
        const response = await fetch(`${api}/trips`, { credentials: "include" });
        if (!response.ok) throw new Error("Failed to load trips");
        setTrips(await response.json());
    }

    useEffect(() => {
        readSession().then(async (sessionUser) => {
            setUser(sessionUser);
            if (sessionUser) {
                setOrigin(sessionUser.home_airport);
                await loadTrips();
            }
        })
        .catch((error) => setError(error.message))
        .finally(() => setReady(true));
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
                credentials: "include",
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

    async function handleSignIn(event: FormEvent) {
        event.preventDefault();
        setError(null);
        try {
            const sessionUser = await signIn(email, password);
            setUser(sessionUser);
            setOrigin(sessionUser.home_airport);
            setPassword("");
            await loadTrips();
        } catch (error) {
            setError(error instanceof Error ? error.message : "Could not sign in");
        }
    }

    async function handleSignUp(event: FormEvent) {
        event.preventDefault();
        setError(null);
        try {
            const sessionUser = await signUp(email, password, homeAirport);
            setUser(sessionUser);
            setOrigin(sessionUser.home_airport);
            setPassword("");
            await loadTrips();
        } catch (error) {
            setError(error instanceof Error ? error.message : "Could not create account");
        }
    }

    async function handleSignOut() {
        setError(null);
        try {
            await signOut();
            setUser(null);
            setTrips(null);
            setEmail("");
            setHomeAirport("");
            setPassword("");
            setOrigin("LAX");
        } catch (error) {
            setError(error instanceof Error ? error.message : "Could not sign out");
        }
    }

    if (!ready) return <p>Loading...</p>;

    if (!user) {
        return (
            <main>
                <h1>TicketHound</h1>
                {creatingAccount ? (
                    /* Create account form goes here */
                    <>
                        <h2>Create account</h2>
                        <form onSubmit={handleSignUp}>
                            <p>
                                <label>
                                    Email{" "}
                                    <input
                                        type="email"
                                        value={email}
                                        onChange={(event) => setEmail(event.target.value)}
                                        required
                                    />
                                </label>
                            </p>
                            <p>
                                <label>
                                    Password{" "}
                                    <input
                                        type="password"
                                        value={password}
                                        onChange={(event) => setPassword(event.target.value)}
                                        required
                                        minLength={8}
                                        autoComplete="new-password"
                                    />
                                </label>
                            </p>
                            <p>
                                <label>
                                    Home Airport{" "}
                                    <input
                                        value={homeAirport}
                                        onChange={(event) => setHomeAirport(event.target.value)}
                                        maxLength={3}
                                        required
                                    />
                                </label>
                            </p>
                            {error ? <p>{error}</p> : null}
                            <button type="submit">Create account</button>
                        </form>
                        <p>
                            <button
                                type="button"
                                onClick={() => {
                                    setCreatingAccount(false);
                                    setError(null);
                                }}
                            >
                                Sign In
                            </button>
                        </p>
                    </>
                ) : (
                    <>
                        <h2>Sign In</h2>
                        <form onSubmit={handleSignIn}>
                            <p>
                                <label>
                                    Email{" "}
                                    <input
                                        type="email"
                                        value={email}
                                        onChange={(event) => setEmail(event.target.value)}
                                        required
                                    />
                                </label>
                            </p>
                            <p>
                                <label>
                                    Password{" "}
                                    <input
                                        type="password"
                                        value={password}
                                        onChange={(event) => setPassword(event.target.value)}
                                        required
                                        minLength={8}
                                        autoComplete="current-password"
                                    />
                                </label>
                            </p>
                            {error ? <p>{error}</p> : null}
                            <button type="submit">Sign In</button>
                        </form>
                        <p>
                            <button
                                type="button"
                                onClick={() => {
                                    setCreatingAccount(true);
                                    setError(null);
                                }}
                            >
                                Create account
                            </button>
                        </p>
                    </>
                )}
            </main>
        );
    }
    
    if(!trips){
        return <p>{error ?? "Loading Trips..."}</p>
    }

    return (
        <main>
            <h1>TicketHound</h1>
            <p>
                Signed in as {user.email}{" "}
                <button type="button" onClick={handleSignOut}>Sign Out</button>
            </p>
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
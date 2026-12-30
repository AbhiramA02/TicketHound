//This file informs the React Frontend who is signed in.
export const api = "/api";

export type SessionUser = {
    id: number;
    email: string;
    home_airport: string;
};

export async function readSession(): Promise<SessionUser | null> {
    const response = await fetch(`${api}/session`, { credentials: "include" });
    if (response.status === 401) return null;
    if (!response.ok) throw new Error("Could not read session");
    return response.json();
}

export async function signIn(email: string, password: string): Promise<SessionUser> {
    const response = await fetch(`${api}/session`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
    });
    if(!response.ok){
        const body = await response.json().catch(() => null);
        throw new Error(typeof body?.detail === "string" ? body.detail : "Could not sign in");
    }
    return response.json();
}

export async function signUp(email: string, password: string, homeAirport: string): Promise<SessionUser> {
    const response = await fetch(`${api}/users`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            email,
            password,
            home_airport: homeAirport,
        }),
    });
    if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(typeof body?.detail === "string" ? body.detail : "Could not create account");
    }
    return response.json();
}

export async function signOut(): Promise<void> {
    const response = await fetch(`${api}/session`, {
        method: "DELETE",
        credentials: "include",
    });
    if(!response.ok) throw new Error("Could not sign out");
}
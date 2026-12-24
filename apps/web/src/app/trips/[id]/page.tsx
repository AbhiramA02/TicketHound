import { Suspense } from "react";
import TripView from "../../trip-view";

export default function TripPage({ params }: PageProps<"/trips/[id]">) {
    return (
        <Suspense fallback={<p>Loading Trip...</p>}>
            {params.then(({ id }) => (
                <TripView tripId={Number(id)} />
            ))}
        </Suspense>
    );
}
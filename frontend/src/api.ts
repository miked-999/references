import type { GraphData, ImportResult } from './types';

const BASE = '';

/** Fetch the full graph for the given DB name. */
export async function fetchGraph(db: string): Promise<GraphData> {
    const res = await fetch(`${BASE}/api/graph?db=${encodeURIComponent(db)}`);
    if (!res.ok) throw new Error(`Failed to load graph: ${res.statusText}`);
    return res.json();
}

/** Upload a JSON file for bulk import. */
export async function importReports(
    file: File,
    truncate: boolean,
    db: string,
): Promise<ImportResult> {
    const form = new FormData();
    form.append('file', file);
    const res = await fetch(
        `${BASE}/api/import?truncate=${truncate}&db=${encodeURIComponent(db)}`,
        { method: 'POST', body: form },
    );
    if (!res.ok) throw new Error(await res.text());
    return res.json();
}

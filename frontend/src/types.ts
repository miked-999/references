/** A single report version node from the API. */
export interface GraphNode {
    id: string;
    pk: number;
    report_id: number;
    doc_number: string;
    title: string;
    authors: string | null;
    year: number | null;
    version: string;
    issued_date: string | null;
    summary: string | null;
    // D3 simulation fields (added at runtime)
    x?: number;
    y?: number;
    fx?: number | null;
    fy?: number | null;
}

/** A directed edge between two report versions. */
export interface GraphLink {
    source: string | GraphNode;
    target: string | GraphNode;
    kind?: 'child' | 'parent';
}

/** The graph data shape returned by GET /api/graph. */
export interface GraphData {
    nodes: GraphNode[];
    links: GraphLink[];
}

/** Response from POST /api/import. */
export interface ImportResult {
    imported_papers: number;
    imported_references: number;
}

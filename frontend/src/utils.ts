import type { GraphData, GraphNode, GraphLink } from './types';

/** Get the string id from a link endpoint (may be object after simulation). */
export function linkId(v: string | GraphNode): string {
    return typeof v === 'object' && v !== null ? v.id : v;
}

/** Deep-clone graph data so D3 mutations don't corrupt the original. */
export function cloneGraphData(data: GraphData): GraphData {
    const nodes = data.nodes.map((n) => ({ ...n }));
    const links = data.links.map((l) => ({
        source: linkId(l.source),
        target: linkId(l.target),
        kind: l.kind,
    }));
    return { nodes, links };
}

/** Numeric rank for version string sorting. */
export function versionRank(v: string | undefined): number {
    const parts = String(v || '0.0').split('.');
    const maj = parseInt(parts[0] || '0', 10) || 0;
    const min = parseInt(parts[1] || '0', 10) || 0;
    return maj * 1000 + min;
}

/** Whether a node represents a draft (non-X.0) version. */
export function isDraft(d: GraphNode): boolean {
    return !String(d.version || '').endsWith('.0');
}

/**
 * Filter graph to nodes within `depth` outbound hops and `pdepth` inbound hops
 * of `selectedId`. Returns links tagged with kind='child' or kind='parent'.
 */
export function filterGraphById(
    graph: GraphData,
    selectedId: string,
    depth: number,
    pdepth: number,
): GraphData {
    // Build directed adjacency
    const adj = new Map<string, Set<string>>();
    const radj = new Map<string, Set<string>>();

    function addEdge(s: string, t: string) {
        if (!adj.has(s)) adj.set(s, new Set());
        adj.get(s)!.add(t);
    }
    function addRev(t: string, s: string) {
        if (!radj.has(t)) radj.set(t, new Set());
        radj.get(t)!.add(s);
    }

    graph.links.forEach((l) => {
        const s = linkId(l.source);
        const t = linkId(l.target);
        addEdge(s, t);
        addRev(t, s);
    });

    // Forward BFS
    const dist = new Map<string, number>();
    dist.set(selectedId, 0);
    let frontier = new Set([selectedId]);
    for (let d = 0; d < depth; d++) {
        const next = new Set<string>();
        frontier.forEach((id) => {
            const nbrs = adj.get(id);
            if (!nbrs) return;
            nbrs.forEach((n) => {
                if (!dist.has(n)) {
                    dist.set(n, (dist.get(id) || 0) + 1);
                    next.add(n);
                }
            });
        });
        frontier = next;
        if (frontier.size === 0) break;
    }

    // Reverse BFS (parents)
    const pdist = new Map<string, number>();
    pdist.set(selectedId, 0);
    let pfront = new Set([selectedId]);
    for (let d = 0; d < pdepth; d++) {
        const next = new Set<string>();
        pfront.forEach((id) => {
            const nbrs = radj.get(id);
            if (!nbrs) return;
            nbrs.forEach((n) => {
                if (!pdist.has(n)) {
                    pdist.set(n, (pdist.get(id) || 0) + 1);
                    next.add(n);
                }
            });
        });
        pfront = next;
        if (pfront.size === 0) break;
    }

    const filteredNodes = graph.nodes.filter(
        (n) => dist.has(n.id) || pdist.has(n.id),
    );

    const childLinks: GraphLink[] = graph.links
        .filter((l) => {
            const s = linkId(l.source);
            const t = linkId(l.target);
            const ds = dist.get(s);
            const dt = dist.get(t);
            return ds !== undefined && dt !== undefined && dt === ds + 1 && ds < depth;
        })
        .map((l) => ({ source: linkId(l.source), target: linkId(l.target), kind: 'child' as const }));

    const parentLinks: GraphLink[] = graph.links
        .filter((l) => {
            const s = linkId(l.source);
            const t = linkId(l.target);
            const ps = pdist.get(s);
            const pt = pdist.get(t);
            return ps !== undefined && pt !== undefined && ps === pt + 1 && ps <= pdepth;
        })
        .map((l) => ({ source: linkId(l.source), target: linkId(l.target), kind: 'parent' as const }));

    return { nodes: filteredNodes, links: [...childLinks, ...parentLinks] };
}

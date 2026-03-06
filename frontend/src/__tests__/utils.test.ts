import { describe, it, expect } from 'vitest';
import {
    cloneGraphData,
    filterGraphById,
    isDraft,
    versionRank,
    linkId,
} from '../utils';
import type { GraphData, GraphNode } from '../types';

function makeNode(id: string, overrides: Partial<GraphNode> = {}): GraphNode {
    return {
        id,
        pk: 1,
        report_id: 1,
        doc_number: id.split('#')[0],
        title: `Title ${id}`,
        authors: null,
        year: 2024,
        version: id.split('#v')[1] || '1.0',
        issued_date: null,
        summary: null,
        ...overrides,
    };
}

describe('linkId', () => {
    it('returns string directly', () => {
        expect(linkId('A#v1.0')).toBe('A#v1.0');
    });

    it('returns id from node object', () => {
        const node = makeNode('A#v1.0');
        expect(linkId(node)).toBe('A#v1.0');
    });
});

describe('versionRank', () => {
    it('ranks versions numerically', () => {
        expect(versionRank('1.0')).toBe(1000);
        expect(versionRank('2.3')).toBe(2003);
    });

    it('handles undefined', () => {
        expect(versionRank(undefined)).toBe(0);
    });

    it('sorts versions correctly', () => {
        const versions = ['2.1', '1.0', '1.3', '2.0'];
        const sorted = versions.sort((a, b) => versionRank(a) - versionRank(b));
        expect(sorted).toEqual(['1.0', '1.3', '2.0', '2.1']);
    });
});

describe('isDraft', () => {
    it('returns false for issued versions (X.0)', () => {
        expect(isDraft(makeNode('A#v1.0'))).toBe(false);
        expect(isDraft(makeNode('A#v2.0'))).toBe(false);
    });

    it('returns true for draft versions', () => {
        expect(isDraft(makeNode('A#v1.1'))).toBe(true);
        expect(isDraft(makeNode('A#v3.2'))).toBe(true);
    });
});

describe('cloneGraphData', () => {
    it('deep clones nodes', () => {
        const data: GraphData = {
            nodes: [makeNode('A#v1.0')],
            links: [],
        };
        const cloned = cloneGraphData(data);
        expect(cloned.nodes).toHaveLength(1);
        expect(cloned.nodes[0]).toEqual(data.nodes[0]);
        expect(cloned.nodes[0]).not.toBe(data.nodes[0]);
    });

    it('flattens link references to strings', () => {
        const nodeA = makeNode('A#v1.0');
        const nodeB = makeNode('B#v1.0');
        const data: GraphData = {
            nodes: [nodeA, nodeB],
            links: [{ source: nodeA, target: nodeB }],
        };
        const cloned = cloneGraphData(data);
        expect(typeof cloned.links[0].source).toBe('string');
        expect(cloned.links[0].source).toBe('A#v1.0');
    });
});

describe('filterGraphById', () => {
    const graph: GraphData = {
        nodes: [
            makeNode('A#v1.0'),
            makeNode('B#v1.0'),
            makeNode('C#v1.0'),
            makeNode('D#v1.0'),
        ],
        links: [
            { source: 'A#v1.0', target: 'B#v1.0' },
            { source: 'B#v1.0', target: 'C#v1.0' },
            { source: 'D#v1.0', target: 'A#v1.0' },
        ],
    };

    it('filters to depth 1 from selected node', () => {
        const result = filterGraphById(graph, 'A#v1.0', 1, 0);
        const ids = result.nodes.map((n) => n.id);
        expect(ids).toContain('A#v1.0');
        expect(ids).toContain('B#v1.0');
        expect(ids).not.toContain('C#v1.0');
    });

    it('filters to depth 2 from selected node', () => {
        const result = filterGraphById(graph, 'A#v1.0', 2, 0);
        const ids = result.nodes.map((n) => n.id);
        expect(ids).toContain('A#v1.0');
        expect(ids).toContain('B#v1.0');
        expect(ids).toContain('C#v1.0');
    });

    it('includes parent links with pdepth', () => {
        const result = filterGraphById(graph, 'A#v1.0', 1, 1);
        const ids = result.nodes.map((n) => n.id);
        expect(ids).toContain('D#v1.0');
        expect(ids).toContain('A#v1.0');
    });

    it('returns empty when node not found', () => {
        const result = filterGraphById(graph, 'NONEXISTENT#v1.0', 1, 0);
        expect(result.nodes).toHaveLength(0);
    });
});

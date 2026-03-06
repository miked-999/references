import { describe, it, expect, vi, beforeEach } from 'vitest';

// Mock global fetch
const mockFetch = vi.fn();
vi.stubGlobal('fetch', mockFetch);

// Import after mocking
import { fetchGraph, importReports } from '../api';

beforeEach(() => {
    mockFetch.mockReset();
});

describe('fetchGraph', () => {
    it('calls the correct URL with db param', async () => {
        mockFetch.mockResolvedValue({
            ok: true,
            json: () => Promise.resolve({ nodes: [], links: [] }),
        });

        const result = await fetchGraph('sample_data');
        expect(mockFetch).toHaveBeenCalledWith('/api/graph?db=sample_data');
        expect(result).toEqual({ nodes: [], links: [] });
    });

    it('throws on non-ok response', async () => {
        mockFetch.mockResolvedValue({
            ok: false,
            statusText: 'Not Found',
        });

        await expect(fetchGraph('bad_db')).rejects.toThrow('Failed to load graph');
    });

    it('encodes special characters in db name', async () => {
        mockFetch.mockResolvedValue({
            ok: true,
            json: () => Promise.resolve({ nodes: [], links: [] }),
        });

        await fetchGraph('my db');
        expect(mockFetch).toHaveBeenCalledWith('/api/graph?db=my%20db');
    });
});

describe('importReports', () => {
    it('sends file and truncate param', async () => {
        mockFetch.mockResolvedValue({
            ok: true,
            json: () =>
                Promise.resolve({ imported_papers: 5, imported_references: 3 }),
        });

        const file = new File(['[]'], 'test.json', { type: 'application/json' });
        const result = await importReports(file, true, 'sample_data');

        expect(result.imported_papers).toBe(5);
        expect(result.imported_references).toBe(3);

        const call = mockFetch.mock.calls[0];
        expect(call[0]).toBe('/api/import?truncate=true&db=sample_data');
        expect(call[1].method).toBe('POST');
        expect(call[1].body).toBeInstanceOf(FormData);
    });

    it('throws on non-ok response', async () => {
        mockFetch.mockResolvedValue({
            ok: false,
            text: () => Promise.resolve('Bad request'),
        });

        const file = new File(['{}'], 'test.json', { type: 'application/json' });
        await expect(importReports(file, false, 'test')).rejects.toThrow(
            'Bad request',
        );
    });
});

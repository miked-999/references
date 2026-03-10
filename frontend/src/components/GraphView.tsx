import React, { useEffect, useRef, useCallback } from 'react';
import * as d3 from 'd3';
import type { GraphData, GraphNode } from '../types';
import { isDraft, linkId } from '../utils';

interface GraphViewProps {
    data: GraphData;
    selectedId: string | null;
    showTitles: boolean;
    showDocNumbers: boolean;
    sortByDate: boolean;
    onSelectNode: (id: string) => void;
    onHoverNode: (node: GraphNode | null) => void;
    highlightedId: string | null;
}

const AXIS_WIDTH = 64; // px reserved on left for the year axis

const GraphView: React.FC<GraphViewProps> = ({
    data,
    selectedId,
    showTitles,
    showDocNumbers,
    sortByDate,
    onSelectNode,
    onHoverNode,
    highlightedId,
}) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const svgRef = useRef<SVGSVGElement | null>(null);
    const zoomRef = useRef<d3.ZoomBehavior<SVGSVGElement, unknown> | null>(null);
    const transformRef = useRef<d3.ZoomTransform>(d3.zoomIdentity);

    const renderGraph = useCallback(() => {
        const container = containerRef.current;
        if (!container) return;

        d3.select(container).selectAll('svg').remove();

        const width = container.clientWidth || 600;
        const height = container.clientHeight || 400;

        const svg = d3
            .select(container)
            .append('svg')
            .attr('width', width)
            .attr('height', height);

        svgRef.current = svg.node();

        // ── Year axis (drawn outside the zoomable viewport) ──────────────────
        const years = data.nodes
            .map((n) => n.year)
            .filter((y): y is number => typeof y === 'number');

        const yearMin = years.length ? Math.min(...years) : 2000;
        const yearMax = years.length ? Math.max(...years) : 2025;
        const PADDING = 40;

        const yScale = d3
            .scaleLinear()
            .domain([yearMin, yearMax])
            .range([PADDING, height - PADDING]);

        if (sortByDate && yearMin !== yearMax) {
            const axisG = svg
                .append('g')
                .attr('class', 'year-axis')
                .attr('transform', `translate(${AXIS_WIDTH - 8}, 0)`);

            const yearTicks = d3.range(yearMin, yearMax + 1);

            // Horizontal guide lines
            axisG
                .selectAll('line.guide')
                .data(yearTicks)
                .join('line')
                .attr('class', 'guide')
                .attr('x1', 8)
                .attr('x2', width - AXIS_WIDTH + 8)
                .attr('y1', (y) => yScale(y))
                .attr('y2', (y) => yScale(y))
                .attr('stroke', 'var(--border)')
                .attr('stroke-dasharray', '3,4')
                .attr('stroke-opacity', 0.4);

            // Year labels
            axisG
                .selectAll('text.year-label')
                .data(yearTicks)
                .join('text')
                .attr('class', 'year-label')
                .attr('x', 0)
                .attr('y', (y) => yScale(y))
                .attr('dy', '0.35em')
                .attr('text-anchor', 'end')
                .attr('font-size', 10)
                .attr('fill', 'var(--text-muted, #888)')
                .text((y) => y);
        }

        // ── Zoomable viewport ─────────────────────────────────────────────────
        const viewportX = sortByDate ? AXIS_WIDTH : 0;
        const viewport = svg
            .append('g')
            .attr('class', 'viewport')
            .attr('transform', `translate(${viewportX}, 0)`);

        const zoom = d3
            .zoom<SVGSVGElement, unknown>()
            .scaleExtent([0.2, 5])
            .on('zoom', (event) => {
                viewport.attr('transform', `translate(${viewportX + event.transform.x},${event.transform.y}) scale(${event.transform.k})`);
                transformRef.current = event.transform;
            });

        svg.call(zoom);
        zoomRef.current = zoom;

        const color = d3.scaleOrdinal(d3.schemeCategory10);

        const nodes = data.nodes.map((n) => ({ ...n }));
        const links = data.links.map((l) => ({
            source: linkId(l.source),
            target: linkId(l.target),
            kind: l.kind,
        }));

        const graphWidth = width - (sortByDate ? AXIS_WIDTH : 0);

        const simulation = d3
            .forceSimulation(nodes as d3.SimulationNodeDatum[] & GraphNode[])
            .force(
                'link',
                d3
                    .forceLink(links)
                    .id((d: any) => d.id)
                    .distance(80),
            )
            .force('charge', d3.forceManyBody().strength(-220))
            .force('center', d3.forceCenter(graphWidth / 2, height / 2));

        // When sorting by date, add a forceY proportional to the node's year
        if (sortByDate && yearMin !== yearMax) {
            simulation.force(
                'y',
                d3
                    .forceY<any>()
                    .y((d) => yScale(d.year ?? yearMin))
                    .strength(0.5),
            );
            // Relax X centering to leave room for year spread
            simulation.force('x', d3.forceX<any>().x(graphWidth / 2).strength(0.05));
        }

        // ── Links ─────────────────────────────────────────────────────────────
        const byId = new Map(nodes.map((n) => [n.id, n]));

        const link = viewport
            .append('g')
            .attr('stroke', '#999')
            .attr('stroke-opacity', 0.6)
            .selectAll('line')
            .data(links)
            .join('line')
            .attr('stroke-width', 1.5)
            .attr('stroke-dasharray', (d: any) => (d.kind === 'parent' ? '4,3' : null))
            .attr('stroke', (d: any) => {
                const sId = typeof d.source === 'object' ? d.source.id : d.source;
                const tId = typeof d.target === 'object' ? d.target.id : d.target;
                const s = byId.get(sId);
                const t = byId.get(tId);
                const srcIssued = s && !isDraft(s);
                const tgtDraft = t && isDraft(t);
                return d.kind !== 'parent' && srcIssued && tgtDraft ? '#ef4444' : '#999';
            });

        // ── Nodes ─────────────────────────────────────────────────────────────
        const nodeSymbol = d3
            .symbol<GraphNode>()
            .type((d: GraphNode) => (isDraft(d) ? d3.symbolDiamond : d3.symbolCircle))
            .size((d: GraphNode) => {
                const r = selectedId && d.id === selectedId ? 12 : 8;
                return Math.PI * r * r;
            });

        const node = viewport
            .append('g')
            .attr('stroke', '#fff')
            .attr('stroke-width', 1.5)
            .selectAll('path')
            .data(nodes)
            .join('path')
            .attr('data-id', (d) => d.id)
            .attr('d', nodeSymbol as any)
            .attr('fill', (d) => color(String(d.year || 'n/a')))
            .attr('stroke', (d) =>
                selectedId && d.id === selectedId ? '#ef4444' : '#fff',
            )
            .attr('stroke-width', (d) =>
                selectedId && d.id === selectedId ? 3 : 1.5,
            )
            .attr('stroke-dasharray', (d) => (isDraft(d) ? '4,2' : null))
            .style('cursor', 'pointer')
            .call(
                d3
                    .drag<any, GraphNode>()
                    .on('start', (event: any) => {
                        if (!event.active) simulation.alphaTarget(0.3).restart();
                        event.subject.fx = event.subject.x;
                        event.subject.fy = event.subject.y;
                    })
                    .on('drag', (event: any) => {
                        event.subject.fx = event.x;
                        event.subject.fy = event.y;
                    })
                    .on('end', (event: any) => {
                        if (!event.active) simulation.alphaTarget(0);
                        event.subject.fx = null;
                        event.subject.fy = null;
                    }),
            )
            .on('click', (_event: any, d: GraphNode) => {
                onSelectNode(d.id);
            })
            .on('mouseover', (_event: any, d: GraphNode) => {
                onHoverNode(d);
            })
            .on('mouseout', () => {
                onHoverNode(null);
            });

        // ── Labels ────────────────────────────────────────────────────────────
        // Title labels
        const titleLabel = viewport
            .append('g')
            .attr('class', 'labels-title')
            .selectAll('text')
            .data(nodes)
            .join('text')
            .text((d) => d.title)
            .attr('font-size', 10)
            .attr('fill', 'var(--text, #333)')
            .attr('dx', 10)
            .attr('dy', 4)
            .style('display', (d) =>
                showTitles || (selectedId && d.id === selectedId) ? 'block' : 'none',
            );

        // Doc number labels (shown below the node, distinct style)
        const docLabel = viewport
            .append('g')
            .attr('class', 'labels-docnum')
            .selectAll('text')
            .data(nodes)
            .join('text')
            .text((d) => d.doc_number || '')
            .attr('font-size', 9)
            .attr('fill', 'var(--accent, #6366f1)')
            .attr('dx', 10)
            .attr('dy', showTitles ? 16 : 4) // offset below title if both visible
            .style('font-family', 'monospace')
            .style('display', showDocNumbers ? 'block' : 'none');

        simulation.on('tick', () => {
            link
                .attr('x1', (d: any) => d.source.x)
                .attr('y1', (d: any) => d.source.y)
                .attr('x2', (d: any) => d.target.x)
                .attr('y2', (d: any) => d.target.y);

            node.attr('transform', (d: any) => `translate(${d.x},${d.y})`);

            titleLabel.attr('x', (d: any) => d.x).attr('y', (d: any) => d.y);
            docLabel.attr('x', (d: any) => d.x).attr('y', (d: any) => d.y);
        });

        // Restore zoom transform
        try {
            if (transformRef.current) {
                svg.call(zoom.transform, transformRef.current);
            }
        } catch {
            // ignore
        }
    }, [data, selectedId, showTitles, showDocNumbers, sortByDate, onSelectNode, onHoverNode]);

    // Render graph when data or settings change
    useEffect(() => {
        renderGraph();
    }, [renderGraph]);

    // Re-render on resize
    useEffect(() => {
        let timer: ReturnType<typeof setTimeout>;
        const handleResize = () => {
            clearTimeout(timer);
            timer = setTimeout(() => renderGraph(), 100);
        };
        window.addEventListener('resize', handleResize);
        return () => {
            clearTimeout(timer);
            window.removeEventListener('resize', handleResize);
        };
    }, [renderGraph]);

    // Highlight node on hover from sidebar
    useEffect(() => {
        if (!containerRef.current) return;
        const svg = containerRef.current.querySelector('svg');
        if (!svg) return;

        svg.querySelectorAll('path[data-id]').forEach((el) => {
            const htmlEl = el as SVGPathElement;
            if (htmlEl.dataset.origStroke) {
                htmlEl.setAttribute('stroke', htmlEl.dataset.origStroke);
                htmlEl.setAttribute('stroke-width', htmlEl.dataset.origStrokeWidth || '1.5');
            }
        });

        if (highlightedId) {
            const sel = svg.querySelector(`path[data-id="${CSS.escape(highlightedId)}"]`) as SVGPathElement | null;
            if (sel) {
                if (!sel.dataset.origStroke) {
                    sel.dataset.origStroke = sel.getAttribute('stroke') || '';
                    sel.dataset.origStrokeWidth = sel.getAttribute('stroke-width') || '';
                }
                sel.setAttribute('stroke', '#f59e0b');
                sel.setAttribute('stroke-width', '4');
            }
        }
    }, [highlightedId]);

    const handleZoomIn = () => {
        if (svgRef.current && zoomRef.current) {
            d3.select(svgRef.current).transition().duration(200).call(zoomRef.current.scaleBy, 1.2);
        }
    };

    const handleZoomOut = () => {
        if (svgRef.current && zoomRef.current) {
            d3.select(svgRef.current).transition().duration(200).call(zoomRef.current.scaleBy, 1 / 1.2);
        }
    };

    const handleZoomReset = () => {
        if (svgRef.current && zoomRef.current) {
            d3.select(svgRef.current).transition().duration(200).call(zoomRef.current.transform, d3.zoomIdentity);
        }
    };

    return (
        <div id="graph" ref={containerRef}>
            <div id="graph-controls">
                <button type="button" title="Zoom In" onClick={handleZoomIn}>+</button>
                <button type="button" title="Zoom Out" onClick={handleZoomOut}>−</button>
                <button type="button" title="Reset View" onClick={handleZoomReset}>⟲</button>
            </div>
        </div>
    );
};

export default GraphView;

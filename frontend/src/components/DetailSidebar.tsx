import React, { useState } from 'react';
import type { GraphNode, GraphLink } from '../types';
import { linkId } from '../utils';

interface DetailSidebarProps {
    node: GraphNode | null;
    links: GraphLink[];
    nodesMap: Map<string, GraphNode>;
    collapsed: boolean;
    onToggle: () => void;
    onSelectNode: (id: string) => void;
    onHoverNode: (id: string | null) => void;
}

const DetailSidebar: React.FC<DetailSidebarProps> = ({
    node,
    links,
    nodesMap,
    collapsed,
    onToggle,
    onSelectNode,
    onHoverNode,
}) => {
    const [expanded, setExpanded] = useState(false);

    const toggleButton = (
        <button
            className="sidebar-toggle"
            onClick={onToggle}
            title={collapsed ? 'Show details panel' : 'Hide details panel'}
        >
            {collapsed ? '«' : '»'}
        </button>
    );

    if (collapsed) {
        return (
            <div id="sidebar" className="collapsed">
                {toggleButton}
            </div>
        );
    }

    if (!node) {
        return (
            <div id="sidebar">
                {toggleButton}
                <h2 id="node-title">Select a report</h2>
                <div className="meta">
                    <div><strong>Document #:</strong> <span>–</span></div>
                    <div><strong>Author:</strong> <span>–</span></div>
                    <div><strong>Issued:</strong> <span>–</span></div>
                    <div><strong>Version:</strong> <span>–</span></div>
                    <div><strong>Year:</strong> <span>–</span></div>
                    <div><strong>Outbound refs:</strong> <span>0</span></div>
                    <div><strong>Inbound refs:</strong> <span>0</span></div>
                    <div className="summary"><strong>Summary:</strong><div>–</div></div>
                </div>
            </div>
        );
    }

    const outLinks = links.filter((l) => linkId(l.source) === node.id);
    const inLinks = links.filter((l) => linkId(l.target) === node.id);
    const outIds = [...new Set(outLinks.map((l) => linkId(l.target)))];
    const inIds = [...new Set(inLinks.map((l) => linkId(l.source)))];

    const summaryText = node.summary || '–';
    const THRESH = 280;
    const showToggle = summaryText !== '–' && summaryText.length > THRESH;
    const displaySummary = showToggle && !expanded
        ? summaryText.slice(0, THRESH) + '…'
        : summaryText;

    const renderRefList = (ids: string[]) => {
        if (!ids.length) return <span>–</span>;
        return ids.map((id) => {
            const n = nodesMap.get(id);
            if (!n) return null;
            return (
                <div
                    key={id}
                    className="ref-item"
                    data-id={id}
                    onClick={() => onSelectNode(id)}
                    onMouseEnter={() => onHoverNode(id)}
                    onMouseLeave={() => onHoverNode(null)}
                >
                    <div className="ref-line">
                        <span className="ref-doc">{n.doc_number || n.id}</span>{' '}
                        <span className="muted">v{n.version || ''}</span>
                    </div>
                    <div className="ref-title">{n.title || 'Untitled'}</div>
                </div>
            );
        });
    };

    return (
        <div id="sidebar">
            {toggleButton}
            <h2 id="node-title">{node.title || 'Untitled'}</h2>
            <div className="meta">
                <div><strong>Document #:</strong> <span>{node.doc_number || node.id}</span></div>
                <div><strong>Author:</strong> <span>{node.authors || '–'}</span></div>
                <div><strong>Issued:</strong> <span>{node.issued_date || '–'}</span></div>
                <div><strong>Version:</strong> <span>{node.version ?? '–'}</span></div>
                <div><strong>Year:</strong> <span>{node.year ?? '–'}</span></div>
                <div><strong>Outbound refs:</strong> <span>{outLinks.length}</span></div>
                <div><strong>Inbound refs:</strong> <span>{inLinks.length}</span></div>
                <div className="summary">
                    <strong>Summary:</strong>
                    <div id="node-summary" className={expanded ? 'expanded' : ''}>
                        {displaySummary}
                    </div>
                    {showToggle && (
                        <button
                            id="summary-toggle"
                            style={{ display: 'inline' }}
                            onClick={() => setExpanded(!expanded)}
                        >
                            {expanded ? 'Show less' : 'Show more'}
                        </button>
                    )}
                </div>
                <div className="refs">
                    <div className="refs-header"><strong>References</strong></div>
                    <div id="refs-out" className="ref-list">
                        {renderRefList(outIds)}
                    </div>
                    <div className="refs-header" style={{ marginTop: 8 }}><strong>Referenced By</strong></div>
                    <div id="refs-in" className="ref-list">
                        {renderRefList(inIds)}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default DetailSidebar;

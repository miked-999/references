import React from 'react';
import type { GraphNode } from '../types';
import { versionRank } from '../utils';

interface LeftSidebarProps {
    nodes: GraphNode[];
    selectedId: string | null;
    onSelect: (id: string) => void;
    onHover: (node: GraphNode | null) => void;
}

const LeftSidebar: React.FC<LeftSidebarProps> = ({
    nodes,
    selectedId,
    onSelect,
    onHover,
}) => {
    // Sort by doc_number then version desc; selected at top
    let sorted = [...nodes].sort((a, b) => {
        const ad = (a.doc_number || '') < (b.doc_number || '') ? -1 : (a.doc_number || '') > (b.doc_number || '') ? 1 : 0;
        if (ad !== 0) return ad;
        return versionRank(b.version) - versionRank(a.version);
    });

    if (selectedId) {
        const idx = sorted.findIndex((n) => n.id === selectedId);
        if (idx > 0) {
            const [sel] = sorted.splice(idx, 1);
            sorted = [sel, ...sorted];
        }
    }

    return (
        <aside id="leftbar">
            <div className="leftbar-header">
                <h3>Visible Reports</h3>
            </div>
            <div id="left-list" className="left-list">
                {sorted.map((n) => (
                    <div
                        key={n.id}
                        className="left-item"
                        data-id={n.id}
                        onClick={() => onSelect(n.id)}
                        onMouseEnter={() => onHover(n)}
                        onMouseLeave={() => onHover(null)}
                    >
                        <div className="li-title">
                            {n.doc_number || n.id}{' '}
                            <span className="muted">v{n.version || ''}</span>
                        </div>
                        <div className="li-sub">{n.title || 'Untitled'}</div>
                        <div className="li-meta">{n.issued_date || ''}</div>
                    </div>
                ))}
            </div>
        </aside>
    );
};

export default LeftSidebar;

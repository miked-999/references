import React from 'react';
import type { GraphNode } from '../types';

interface ControlBarProps {
    searchValue: string;
    onSearchChange: (v: string) => void;
    depth: number;
    onDepthChange: (v: number) => void;
    pdepth: number;
    onPdepthChange: (v: number) => void;
    showTitles: boolean;
    onShowTitlesChange: (v: boolean) => void;
    showDocNumbers: boolean;
    onShowDocNumbersChange: (v: boolean) => void;
    sortByDate: boolean;
    onSortByDateChange: (v: boolean) => void;
    onFilter: () => void;
    onClear: () => void;
    onCopyLink: () => void;
    allNodes: GraphNode[];
}

const ControlBar: React.FC<ControlBarProps> = ({
    searchValue,
    onSearchChange,
    depth,
    onDepthChange,
    pdepth,
    onPdepthChange,
    showTitles,
    onShowTitlesChange,
    showDocNumbers,
    onShowDocNumbersChange,
    sortByDate,
    onSortByDateChange,
    onFilter,
    onClear,
    onCopyLink,
    allNodes,
}) => {
    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter') onFilter();
    };

    return (
        <div id="controls">
            <input
                id="doc-search"
                list="doc-options"
                placeholder="Search doc number or title..."
                value={searchValue}
                onChange={(e) => onSearchChange(e.target.value)}
                onKeyDown={handleKeyDown}
            />
            <datalist id="doc-options">
                {allNodes.map((n) => (
                    <option key={n.id} value={n.id}>
                        {n.doc_number || n.id} v{n.version} — {n.title || 'Untitled'}
                    </option>
                ))}
            </datalist>

            <label id="depth-label" htmlFor="depth-slider" title="How many hops from the selected doc to include">
                Depth: <span>{depth}</span>
            </label>
            <input
                type="range"
                id="depth-slider"
                min={1}
                max={3}
                step={1}
                value={depth}
                onChange={(e) => onDepthChange(parseInt(e.target.value, 10))}
            />

            <label id="pdepth-label" htmlFor="pdepth-slider" title="How many hops of parent (incoming) references to include">
                Parents: <span>{pdepth}</span>
            </label>
            <input
                type="range"
                id="pdepth-slider"
                min={0}
                max={2}
                step={1}
                value={pdepth}
                onChange={(e) => onPdepthChange(parseInt(e.target.value, 10))}
            />

            <label className="checkbox" title="Toggle showing all node titles">
                <input
                    type="checkbox"
                    checked={showTitles}
                    onChange={(e) => onShowTitlesChange(e.target.checked)}
                />
                Show titles
            </label>

            <label className="checkbox" title="Toggle showing document numbers on nodes">
                <input
                    type="checkbox"
                    checked={showDocNumbers}
                    onChange={(e) => onShowDocNumbersChange(e.target.checked)}
                />
                Show doc numbers
            </label>

            <label className="checkbox" title="Sort nodes vertically by date (oldest top, newest bottom)">
                <input
                    type="checkbox"
                    checked={sortByDate}
                    onChange={(e) => onSortByDateChange(e.target.checked)}
                />
                Sort by date
            </label>

            <button id="apply-filter" onClick={onFilter} title="Show neighbors of selected doc">
                Filter
            </button>
            <button id="clear-filter" onClick={onClear} title="Show entire graph">
                Show All
            </button>
            <button id="copy-link" onClick={onCopyLink} title="Copy current view URL">
                Copy Link
            </button>
        </div>
    );
};

export default ControlBar;

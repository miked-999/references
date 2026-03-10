import { useState, useEffect, useCallback, useMemo } from 'react';
import Header from './components/Header';
import ControlBar from './components/ControlBar';
import GraphView from './components/GraphView';
import LeftSidebar from './components/LeftSidebar';
import DetailSidebar from './components/DetailSidebar';
import SettingsModal from './components/SettingsModal';
import { fetchGraph } from './api';
import { cloneGraphData, filterGraphById } from './utils';
import type { GraphData, GraphNode } from './types';
import './App.css';

function detectSystemTheme(): string {
  try {
    return window.matchMedia?.('(prefers-color-scheme: light)').matches
      ? 'light'
      : 'dark';
  } catch {
    return 'dark';
  }
}

function applyTheme(theme: string) {
  const t = theme === 'system' ? detectSystemTheme() : theme;
  document.documentElement.setAttribute('data-theme', t);
}

function App() {
  // --- State ---
  const [db, setDb] = useState(() => localStorage.getItem('dbName') || 'sample_data');
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'dark');
  const [settingsOpen, setSettingsOpen] = useState(false);

  const [originalGraph, setOriginalGraph] = useState<GraphData | null>(null);
  const [currentView, setCurrentView] = useState<GraphData | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detailNode, setDetailNode] = useState<GraphNode | null>(null);
  const [highlightedId, setHighlightedId] = useState<string | null>(null);

  const [searchValue, setSearchValue] = useState('');
  const [depth, setDepth] = useState(1);
  const [pdepth, setPdepth] = useState(0);
  const [showTitles, setShowTitles] = useState(() => {
    const val = localStorage.getItem('showAllTitles');
    return val === null ? true : val === '1';
  });
  const [showDocNumbers, setShowDocNumbers] = useState(() =>
    localStorage.getItem('showDocNumbers') === '1',
  );
  const [sortByDate, setSortByDate] = useState(() =>
    localStorage.getItem('sortByDate') === '1',
  );
  const [rightPaneOpen, setRightPaneOpen] = useState(() => {
    const val = localStorage.getItem('rightPaneOpen');
    return val === null ? true : val === '1';
  });

  // --- Theme ---
  useEffect(() => {
    applyTheme(theme);
    localStorage.setItem('theme', theme);
  }, [theme]);

  // --- DB persistence ---
  useEffect(() => {
    localStorage.setItem('dbName', db);
  }, [db]);

  // --- Show titles persistence ---
  useEffect(() => {
    localStorage.setItem('showAllTitles', showTitles ? '1' : '0');
  }, [showTitles]);

  // --- Show doc numbers persistence ---
  useEffect(() => {
    localStorage.setItem('showDocNumbers', showDocNumbers ? '1' : '0');
  }, [showDocNumbers]);

  // --- Sort by date persistence ---
  useEffect(() => {
    localStorage.setItem('sortByDate', sortByDate ? '1' : '0');
  }, [sortByDate]);

  // --- Right pane persistence ---
  useEffect(() => {
    localStorage.setItem('rightPaneOpen', rightPaneOpen ? '1' : '0');
  }, [rightPaneOpen]);

  // --- Load graph ---
  const loadGraph = useCallback(async () => {
    try {
      const data = await fetchGraph(db);
      const clone = cloneGraphData(data);
      setOriginalGraph(clone);
      setCurrentView(cloneGraphData(clone));
      setSelectedId(null);
      setDetailNode(null);
      setSearchValue('');
    } catch (err) {
      console.error('Failed to load graph', err);
    }
  }, [db]);

  useEffect(() => {
    loadGraph();
  }, [loadGraph]);

  // --- URL param init ---
  useEffect(() => {
    if (!originalGraph) return;
    const params = new URLSearchParams(window.location.search);
    const qDoc = params.get('doc');
    const qDepth = Math.max(1, Math.min(3, parseInt(params.get('depth') || '1', 10) || 1));
    const qPDepth = Math.max(0, Math.min(2, parseInt(params.get('pdepth') || '0', 10) || 0));
    if (qDoc) {
      setSearchValue(qDoc);
      setDepth(qDepth);
      setPdepth(qPDepth);
      const filtered = filterGraphById(cloneGraphData(originalGraph), qDoc, qDepth, qPDepth);
      setCurrentView(filtered);
      setSelectedId(qDoc);
      const node = filtered.nodes.find((n) => n.id === qDoc) || null;
      setDetailNode(node);
    }
    // Only run once when originalGraph first loads
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [originalGraph]);

  // --- Derived ---
  const nodesMap = useMemo(() => {
    const map = new Map<string, GraphNode>();
    if (currentView) {
      currentView.nodes.forEach((n) => map.set(n.id, n));
    }
    return map;
  }, [currentView]);

  // --- Actions ---
  const setURLParams = (doc: string | null, d: number, pd: number) => {
    const url = new URL(window.location.href);
    if (doc) url.searchParams.set('doc', doc);
    else url.searchParams.delete('doc');
    if (d) url.searchParams.set('depth', String(d));
    else url.searchParams.delete('depth');
    url.searchParams.set('pdepth', String(pd ?? 0));
    window.history.replaceState({}, '', url);
  };

  const clearURLParams = () => {
    const url = new URL(window.location.href);
    url.searchParams.delete('doc');
    url.searchParams.delete('depth');
    url.searchParams.delete('pdepth');
    window.history.replaceState({}, '', url);
  };

  const handleFilter = useCallback(() => {
    if (!originalGraph || !searchValue.trim()) return;
    let targetId = searchValue.trim();

    const exists = originalGraph.nodes.find((n) => n.id === targetId);
    if (!exists) {
      const lc = targetId.toLowerCase();
      const candidates = originalGraph.nodes.filter((n) =>
        (n.title || '').toLowerCase().includes(lc),
      );
      if (candidates.length === 1) {
        targetId = candidates[0].id;
        setSearchValue(targetId);
      } else {
        alert('No exact doc_number match. Pick from dropdown or type full doc_number.');
        return;
      }
    }

    const filtered = filterGraphById(cloneGraphData(originalGraph), targetId, depth, pdepth);
    setURLParams(targetId, depth, pdepth);
    setSelectedId(targetId);
    setCurrentView(filtered);
    const node = filtered.nodes.find((n) => n.id === targetId) || null;
    setDetailNode(node);
  }, [originalGraph, searchValue, depth, pdepth]);

  const handleClear = useCallback(() => {
    if (!originalGraph) return;
    setSearchValue('');
    setDepth(1);
    setPdepth(0);
    clearURLParams();
    setSelectedId(null);
    setDetailNode(null);
    setCurrentView(cloneGraphData(originalGraph));
  }, [originalGraph]);

  // Re-filter when depth/pdepth changes and there's a selection
  useEffect(() => {
    if (!originalGraph || !selectedId) return;
    const filtered = filterGraphById(cloneGraphData(originalGraph), selectedId, depth, pdepth);
    setURLParams(selectedId, depth, pdepth);
    setCurrentView(filtered);
  }, [depth, pdepth, originalGraph, selectedId]);

  const handleSelectNode = useCallback(
    (id: string) => {
      setSearchValue(id);
      // Trigger filter with the new id
      if (!originalGraph) return;
      const filtered = filterGraphById(cloneGraphData(originalGraph), id, depth, pdepth);
      setURLParams(id, depth, pdepth);
      setSelectedId(id);
      setCurrentView(filtered);
      const node = filtered.nodes.find((n) => n.id === id) || null;
      setDetailNode(node);
    },
    [originalGraph, depth, pdepth],
  );

  const handleHoverNode = useCallback(
    (node: GraphNode | null) => {
      if (node) {
        setDetailNode(node);
        setHighlightedId(node.id);
      } else {
        // Revert to selected node detail
        if (selectedId && currentView) {
          const sel = currentView.nodes.find((n) => n.id === selectedId) || null;
          setDetailNode(sel);
        }
        setHighlightedId(null);
      }
    },
    [selectedId, currentView],
  );

  const handleSidebarHover = useCallback(
    (node: GraphNode | null) => {
      if (node) {
        setDetailNode(node);
        setHighlightedId(node.id);
      } else {
        if (selectedId && currentView) {
          const sel = currentView.nodes.find((n) => n.id === selectedId) || null;
          setDetailNode(sel);
        }
        setHighlightedId(null);
      }
    },
    [selectedId, currentView],
  );

  const handleCopyLink = useCallback(async () => {
    if (selectedId) setURLParams(selectedId, depth, pdepth);
    const link = window.location.href;
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(link);
      }
    } catch {
      // Fallback
      const ta = document.createElement('textarea');
      ta.value = link;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      try { document.execCommand('copy'); } catch { /* ignore */ }
      document.body.removeChild(ta);
    }
  }, [selectedId, depth, pdepth]);

  const handleDbChange = useCallback((newDb: string) => {
    setDb(newDb);
    clearURLParams();
  }, []);

  // --- Render ---
  if (!currentView) {
    return (
      <div style={{ padding: 32, color: 'var(--text)' }}>
        Loading graph...
      </div>
    );
  }

  return (
    <>
      <Header db={db} onDbChange={handleDbChange} onOpenSettings={() => setSettingsOpen(true)} />
      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        db={db}
        theme={theme}
        onThemeChange={setTheme}
        onImportDone={loadGraph}
      />
      <main className={rightPaneOpen ? '' : 'right-collapsed'}>
        <LeftSidebar
          nodes={currentView.nodes}
          selectedId={selectedId}
          onSelect={handleSelectNode}
          onHover={handleSidebarHover}
        />
        <ControlBar
          searchValue={searchValue}
          onSearchChange={setSearchValue}
          depth={depth}
          onDepthChange={setDepth}
          pdepth={pdepth}
          onPdepthChange={setPdepth}
          showTitles={showTitles}
          onShowTitlesChange={setShowTitles}
          showDocNumbers={showDocNumbers}
          onShowDocNumbersChange={setShowDocNumbers}
          sortByDate={sortByDate}
          onSortByDateChange={setSortByDate}
          onFilter={handleFilter}
          onClear={handleClear}
          onCopyLink={handleCopyLink}
          allNodes={originalGraph?.nodes || []}
        />
        <GraphView
          data={currentView}
          selectedId={selectedId}
          showTitles={showTitles}
          showDocNumbers={showDocNumbers}
          sortByDate={sortByDate}
          onSelectNode={handleSelectNode}
          onHoverNode={handleHoverNode}
          highlightedId={highlightedId}
        />
        <DetailSidebar
          node={detailNode}
          links={currentView.links}
          nodesMap={nodesMap}
          collapsed={!rightPaneOpen}
          onToggle={() => setRightPaneOpen((v) => !v)}
          onSelectNode={handleSelectNode}
          onHoverNode={(id) => {
            if (id) {
              const n = nodesMap.get(id) || null;
              setDetailNode(n);
              setHighlightedId(id);
            } else {
              if (selectedId) {
                const sel = nodesMap.get(selectedId) || null;
                setDetailNode(sel);
              }
              setHighlightedId(null);
            }
          }}
        />
      </main>
    </>
  );
}

export default App;

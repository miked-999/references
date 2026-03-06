import React from 'react';

interface HeaderProps {
    db: string;
    onDbChange: (db: string) => void;
    onOpenSettings: () => void;
}

const Header: React.FC<HeaderProps> = ({ db, onDbChange, onOpenSettings }) => {
    return (
        <header>
            <div className="brand">
                <h1>References Graph</h1>
                <p>Visualizing connections between reports.</p>
            </div>
            <div className="db-select">
                <label htmlFor="db-select" style={{ marginRight: 6 }}>
                    Database
                </label>
                <select
                    id="db-select"
                    value={db}
                    onChange={(e) => onDbChange(e.target.value)}
                >
                    <option value="sample_data">sample_data</option>
                    <option value="smr_data">smr_data</option>
                </select>
            </div>
            <button
                id="settings-btn"
                type="button"
                onClick={onOpenSettings}
                aria-label="Settings"
            >
                <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="3" />
                    <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
                </svg>
            </button>
        </header>
    );
};

export default Header;

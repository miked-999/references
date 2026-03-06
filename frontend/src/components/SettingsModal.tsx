import React, { useRef, useState } from 'react';
import { importReports } from '../api';

interface SettingsModalProps {
    open: boolean;
    onClose: () => void;
    db: string;
    theme: string;
    onThemeChange: (theme: string) => void;
    onImportDone: () => void;
}

const SettingsModal: React.FC<SettingsModalProps> = ({
    open,
    onClose,
    db,
    theme,
    onThemeChange,
    onImportDone,
}) => {
    const fileRef = useRef<HTMLInputElement>(null);
    const [truncate, setTruncate] = useState(false);
    const [status, setStatus] = useState('');

    const handleImport = async () => {
        const file = fileRef.current?.files?.[0];
        if (!file) {
            setStatus('Please choose a JSON file.');
            return;
        }
        setStatus('Importing...');
        try {
            const result = await importReports(file, truncate, db);
            setStatus(
                `Imported ${result.imported_papers} papers and ${result.imported_references} references.`,
            );
            onImportDone();
        } catch (e) {
            setStatus(`Import failed: ${e}`);
        }
    };

    if (!open) return null;

    return (
        <div id="settings-modal" className="open">
            <div className="modal-backdrop" onClick={onClose} />
            <div className="modal-panel">
                <div className="modal-header">
                    <h3>Settings</h3>
                    <button className="close" onClick={onClose}>
                        &times;
                    </button>
                </div>
                <div className="modal-content">
                    <h4>Bulk Import JSON</h4>
                    <p>
                        Upload a JSON array of reports with fields: doc_number, title,
                        author, issued_date, version, summary, references.
                    </p>
                    <div className="import-row">
                        <input
                            type="file"
                            ref={fileRef}
                            accept="application/json"
                        />
                        <label className="checkbox">
                            <input
                                type="checkbox"
                                checked={truncate}
                                onChange={(e) => setTruncate(e.target.checked)}
                            />
                            Truncate existing data
                        </label>
                        <button type="button" onClick={handleImport}>
                            Import
                        </button>
                    </div>
                    {status && <div className="muted">{status}</div>}

                    <h4 style={{ marginTop: 16 }}>Appearance</h4>
                    <div className="theme-row">
                        <label htmlFor="theme-select" className="checkbox">
                            Theme
                        </label>
                        <select
                            id="theme-select"
                            value={theme}
                            onChange={(e) => onThemeChange(e.target.value)}
                        >
                            <option value="system">System</option>
                            <option value="light">Light</option>
                            <option value="dark">Dark</option>
                        </select>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default SettingsModal;

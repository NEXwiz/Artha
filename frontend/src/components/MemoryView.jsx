import { useState, useEffect } from 'react';
import { Trash2, Brain, RefreshCw } from 'lucide-react';
import { getMemories, deleteMemory } from '../api/client';

export default function MemoryView() {
  const [memories, setMemories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => { loadMemories(); }, []);

  async function loadMemories() {
    setLoading(true);
    setError('');
    try {
      const res = await getMemories();
      setMemories(res.memories || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleDelete(id) {
    try {
      await deleteMemory(id);
      setMemories(prev => prev.filter(m => m.id !== id));
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) return <div className="empty-state"><div className="loading-dots"><span /><span /><span /></div></div>;

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
          Artha remembers your preferences, budgets, and financial context across sessions via Mem0.
        </p>
        <button onClick={loadMemories}
          style={{
            display: 'flex', alignItems: 'center', gap: 6, padding: '8px 16px',
            borderRadius: 8, background: 'var(--bg-glass)', border: '1px solid var(--border-glass)',
            color: 'var(--text-secondary)', cursor: 'pointer', fontSize: 13, fontFamily: 'inherit',
          }}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {error && (
        <div style={{ padding: 16, background: 'var(--accent-red-bg)', border: '1px solid rgba(239,68,68,0.2)',
          borderRadius: 12, marginBottom: 16, color: 'var(--accent-red)', fontSize: 13 }}>
          {error}
        </div>
      )}

      {memories.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Brain size={48} /></div>
          <h3>No memories yet</h3>
          <p>Chat with Artha and set budgets or preferences — they'll appear here.</p>
        </div>
      ) : (
        <div className="memory-grid">
          {memories.map((m, i) => (
            <div key={m.id || i} className="glass-card memory-card">
              <button className="memory-delete" onClick={() => handleDelete(m.id)} title="Delete memory">
                <Trash2 size={14} />
              </button>
              <div className="memory-text">{m.memory}</div>
              <div className="memory-date">
                {m.created_at ? new Date(m.created_at).toLocaleDateString('en-IN', {
                  day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
                }) : 'Unknown date'}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

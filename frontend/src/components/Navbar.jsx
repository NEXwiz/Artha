import { Activity } from 'lucide-react';

const viewTitles = {
  chat: '💬 Chat with Artha',
  dashboard: '📊 Spending Dashboard',
  memory: '🧠 Agent Memory',
};

export default function Navbar({ activeView }) {
  return (
    <header className="navbar">
      <h2>{viewTitles[activeView] || 'Artha'}</h2>
      <div className="nav-right">
        <div className="status-badge">
          <span className="status-dot"></span>
          <Activity size={14} />
          MCP Connected
        </div>
      </div>
    </header>
  );
}

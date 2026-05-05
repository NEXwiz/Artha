import { MessageSquare, BarChart3, Brain, Wallet } from 'lucide-react';

const navItems = [
  { id: 'chat', label: 'Chat with Artha', icon: MessageSquare },
  { id: 'dashboard', label: 'Spending Dashboard', icon: BarChart3 },
  { id: 'memory', label: 'Agent Memory', icon: Brain },
];

export default function Sidebar({ activeView, onViewChange }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="logo-icon">
          <Wallet size={22} />
        </div>
        <div>
          <h1>Artha</h1>
          <span>Personal Finance Agent</span>
        </div>
      </div>

      <nav className="sidebar-nav">
        {navItems.map(item => (
          <div
            key={item.id}
            className={`nav-item ${activeView === item.id ? 'active' : ''}`}
            onClick={() => onViewChange(item.id)}
          >
            <item.icon className="nav-icon" size={20} />
            {item.label}
          </div>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="user-info">
          <div className="avatar">VG</div>
          <div>
            <div className="user-name">Vaibhav Gupta</div>
            <div className="user-role">HDFC Savings • XXXX4523</div>
          </div>
        </div>
      </div>
    </aside>
  );
}

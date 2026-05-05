import { useState } from 'react';
import Sidebar from './components/Sidebar';
import Navbar from './components/Navbar';
import ChatView from './components/ChatView';
import DashboardView from './components/DashboardView';
import MemoryView from './components/MemoryView';

export default function App() {
  const [activeView, setActiveView] = useState('chat');

  const renderView = () => {
    switch (activeView) {
      case 'chat': return <ChatView />;
      case 'dashboard': return <DashboardView />;
      case 'memory': return <MemoryView />;
      default: return <ChatView />;
    }
  };

  return (
    <div className="app-layout">
      <Sidebar activeView={activeView} onViewChange={setActiveView} />
      <div className="main-content">
        <Navbar activeView={activeView} />
        <div className="page-content">
          {renderView()}
        </div>
      </div>
    </div>
  );
}

import { useState } from 'react';
import Layout from './components/Layout';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import ClientManager from './pages/ClientManager';
import PolicyEngine from './pages/PolicyEngine';

function App() {
  const [activeTab, setActiveTab] = useState('dashboard');

  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard': return <Dashboard />;
      case 'clients': return <ClientManager />;
      case 'policies': return <PolicyEngine />;
      default: return <Dashboard />;
    }
  };

  return (
    <Layout>
      <Sidebar activeTab={activeTab} onTabChange={setActiveTab} />
      <main className="main-content">
        {renderContent()}
      </main>
    </Layout>
  );
}

export default App;

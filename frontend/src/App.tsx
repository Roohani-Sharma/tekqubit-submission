import React, { useEffect, useState } from 'react';
import { api } from './api/client';
import { Sidebar, type NavPage } from './components/Sidebar';
import { UploadModal } from './components/UploadModal';
import { DashboardPage } from './pages/DashboardPage';
import { InventoryPage } from './pages/InventoryPage';
import { InvestigationPage } from './pages/InvestigationPage';
import { ActionCentrePage } from './pages/ActionCentrePage';
import { AnalyticsPage } from './pages/AnalyticsPage';

export function App() {
  const [activePage, setActivePage] = useState<NavPage>('dashboard');
  const [selectedVehicleId, setSelectedVehicleId] = useState<string>('INV-1024');
  const [locations, setLocations] = useState<string[]>([
    'Metro North',
    'Westside Auto Mall',
    'Southpoint Motors',
    'Eastgate Pre-Owned',
  ]);
  const [categories, setCategories] = useState<string[]>([
    'Compact',
    'Hybrid/EV',
    'Luxury',
    'SUV',
    'Sedan',
    'Truck',
  ]);
  const [pendingCount, setPendingCount] = useState<number>(0);
  const [modelMae, setModelMae] = useState<number>(3.8);
  const [uploadOpen, setUploadOpen] = useState<boolean>(false);
  const [refreshToken, setRefreshToken] = useState<number>(0);

  const syncGlobalMeta = async () => {
    try {
      const [dash, pending] = await Promise.all([
        api.getDashboard(),
        api.getRecommendations({ status: 'Pending' }),
      ]);
      setLocations(dash.locations);
      setCategories(dash.categories);
      setModelMae(dash.model_mae);
      setPendingCount(pending.length);
    } catch {
      // page-level error banners handle connectivity feedback
    }
  };

  useEffect(() => {
    syncGlobalMeta();
  }, [refreshToken]);

  const handleInvestigate = (vehicleId: string) => {
    setSelectedVehicleId(vehicleId);
    setActivePage('investigation');
  };

  const triggerRefresh = () => {
    setRefreshToken((n) => n + 1);
  };

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        onOpenUpload={() => setUploadOpen(true)}
        pendingActionsCount={pendingCount}
        modelMae={modelMae}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Utility Strip */}
        <header className="h-14 bg-white border-b border-slate-200/80 px-6 flex items-center justify-between gap-4 shrink-0">
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-teal-500" />
              Synthetic Demo Dataset
            </span>
            <span className="hidden md:inline text-slate-400">
              PREDICT → DETECT → INVESTIGATE → EXPLAIN → ACT & TRACK
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => handleInvestigate('INV-1024')}
              className="text-xs font-medium px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 text-slate-700 transition-colors"
            >
              Demo Scenario: INV-1024
            </button>
          </div>
        </header>

        {/* Main Workspace */}
        <main className="flex-1 p-6 max-w-[1440px] w-full mx-auto">
          {activePage === 'dashboard' && (
            <DashboardPage
              onInvestigate={handleInvestigate}
              onNavigateInventory={() => setActivePage('inventory')}
              onNavigateActions={() => setActivePage('actions')}
              refreshToken={refreshToken}
            />
          )}

          {activePage === 'inventory' && (
            <InventoryPage
              locations={locations}
              categories={categories}
              onInvestigate={handleInvestigate}
              refreshToken={refreshToken}
            />
          )}

          {activePage === 'investigation' && (
            <InvestigationPage
              vehicleId={selectedVehicleId}
              onSelectVehicle={(id) => setSelectedVehicleId(id)}
              onBackToInventory={() => setActivePage('inventory')}
              onActionCreated={triggerRefresh}
              onOpenActionCentre={() => setActivePage('actions')}
            />
          )}

          {activePage === 'actions' && (
            <ActionCentrePage
              onInvestigate={handleInvestigate}
              onUpdated={triggerRefresh}
              refreshToken={refreshToken}
            />
          )}

          {activePage === 'analytics' && <AnalyticsPage refreshToken={refreshToken} />}
        </main>
      </div>

      <UploadModal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onUploaded={triggerRefresh}
      />
    </div>
  );
}

export default App;

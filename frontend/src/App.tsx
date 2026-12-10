import { useState } from 'react';
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { SessionProvider } from './context/SessionContext';
import { AboutPage } from './pages/AboutPage';
import { DashboardPage } from './pages/DashboardPage';
import { ImageDetectionPage } from './pages/ImageDetectionPage';
import { LiveCameraPage } from './pages/LiveCameraPage';
import { VideoDetectionPage } from './pages/VideoDetectionPage';

const PAGE_META: Record<string, { title: string; subtitle: string }> = {
  '/': {
    title: 'Mission Dashboard',
    subtitle: 'Real-time session telemetry and aerial detection shortcuts',
  },
  '/image-detection': {
    title: 'Image Detection',
    subtitle: 'Single-frame aerial human detection and bounding-box export',
  },
  '/video-detection': {
    title: 'Video Detection',
    subtitle: 'Frame-by-frame drone video analysis and H.264 MP4 export',
  },
  '/live-camera': {
    title: 'Live Camera',
    subtitle: 'Laptop webcam preview and stream lifecycle management',
  },
  '/about': {
    title: 'About Project',
    subtitle: 'System architecture, technology stack, and safety boundaries',
  },
};

function AppShell() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const location = useLocation();
  const meta = PAGE_META[location.pathname] ?? {
    title: 'AeroResQ AI',
    subtitle: 'Drone-Based Disaster Management System',
  };

  return (
    <div className="flex min-h-screen bg-[#F4F8F7] text-[#172B35]">
      <Sidebar
        mobileOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          title={meta.title}
          subtitle={meta.subtitle}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
        />
        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/image-detection" element={<ImageDetectionPage />} />
            <Route path="/video-detection" element={<VideoDetectionPage />} />
            <Route path="/live-camera" element={<LiveCameraPage />} />
            <Route path="/about" element={<AboutPage />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <SessionProvider>
        <AppShell />
      </SessionProvider>
    </BrowserRouter>
  );
}

import { Outlet, useLocation } from "react-router-dom";
import { Header } from "../components/layout/Header";
import { Sidebar } from "../components/layout/Sidebar";
import { MotionPage } from "../components/motion/MotionPrimitives";

export function AppLayout() {
  const { pathname } = useLocation();

  return (
    <div className="flex min-h-screen overflow-x-hidden bg-surface-canvas text-charcoal-900">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Header />
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <MotionPage key={pathname}>
            <Outlet />
          </MotionPage>
        </main>
      </div>
    </div>
  );
}

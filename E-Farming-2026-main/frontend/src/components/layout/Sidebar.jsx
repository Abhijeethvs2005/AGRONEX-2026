import { AnimatePresence, motion } from "framer-motion";
import { ChevronRight, MapPin, X } from "lucide-react";
import { NavLink } from "react-router-dom";
import { SIDEBAR_NAV_GROUPS } from "../../config/navigation";
import { useAppContext } from "../../context/AppContext";
import { useLanguage } from "../../context/LanguageContext";
import { cn } from "../../utils/cn";
import { AgronexLogo } from "../brand/AgronexLogo";

function SidebarContent({ collapsed = false, onNavigate, showClose = false, onClose }) {
  const { selectedRegion } = useAppContext();
  const { t } = useLanguage();

  return (
    <div className="flex h-full flex-col bg-gradient-to-b from-forest-950 via-forest-900 to-forest-900 text-slate-100">
      {/* Brand */}
      <div
        className={cn(
          "flex h-16 shrink-0 items-center border-b border-white/10 px-3.5",
          collapsed ? "justify-center" : "justify-between px-4",
        )}
      >
        <NavLink
          to="/dashboard"
          onClick={onNavigate}
          title="AGRONEX"
          className="flex items-center overflow-hidden"
        >
          <AgronexLogo compact={collapsed} dark subtitle="Karnataka Smart Farm" />
        </NavLink>
        {showClose && !collapsed && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation menu"
            className="rounded-lg p-1.5 text-emerald-100/80 transition hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Navigation Groups */}
      <nav
        aria-label="Primary Sidebar"
        className="flex-1 space-y-4 overflow-y-auto px-2.5 py-4"
      >
        {SIDEBAR_NAV_GROUPS.map((group) => (
          <div key={group.id}>
            {!collapsed && (
              <p className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-widest text-agri-200/55">
                {t(group.labelKey, group.label)}
              </p>
            )}
            <ul className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <li key={item.path}>
                    <NavLink
                      to={item.path}
                      end={item.path === "/finance"}
                      onClick={onNavigate}
                      title={collapsed ? t(item.titleKey, item.title) : undefined}
                      className={({ isActive }) =>
                        cn(
                          "group flex items-center rounded-xl px-2.5 py-2 text-sm font-medium transition-all duration-150",
                          isActive
                            ? "bg-agri-600 text-white shadow-sm ring-1 ring-agri-400/30"
                            : "text-emerald-50/80 hover:bg-white/10 hover:text-white",
                          collapsed ? "justify-center px-2" : "justify-between",
                        )
                      }
                    >
                      <span className="flex items-center gap-2.5 truncate">
                        <Icon className="h-4 w-4 shrink-0 transition-transform duration-150 group-hover:scale-105" />
                        {!collapsed && (
                          <span className="truncate">{t(item.titleKey, item.title)}</span>
                        )}
                      </span>
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      {/* Region Context Footer */}
      {!collapsed && (
        <div className="border-t border-white/10 p-3">
          <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-forest-950/60 px-3 py-2 text-xs text-emerald-100/90">
            <MapPin className="h-3.5 w-3.5 shrink-0 text-agri-400" />
            <span className="truncate">{selectedRegion}</span>
          </div>
        </div>
      )}
    </div>
  );
}

export function Sidebar() {
  const {
    sidebarCollapsed,
    setSidebarCollapsed,
    mobileMenuOpen,
    setMobileMenuOpen,
  } = useAppContext();

  const isExpandedDesktop = !sidebarCollapsed;

  return (
    <>
      {/* Desktop Compact Icon Rail (always visible by default at 76px) */}
      <aside
        aria-label="Compact Navigation Rail"
        className="relative hidden w-[76px] shrink-0 border-r border-forest-950/20 lg:block"
      >
        <div className="sticky top-0 h-screen">
          <SidebarContent
            collapsed={true}
            onNavigate={() => setSidebarCollapsed(true)}
          />
          <button
            type="button"
            onClick={() => setSidebarCollapsed(false)}
            aria-label="Expand sidebar"
            title="Expand sidebar"
            className="absolute -right-3 top-20 z-20 flex h-6 w-6 items-center justify-center rounded-full border border-border-subtle bg-white text-forest-900 shadow-sm transition hover:bg-agri-50"
          >
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </aside>

      {/* Desktop Expanded Slide-Over Drawer (click outside or pick route closes it) */}
      <AnimatePresence>
        {isExpandedDesktop && (
          <div className="fixed inset-0 z-50 hidden lg:flex">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              onClick={() => setSidebarCollapsed(true)}
              aria-hidden="true"
              className="fixed inset-0 bg-forest-950/30 backdrop-blur-[1.5px]"
            />
            <motion.aside
              initial={{ x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ type: "spring", stiffness: 340, damping: 32 }}
              className="relative z-10 flex h-full w-64 flex-col border-r border-white/10 shadow-2xl"
            >
              <SidebarContent
                collapsed={false}
                showClose={true}
                onClose={() => setSidebarCollapsed(true)}
                onNavigate={() => setSidebarCollapsed(true)}
              />
            </motion.aside>
          </div>
        )}
      </AnimatePresence>

      {/* Mobile Slide-In Drawer */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              onClick={() => setMobileMenuOpen(false)}
              className="fixed inset-0 bg-forest-950/50 backdrop-blur-[2px]"
            />
            <motion.aside
              initial={{ x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ type: "spring", stiffness: 320, damping: 32 }}
              className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col shadow-2xl"
            >
              <SidebarContent
                collapsed={false}
                showClose={true}
                onClose={() => setMobileMenuOpen(false)}
                onNavigate={() => setMobileMenuOpen(false)}
              />
            </motion.aside>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}

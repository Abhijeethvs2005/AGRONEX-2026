import { AnimatePresence, motion } from "framer-motion";
import {
  ChevronLeft,
  ChevronRight,
  MapPin,
  Sprout,
  X,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { SIDEBAR_NAV_GROUPS } from "../../config/navigation";
import { useAppContext } from "../../context/AppContext";
import { cn } from "../../utils/cn";

function SidebarContent({ collapsed = false, onNavigate }) {
  const { selectedRegion } = useAppContext();

  return (
    <div className="flex h-full flex-col bg-forest-900 text-slate-100">
      {/* Brand */}
      <div className="flex h-16 shrink-0 items-center justify-between border-b border-white/10 px-4">
        <NavLink
          to="/"
          onClick={onNavigate}
          className="flex items-center gap-2.5 overflow-hidden"
        >
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-agri-500 text-forest-950 shadow-sm">
            <Sprout className="h-5 w-5" />
          </span>
          {!collapsed && (
            <div className="leading-tight">
              <span className="block font-display text-base font-bold tracking-tight text-white">
                AGRONEX
              </span>
              <span className="block text-[11px] font-medium text-agri-200/80">
                Karnataka Smart Farm
              </span>
            </div>
          )}
        </NavLink>
      </div>

      {/* Navigation Groups */}
      <nav
        aria-label="Primary Sidebar"
        className="flex-1 space-y-5 overflow-y-auto px-3 py-4"
      >
        {SIDEBAR_NAV_GROUPS.map((group) => (
          <div key={group.id}>
            {!collapsed && (
              <p className="mb-1.5 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-emerald-200/55">
                {group.label}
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
                      title={collapsed ? item.title : undefined}
                      className={({ isActive }) =>
                        cn(
                          "group flex items-center justify-between rounded-lg px-2.5 py-2 text-sm font-medium transition-colors",
                          isActive
                            ? "bg-agri-600 text-white shadow-xs"
                            : "text-emerald-50/80 hover:bg-white/8 hover:text-white",
                          collapsed && "justify-center px-2",
                        )
                      }
                    >
                      <span className="flex items-center gap-2.5 truncate">
                        <Icon className="h-4 w-4 shrink-0" />
                        {!collapsed && (
                          <span className="truncate">{item.title}</span>
                        )}
                      </span>
                      {!collapsed && !item.implemented && (
                        <span className="ml-2 shrink-0 rounded bg-white/10 px-1.5 py-0.5 text-[10px] font-medium text-emerald-100/75">
                          Soon
                        </span>
                      )}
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
          <div className="flex items-center gap-2 rounded-lg bg-forest-950/60 px-3 py-2 text-xs text-emerald-100/85">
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

  return (
    <>
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "relative hidden shrink-0 border-r border-forest-950/20 lg:block transition-[width] duration-200",
          sidebarCollapsed ? "w-[74px]" : "w-64",
        )}
      >
        <div className="sticky top-0 h-screen">
          <SidebarContent collapsed={sidebarCollapsed} />
          <button
            type="button"
            onClick={() => setSidebarCollapsed((prev) => !prev)}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="absolute -right-3 top-20 z-10 flex h-6 w-6 items-center justify-center rounded-full border border-border-subtle bg-white text-forest-900 shadow-sm transition hover:bg-agri-50"
          >
            {sidebarCollapsed ? (
              <ChevronRight className="h-3.5 w-3.5" />
            ) : (
              <ChevronLeft className="h-3.5 w-3.5" />
            )}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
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
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
                className="absolute right-3 top-4 z-20 rounded-lg p-1.5 text-emerald-100 hover:bg-white/10 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
              <SidebarContent onNavigate={() => setMobileMenuOpen(false)} />
            </motion.aside>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}

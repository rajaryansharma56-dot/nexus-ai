import { Outlet, useLocation } from "react-router-dom";
import Sidebar from "../components/navigation/Sidebar";
import Topbar from "../components/navigation/Topbar";

const pageDetails: Record<string, { title: string; description: string }> = {
  "/": {
    title: "Overview",
    description: "Your business command center",
  },
  "/assistant": {
    title: "AI Assistant",
    description: "Your intelligent business assistant",
  },
  "/organizations": {
    title: "Organizations",
    description: "Manage your business workspaces",
  },
  "/crm": {
    title: "CRM",
    description: "Manage customer relationships",
  },
  "/workflows": {
    title: "Workflows",
    description: "Automate your business operations",
  },
  "/documents": {
    title: "Documents",
    description: "Manage and analyze business documents",
  },
};

export default function DashboardLayout() {
  const location = useLocation();

  const currentPage = pageDetails[location.pathname] ?? {
    title: "NEXUS AI",
    description: "Business intelligence platform",
  };

  return (
    <div className="flex min-h-screen bg-[#0b1020]">
      <Sidebar />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar
          title={currentPage.title}
          description={currentPage.description}
        />

        <main className="flex-1 p-5 sm:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
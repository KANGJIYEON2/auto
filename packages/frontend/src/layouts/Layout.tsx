import { Outlet, Link, useNavigate } from "react-router-dom";
import { useAuthStore } from "../stores/auth";
import { useEffect } from "react";
import { Home, LogOut, Plus } from "lucide-react";

export default function Layout() {
  const { user, loadUser, logout } = useAuthStore();
  const navigate = useNavigate();

  useEffect(() => {
    loadUser();
  }, [loadUser]);

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-6xl mx-auto px-4 h-14 flex items-center justify-between">
          <Link to="/" className="font-bold text-lg text-gray-900">
            인테리어 마케팅
          </Link>
          <div className="flex items-center gap-4">
            <Link
              to="/projects/new"
              className="flex items-center gap-1.5 bg-blue-600 text-white px-3 py-1.5 rounded-lg text-sm hover:bg-blue-700"
            >
              <Plus size={16} />새 프로젝트
            </Link>
            <Link to="/" className="text-gray-500 hover:text-gray-700">
              <Home size={20} />
            </Link>
            {user && (
              <span className="text-sm text-gray-500">{user.name}</span>
            )}
            <button
              onClick={() => {
                logout();
                navigate("/login");
              }}
              className="text-gray-400 hover:text-gray-600"
            >
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </header>
      <main className="max-w-6xl mx-auto px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}

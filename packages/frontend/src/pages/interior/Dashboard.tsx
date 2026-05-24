import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getProjects } from "../../api/interior";
import { Plus, Image, FileText, Eye } from "lucide-react";

interface Project {
  id: number;
  title: string;
  style: string | null;
  region: string | null;
  area_pyeong: number | null;
  status: string;
  photo_count: number;
  content_count: number;
  has_portfolio: boolean;
  updated_at: string;
}

export default function Dashboard() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getProjects()
      .then((res) => setProjects(res.data.items))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-center py-12 text-gray-400">불러오는 중...</div>;
  }

  if (projects.length === 0) {
    return (
      <div className="text-center py-20">
        <div className="text-gray-300 text-6xl mb-4">
          <Image className="mx-auto" size={64} />
        </div>
        <h2 className="text-lg font-medium text-gray-600 mb-2">
          아직 프로젝트가 없습니다
        </h2>
        <p className="text-sm text-gray-400 mb-6">
          시공 사진을 올리고 AI가 블로그 글을 만들어드립니다
        </p>
        <Link
          to="/projects/new"
          className="inline-flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
        >
          <Plus size={18} />첫 프로젝트 만들기
        </Link>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold">내 프로젝트</h1>
        <Link
          to="/projects/new"
          className="flex items-center gap-1.5 bg-blue-600 text-white px-3 py-1.5 rounded-lg text-sm hover:bg-blue-700"
        >
          <Plus size={16} />새 프로젝트
        </Link>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {projects.map((p) => (
          <Link
            key={p.id}
            to={`/projects/${p.id}`}
            className="bg-white rounded-xl border p-4 hover:shadow-md transition-shadow"
          >
            <h3 className="font-medium text-gray-900 mb-1 truncate">
              {p.title}
            </h3>
            <div className="text-xs text-gray-400 mb-3">
              {[p.region, p.area_pyeong && `${p.area_pyeong}평`, p.style]
                .filter(Boolean)
                .join(" / ") || "정보 없음"}
            </div>
            <div className="flex items-center gap-3 text-xs text-gray-500">
              <span className="flex items-center gap-1">
                <Image size={14} />{p.photo_count}
              </span>
              <span className="flex items-center gap-1">
                <FileText size={14} />{p.content_count}
              </span>
              {p.has_portfolio && (
                <span className="flex items-center gap-1 text-green-600">
                  <Eye size={14} />공개
                </span>
              )}
            </div>
            <div className="mt-2 text-xs text-gray-300">
              {new Date(p.updated_at).toLocaleDateString("ko-KR")}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}

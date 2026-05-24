import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  getProject,
  deleteProject,
  getPhotos,
  deletePhoto,
  enhancePhoto,
  enhanceAllPhotos,
  generateBlog,
  getContents,
  createPortfolio,
} from "../../api/interior";
import PhotoUploader from "../../components/interior/PhotoUploader";
import PhotoGrid from "../../components/interior/PhotoGrid";
import BlogPreview from "../../components/interior/BlogPreview";
import toast from "react-hot-toast";
import { Wand2, FileText, Eye, Trash2, Loader2 } from "lucide-react";

type Tab = "photos" | "blog" | "portfolio";

export default function ProjectDetail() {
  const { id } = useParams<{ id: string }>();
  const projectId = parseInt(id!);
  const navigate = useNavigate();

  const [project, setProject] = useState<any>(null);
  const [photos, setPhotos] = useState<any[]>([]);
  const [contents, setContents] = useState<any[]>([]);
  const [tab, setTab] = useState<Tab>("photos");
  const [showEnhanced, setShowEnhanced] = useState(true);
  const [enhancing, setEnhancing] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [tone, setTone] = useState("professional");
  const [loading, setLoading] = useState(true);

  const loadProject = useCallback(async () => {
    try {
      const { data } = await getProject(projectId);
      setProject(data);
    } catch {
      toast.error("프로젝트를 찾을 수 없습니다");
      navigate("/");
    }
  }, [projectId, navigate]);

  const loadPhotos = useCallback(async () => {
    const { data } = await getPhotos(projectId);
    setPhotos(data);
  }, [projectId]);

  const loadContents = useCallback(async () => {
    const { data } = await getContents(projectId);
    setContents(data);
  }, [projectId]);

  useEffect(() => {
    Promise.all([loadProject(), loadPhotos(), loadContents()]).finally(() =>
      setLoading(false)
    );
  }, [loadProject, loadPhotos, loadContents]);

  const handleDeletePhoto = async (photoId: number) => {
    if (!confirm("이 사진을 삭제하시겠습니까?")) return;
    await deletePhoto(projectId, photoId);
    loadPhotos();
  };

  const handleEnhanceOne = async (photoId: number) => {
    try {
      await enhancePhoto(projectId, photoId);
      toast.success("보정 완료");
      loadPhotos();
    } catch {
      toast.error("보정 실패");
    }
  };

  const handleEnhanceAll = async () => {
    setEnhancing(true);
    try {
      await enhanceAllPhotos(projectId);
      toast.success("전체 보정 완료");
      loadPhotos();
    } catch {
      toast.error("보정 실패");
    } finally {
      setEnhancing(false);
    }
  };

  const handleGenerateBlog = async () => {
    if (photos.length === 0) {
      toast.error("먼저 사진을 업로드해주세요");
      return;
    }
    setGenerating(true);
    try {
      await generateBlog(projectId, tone);
      toast.success("블로그 글이 생성되었습니다!");
      loadContents();
      setTab("blog");
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "생성 실패");
    } finally {
      setGenerating(false);
    }
  };

  const handleCreatePortfolio = async () => {
    const slug = prompt("포트폴리오 URL 슬러그를 입력하세요 (영문):", project?.title.replace(/\s+/g, "-").toLowerCase());
    if (!slug) return;
    try {
      await createPortfolio(projectId, {
        slug,
        display_title: project?.title,
        is_public: true,
      });
      toast.success("포트폴리오가 생성되었습니다");
      loadProject();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "생성 실패");
    }
  };

  const handleDeleteProject = async () => {
    if (!confirm("이 프로젝트를 삭제하시겠습니까? 모든 사진과 글이 삭제됩니다.")) return;
    await deleteProject(projectId);
    toast.success("삭제되었습니다");
    navigate("/");
  };

  if (loading) return <div className="text-center py-12 text-gray-400">불러오는 중...</div>;
  if (!project) return null;

  const pendingPhotos = photos.filter((p) => p.enhancement_status === "pending").length;

  return (
    <div>
      {/* 헤더 */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-gray-900">{project.title}</h1>
          <div className="text-sm text-gray-400 mt-1">
            {[project.region, project.area_pyeong && `${project.area_pyeong}평`, project.style, project.building_type]
              .filter(Boolean)
              .join(" / ")}
          </div>
        </div>
        <button onClick={handleDeleteProject} className="text-gray-400 hover:text-red-500">
          <Trash2 size={18} />
        </button>
      </div>

      {/* 탭 */}
      <div className="flex gap-1 mb-6 border-b">
        {([
          { key: "photos", label: "사진", icon: <Wand2 size={16} /> },
          { key: "blog", label: "블로그", icon: <FileText size={16} /> },
          { key: "portfolio", label: "포트폴리오", icon: <Eye size={16} /> },
        ] as const).map(({ key, label, icon }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium border-b-2 -mb-px ${
              tab === key
                ? "border-blue-600 text-blue-600"
                : "border-transparent text-gray-400 hover:text-gray-600"
            }`}
          >
            {icon}{label}
          </button>
        ))}
      </div>

      {/* 사진 탭 */}
      {tab === "photos" && (
        <div className="space-y-6">
          <PhotoUploader projectId={projectId} onUploaded={loadPhotos} />
          {photos.length > 0 && (
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <label className="flex items-center gap-2 text-sm text-gray-600">
                  <input
                    type="checkbox"
                    checked={showEnhanced}
                    onChange={(e) => setShowEnhanced(e.target.checked)}
                    className="rounded"
                  />
                  보정본 표시
                </label>
              </div>
              {pendingPhotos > 0 && (
                <button
                  onClick={handleEnhanceAll}
                  disabled={enhancing}
                  className="flex items-center gap-1.5 bg-purple-600 text-white px-3 py-1.5 rounded-lg text-sm hover:bg-purple-700 disabled:opacity-50"
                >
                  {enhancing ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />}
                  {enhancing ? "보정 중..." : `전체 보정 (${pendingPhotos}장)`}
                </button>
              )}
            </div>
          )}
          <PhotoGrid
            photos={photos}
            onDelete={handleDeletePhoto}
            onEnhance={handleEnhanceOne}
            showEnhanced={showEnhanced}
          />
        </div>
      )}

      {/* 블로그 탭 */}
      {tab === "blog" && (
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <select
              value={tone}
              onChange={(e) => setTone(e.target.value)}
              className="border rounded-lg px-3 py-1.5 text-sm"
            >
              <option value="professional">전문적</option>
              <option value="friendly">친근한</option>
              <option value="luxurious">고급스러운</option>
            </select>
            <button
              onClick={handleGenerateBlog}
              disabled={generating}
              className="flex items-center gap-1.5 bg-blue-600 text-white px-4 py-1.5 rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
            >
              {generating ? (
                <Loader2 size={14} className="animate-spin" />
              ) : (
                <FileText size={14} />
              )}
              {generating ? "생성 중... (30초~1분)" : "AI 블로그 글 생성"}
            </button>
          </div>
          <BlogPreview projectId={projectId} contents={contents} onRefresh={loadContents} />
        </div>
      )}

      {/* 포트폴리오 탭 */}
      {tab === "portfolio" && (
        <div className="text-center py-12">
          {project.has_portfolio ? (
            <div>
              <p className="text-green-600 font-medium mb-2">포트폴리오가 공개되어 있습니다</p>
              <p className="text-sm text-gray-400">
                공유 링크를 고객에게 전달하세요
              </p>
            </div>
          ) : (
            <div>
              <Eye className="mx-auto text-gray-300 mb-4" size={48} />
              <p className="text-gray-500 mb-4">
                시공 사례를 공개 포트폴리오로 만들어 고객에게 공유하세요
              </p>
              <button
                onClick={handleCreatePortfolio}
                className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
              >
                포트폴리오 만들기
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
